"""
services/email_service.py — Honest, SMTP-backed Email Notification Service
with persistent EmailLog tracking in the database.
Never claims an email was delivered unless SMTP confirms acceptance.
"""
import os
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from flask import current_app
from models import db, EmailLog

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    def is_configured():
        host = current_app.config.get('SMTP_HOST') or os.environ.get('SMTP_HOST', '')
        user = current_app.config.get('SMTP_USER') or os.environ.get('SMTP_USER', '')
        pwd = current_app.config.get('SMTP_PASS') or os.environ.get('SMTP_PASS', '')
        return bool(host.strip() and user.strip() and pwd.strip())

    @classmethod
    def send_email(cls, recipient_email, subject, text_body, html_body=None, event_type='notification', user_id=None):
        host = (current_app.config.get('SMTP_HOST') or os.environ.get('SMTP_HOST', '')).strip()
        port = int(current_app.config.get('SMTP_PORT') or os.environ.get('SMTP_PORT', 587) or 587)
        user = (current_app.config.get('SMTP_USER') or os.environ.get('SMTP_USER', '')).strip()
        pwd = (current_app.config.get('SMTP_PASS') or os.environ.get('SMTP_PASS', '')).strip()
        sender = (current_app.config.get('SMTP_FROM') or os.environ.get('SMTP_FROM', '') or user).strip()

        status = 'not_configured'
        provider_msg = 'SMTP credentials (SMTP_HOST, SMTP_USER, SMTP_PASS) are not configured in .env.'
        sent_ok = False

        if host and user and pwd:
            try:
                msg = MIMEMultipart('alternative')
                msg['Subject'] = subject
                msg['From'] = f"Smart Education <{sender}>"
                msg['To'] = recipient_email
                msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
                if html_body:
                    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

                if port == 465:
                    with smtplib.SMTP_SSL(host, port, timeout=15) as server:
                        server.login(user, pwd)
                        server.sendmail(sender, [recipient_email], msg.as_string())
                else:
                    with smtplib.SMTP(host, port, timeout=15) as server:
                        server.ehlo()
                        server.starttls()
                        server.login(user, pwd)
                        server.sendmail(sender, [recipient_email], msg.as_string())

                status = 'sent'
                provider_msg = f'Delivered via {host}:{port}'
                sent_ok = True
            except Exception as e:
                logger.error(f"SMTP send failed ({event_type} -> {recipient_email}): {e}")
                status = 'failed'
                provider_msg = str(e)[:400]
                sent_ok = False

        try:
            log_entry = EmailLog(
                user_id=user_id,
                recipient_email=recipient_email,
                event_type=event_type,
                subject=subject[:240],
                status=status,
                provider_message=provider_msg
            )
            db.session.add(log_entry)
            db.session.commit()
        except Exception as log_err:
            logger.error(f"Failed to persist EmailLog: {log_err}")
            db.session.rollback()

        return sent_ok, status, provider_msg
