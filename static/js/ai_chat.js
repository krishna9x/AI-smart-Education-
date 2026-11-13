/**
 * SMART EDUCATION - AI STUDY ASSISTANT CONTROLLER
 * Real OpenAI integration, speech-to-text, text-to-speech, code formatting & copy
 */

let activeConversationId = null;
let isGenerating = false;

document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chatForm');
    const chatInput = document.getElementById('chatInput');
    const messagesContainer = document.getElementById('chatMessages');
    const typingIndicator = document.getElementById('typingIndicator');
    const voiceBtn = document.getElementById('voiceBtn');
    const newChatBtn = document.getElementById('newChatBtn');
    const historyList = document.getElementById('historyList');

    // Read initial active conversation id from data attribute if present
    const mainWrapper = document.querySelector('.ai-chat-main');
    if (mainWrapper && mainWrapper.dataset.convId) {
        activeConversationId = parseInt(mainWrapper.dataset.convId);
    }

    // Auto-scroll messages to bottom
    scrollToBottom();

    // 1. Textarea auto-resize & enter to submit
    if (chatInput) {
        chatInput.addEventListener('input', () => {
            chatInput.style.height = 'auto';
            chatInput.style.height = (chatInput.scrollHeight) + 'px';
        });

        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                submitChat();
            }
        });
    }

    if (chatForm) {
        chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            submitChat();
        });
    }

    // 2. Submit chat message
    async function submitChat() {
        const text = chatInput.value.trim();
        if (!text || isGenerating) return;

        // Clear input
        chatInput.value = '';
        chatInput.style.height = 'auto';

        // Append user message bubble
        appendMessage('user', text);
        scrollToBottom();

        // Show typing indicator
        isGenerating = true;
        if (typingIndicator) typingIndicator.style.display = 'flex';

        try {
            const learningLevel = document.getElementById('learningLevelSelect')?.value || 'Undergraduate';

            const response = await fetch('/api/ai/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    conversation_id: activeConversationId,
                    learning_level: learningLevel
                })
            });

            const data = await response.json();

            if (typingIndicator) typingIndicator.style.display = 'none';
            isGenerating = false;

            if (data.error) {
                appendMessage('assistant', `⚠️ **Error:** ${data.error}`);
            } else {
                activeConversationId = data.conversation_id;
                appendMessage('assistant', data.reply, data.citations);

                // Update active conversation in history if title changed
                updateHistoryTitle(data.conversation_id, data.conversation_title);
            }
        } catch (err) {
            if (typingIndicator) typingIndicator.style.display = 'none';
            isGenerating = false;
            appendMessage('assistant', `⚠️ **Connection Error:** Could not reach the AI service. Please ensure the Flask server is running.`);
        }

        scrollToBottom();
    }

    // 3. Append message to chat interface
    function appendMessage(role, content, citations = []) {
        const bubble = document.createElement('div');
        bubble.className = `message-bubble ${role}`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = role === 'user' ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-graduation-cap"></i>';

        const contentBox = document.createElement('div');
        contentBox.className = 'message-content';

        // Parse markdown content
        contentBox.innerHTML = renderMarkdown(content);

        // Add citations if present
        if (citations && citations.length > 0) {
            const citeBox = document.createElement('div');
            citeBox.className = 'citations-container';
            citations.forEach(c => {
                const tag = document.createElement('span');
                tag.className = 'citation-tag';
                tag.innerHTML = `<i class="fa-solid fa-bookmark"></i> ${c}`;
                citeBox.appendChild(tag);
            });
            contentBox.appendChild(citeBox);
        }

        // Add action bar for assistant message
        if (role === 'assistant') {
            const actionsBar = document.createElement('div');
            actionsBar.className = 'message-actions-bar';
            actionsBar.innerHTML = `
                <button class="msg-btn copy-btn" title="Copy solution"><i class="fa-regular fa-copy"></i> Copy</button>
                <button class="msg-btn tts-btn" title="Listen explanation"><i class="fa-solid fa-volume-high"></i> Listen</button>
            `;

            // Copy action
            actionsBar.querySelector('.copy-btn').addEventListener('click', () => {
                navigator.clipboard.writeText(content);
                const btn = actionsBar.querySelector('.copy-btn');
                btn.innerHTML = '<i class="fa-solid fa-check"></i> Copied!';
                setTimeout(() => { btn.innerHTML = '<i class="fa-regular fa-copy"></i> Copy'; }, 2000);
            });

            // TTS action
            actionsBar.querySelector('.tts-btn').addEventListener('click', () => {
                speakText(content);
            });

            contentBox.appendChild(actionsBar);
        }

        bubble.appendChild(avatar);
        bubble.appendChild(contentBox);

        if (typingIndicator) {
            messagesContainer.insertBefore(bubble, typingIndicator);
        } else {
            messagesContainer.appendChild(bubble);
        }
    }

    // 4. Client-side Markdown Rendering
    function renderMarkdown(md) {
        if (!md) return '';
        let html = md
            // Escape HTML
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            // Code blocks
            .replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (match, lang, code) => {
                return `<pre><div class="code-header"><span class="lang-tag">${lang || 'code'}</span></div><code>${code.trim()}</code></pre>`;
            })
            // Inline code
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            // Headings
            .replace(/^### (.*$)/gim, '<h3>$1</h3>')
            .replace(/^## (.*$)/gim, '<h2>$1</h2>')
            .replace(/^# (.*$)/gim, '<h1>$1</h1>')
            // Bold & Italic
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            // Blockquotes
            .replace(/^\> (.*$)/gim, '<blockquote>$1</blockquote>')
            // Lists
            .replace(/^\- (.*$)/gim, '<li>$1</li>')
            .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
            // Line breaks
            .replace(/\n\n/g, '<br><br>');

        return html;
    }

    // 5. Text-to-Speech (Web Speech API)
    function speakText(text) {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel(); // Stop any active speech
            // Clean markdown tokens for voice
            const plain = text.replace(/[*#`_>-]/g, '');
            const utterance = new SpeechSynthesisUtterance(plain);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            window.speechSynthesis.speak(utterance);
        } else {
            alert('Speech Synthesis is not supported in this browser.');
        }
    }

    // 6. Speech-to-Text (Voice Recognition)
    if (voiceBtn && ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new SpeechRec();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';

        let isRecording = false;

        voiceBtn.addEventListener('click', () => {
            if (!isRecording) {
                recognition.start();
                voiceBtn.classList.add('recording');
                isRecording = true;
            } else {
                recognition.stop();
                voiceBtn.classList.remove('recording');
                isRecording = false;
            }
        });

        recognition.onresult = (e) => {
            const transcript = e.results[0][0].transcript;
            chatInput.value = (chatInput.value + ' ' + transcript).trim();
            voiceBtn.classList.remove('recording');
            isRecording = false;
        };

        recognition.onerror = () => {
            voiceBtn.classList.remove('recording');
            isRecording = false;
        };

        recognition.onend = () => {
            voiceBtn.classList.remove('recording');
            isRecording = false;
        };
    }

    // 7. Suggested Prompt Click Handler
    const promptPills = document.querySelectorAll('.prompt-pill');
    promptPills.forEach(pill => {
        pill.addEventListener('click', () => {
            if (chatInput) {
                chatInput.value = pill.textContent.trim();
                submitChat();
            }
        });
    });

    // 8. New Chat Button
    if (newChatBtn) {
        newChatBtn.addEventListener('click', async () => {
            try {
                const res = await fetch('/api/ai/conversations', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ title: 'New Study Chat' })
                });
                const data = await res.json();
                if (data.success) {
                    window.location.reload();
                }
            } catch (err) {
                console.error(err);
            }
        });
    }

    function scrollToBottom() {
        if (messagesContainer) {
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }
    }

    function updateHistoryTitle(convId, title) {
        const item = document.querySelector(`.history-item[data-id="${convId}"] .history-title`);
        if (item) {
            item.textContent = title;
        }
    }
});
