import os
import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, Conversation, Message, UploadedDocument
from services.ai_service import AIService
from services.rag_service import RAGService

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/ai/chat')
@login_required
def chat_view():
    conversations = Conversation.query.filter_by(user_id=current_user.id).order_by(Conversation.updated_at.desc()).all()
    # If no conversation exists, create a default one
    active_conv = None
    if conversations:
        active_conv = conversations[0]
    else:
        active_conv = Conversation(user_id=current_user.id, title="Welcome to SmartEdu AI")
        db.session.add(active_conv)
        db.session.commit()
        # Add welcome greeting message
        welcome_msg = Message(
            conversation_id=active_conv.id,
            role="assistant",
            content="Hello! I am **SmartEdu AI**, your personal study assistant. I can help you with Computer Science concepts, step-by-step math, code debugging in Python/Java/C++, notes generation, and exam practice in both English and Hindi. What are we studying today?"
        )
        db.session.add(welcome_msg)
        db.session.commit()
        conversations = [active_conv]
        
    messages = active_conv.messages.all() if active_conv else []
    return render_template(
        'ai/chat.html',
        conversations=conversations,
        active_conversation=active_conv,
        messages=messages
    )


@ai_bp.route('/ai/doc-chat')
@login_required
def doc_chat_view():
    user_docs = UploadedDocument.query.filter_by(user_id=current_user.id).order_by(UploadedDocument.created_at.desc()).all()
    return render_template('ai/doc_chat.html', documents=user_docs)


# ---------------- REST APIs ---------------- #

@ai_bp.route('/api/ai/conversations', methods=['GET', 'POST'])
@login_required
def manage_conversations():
    if request.method == 'GET':
        convs = Conversation.query.filter_by(user_id=current_user.id).order_by(Conversation.updated_at.desc()).all()
        return jsonify({
            'conversations': [{
                'id': c.id,
                'title': c.title,
                'updated_at': c.updated_at.strftime('%Y-%m-%d %H:%M')
            } for c in convs]
        })
        
    if request.method == 'POST':
        title = request.json.get('title', 'New Study Chat') if request.is_json else 'New Study Chat'
        new_conv = Conversation(user_id=current_user.id, title=title)
        db.session.add(new_conv)
        db.session.commit()
        return jsonify({
            'success': True,
            'conversation': {
                'id': new_conv.id,
                'title': new_conv.title,
                'created_at': new_conv.created_at.strftime('%Y-%m-%d %H:%M')
            }
        })


@ai_bp.route('/api/ai/conversations/<int:id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def conversation_detail(id):
    conv = Conversation.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    
    if request.method == 'GET':
        msgs = conv.messages.all()
        return jsonify({
            'id': conv.id,
            'title': conv.title,
            'messages': [{
                'id': m.id,
                'role': m.role,
                'content': m.content,
                'citations': m.get_citations(),
                'image_url': f"/static/uploads/ai_images/{m.image_path}" if m.image_path else None,
                'timestamp': m.timestamp.strftime('%H:%M')
            } for m in msgs]
        })
        
    if request.method == 'PUT':
        data = request.get_json() or {}
        new_title = data.get('title', '').strip()
        if new_title:
            conv.title = new_title
            db.session.commit()
            return jsonify({'success': True, 'title': conv.title})
        return jsonify({'error': 'Title is required'}), 400
        
    if request.method == 'DELETE':
        db.session.delete(conv)
        db.session.commit()
        return jsonify({'success': True})


@ai_bp.route('/api/ai/upload-image', methods=['POST'])
@login_required
def upload_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400
    file = request.files['image']
    if not file or file.filename == '':
        return jsonify({'error': 'No selected image'}), 400

    allowed_img = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_img:
        return jsonify({'error': 'Unsupported image format. Use PNG, JPG, JPEG, WEBP, or GIF.'}), 400

    filename = secure_filename(file.filename)
    unique_name = f"img_{current_user.id}_{int(datetime.now().timestamp())}_{filename}"
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'ai_images')
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, unique_name)
    file.save(save_path)

    return jsonify({
        'success': True,
        'image_path': unique_name,
        'image_url': f"/static/uploads/ai_images/{unique_name}",
        'filename': filename
    })


@ai_bp.route('/api/ai/chat', methods=['POST'])
@login_required
def chat_endpoint():
    data = request.get_json() or {}
    user_prompt = data.get('message', '').strip()
    conv_id = data.get('conversation_id')
    student_level = data.get('learning_level', 'Undergraduate')
    image_filename = data.get('image_path')
    
    if not user_prompt and not image_filename:
        return jsonify({'error': 'Message content cannot be empty'}), 400
    if not user_prompt and image_filename:
        user_prompt = "Please analyze this image and explain it in detail."

    # Validate image path safely (prevent path traversal)
    full_image_path = None
    safe_image_name = None
    if image_filename:
        safe_image_name = os.path.basename(str(image_filename))
        candidate = os.path.join(current_app.config['UPLOAD_FOLDER'], 'ai_images', safe_image_name)
        if os.path.exists(candidate):
            full_image_path = candidate
        else:
            safe_image_name = None
        
    # Get or create conversation
    conv = None
    if conv_id:
        conv = Conversation.query.filter_by(id=conv_id, user_id=current_user.id).first()
        
    if not conv:
        # Generate initial title from prompt
        title = (user_prompt[:35] + '...') if len(user_prompt) > 35 else user_prompt
        conv = Conversation(user_id=current_user.id, title=title)
        db.session.add(conv)
        db.session.commit()
        
    # Save user message
    user_msg = Message(
        conversation_id=conv.id,
        role='user',
        content=user_prompt,
        image_path=safe_image_name
    )
    db.session.add(user_msg)
    db.session.commit()
    
    # Update conversation title if default
    if conv.title in ['New Study Chat', 'Welcome to SmartEdu AI']:
        conv.title = (user_prompt[:35] + '...') if len(user_prompt) > 35 else user_prompt
        
    # Build history (last 14 turns for strong follow-up context)
    history = []
    past_messages = conv.messages.order_by(Message.timestamp.asc()).all()
    for m in past_messages[-14:]:
        history.append({'role': m.role, 'content': m.content})
        
    # Call AI service
    reply, citations, source, err_msg = AIService.generate_chat_response(
        conversation_history=history,
        context_chunks=None,
        student_level=student_level,
        image_path=full_image_path
    )

    if err_msg or not reply:
        status_map = {
            'missing_api_key': 503,
            'invalid_api_key': 401,
            'rate_limit': 429,
            'timeout': 504,
            'network_error': 502,
        }
        return jsonify({
            'error': err_msg or 'Failed to generate AI response.',
            'code': source
        }), status_map.get(source, 500)
    
    # Save assistant message
    ai_msg = Message(
        conversation_id=conv.id,
        role='assistant',
        content=reply,
        citations_json=json.dumps(citations) if citations else None
    )
    conv.updated_at = datetime.now(timezone.utc)
    db.session.add(ai_msg)
    db.session.commit()
    
    active_model = current_app.config.get('GEMINI_MODEL', 'gemini-3.5-flash-lite') if source == 'gemini' else current_app.config.get('OPENAI_MODEL', 'gpt-4o-mini')
    return jsonify({
        'reply': reply,
        'citations': citations,
        'source': source,
        'model': active_model,
        'max_tokens': current_app.config.get('OPENAI_MAX_TOKENS', 4096),
        'conversation_id': conv.id,
        'conversation_title': conv.title,
        'image_url': f"/static/uploads/ai_images/{safe_image_name}" if safe_image_name else None,
        'timestamp': ai_msg.timestamp.strftime('%H:%M')
    })


@ai_bp.route('/api/ai/upload-doc', methods=['POST'])
@login_required
def upload_doc():
    if 'document' not in request.files:
        return jsonify({'error': 'No document file provided'}), 400
        
    file = request.files['document']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    filename = secure_filename(file.filename)
    unique_name = f"doc_{current_user.id}_{int(datetime.now().timestamp())}_{filename}"
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'documents')
    os.makedirs(upload_dir, exist_ok=True)
    
    save_path = os.path.join(upload_dir, unique_name)
    file.save(save_path)
    file_size_kb = max(1, os.path.getsize(save_path) // 1024)
    
    # Extract text with RAGService
    chunks = []
    preview = ""
    pages = 1
    
    if filename.lower().endswith('.pdf'):
        chunks, preview, pages = RAGService.extract_text_from_pdf(save_path)
    else:
        chunks, preview, pages = RAGService.extract_text_from_txt(save_path)
        
    doc = UploadedDocument(
        user_id=current_user.id,
        filename=filename,
        file_path=unique_name,
        file_size=file_size_kb,
        page_count=pages,
        extracted_text_preview=preview,
        chunks_json=json.dumps(chunks)
    )
    db.session.add(doc)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'document_id': doc.id,
        'filename': doc.filename,
        'pages': doc.page_count,
        'preview': doc.extracted_text_preview
    })


@ai_bp.route('/api/ai/ask-doc', methods=['POST'])
@login_required
def ask_document():
    data = request.get_json() or {}
    doc_id = data.get('document_id')
    query = data.get('query', '').strip()
    
    if not doc_id or not query:
        return jsonify({'error': 'Document ID and query are required'}), 400
        
    doc = UploadedDocument.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    
    try:
        chunks = json.loads(doc.chunks_json) if doc.chunks_json else []
    except Exception:
        chunks = []
        
    # Retrieve top relevant chunks using RAGService
    relevant_chunks = RAGService.retrieve_relevant_chunks(query, chunks, top_k=3)
    
    # Query AI with grounded context
    reply, citations, source, err_msg = AIService.generate_chat_response(
        conversation_history=[{'role': 'user', 'content': query}],
        context_chunks=relevant_chunks,
        student_level="Undergraduate"
    )

    if err_msg or not reply:
        return jsonify({'error': err_msg or 'Failed to generate AI response.', 'code': source}), 503 if source == 'missing_api_key' else 500
    
    return jsonify({
        'reply': reply,
        'citations': citations,
        'source': source,
        'document_filename': doc.filename
    })
