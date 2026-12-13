/**
 * SMART EDUCATION - AI STUDY ASSISTANT CONTROLLER
 * Real OpenAI integration, speech-to-text, text-to-speech, code formatting,
 * regenerate, stop generation, file attachments, and prompt tools.
 */

let activeConversationId = null;
let isGenerating = false;
let currentAbortController = null;
let lastUserMessage = "";
let pendingImagePath = null;
let pendingImageUrl = null;

// Global study prompt inserter
function insertStudyPrompt(type) {
    const chatInput = document.getElementById('chatInput');
    if (!chatInput) return;

    const templates = {
        'notes': 'Generate comprehensive academic study notes on: [Topic Name]\nInclude: 1. Core Principles, 2. Key Terminology, 3. Real-world Engineering Applications, 4. Viva / Exam Questions.',
        'mcq': 'Generate 5 high-yield multiple-choice questions (MCQs) on: [Topic Name]\nFor each question provide 4 options, the correct answer, and an in-depth conceptual explanation.',
        'flashcards': 'Create 5 interactive revision flashcards on: [Topic Name]\nFormat: Front (Concept / Question) and Back (Key Definition / Formula).',
        'timetable': 'Generate a personalized 7-day study timetable for: [Subject Name]\nAllocating 3 hours per day balancing theory concepts, practical coding exercises, and revision.',
        'code': 'Please analyze and debug this code, explain any logic errors or syntax issues, and provide the corrected version with time/space complexity:\n\n```python\n# Paste your code here\n```',
        'hindi': 'Please explain the concept of [Topic Name] in simple Hindi / Hinglish with intuitive real-life examples and practical use cases.',
        'bpt_hi': 'Explain the BPT physiotherapy topic [e.g., Gait Cycle / MMT / TENS / Stroke Rehab] in simple Hindi with clinical example and assessment points.',
        'bpt_terms': 'Translate key English BPT medical terminology (e.g., Flexion, Spasticity, Contracture, Proprioception) into simple Hindi with clinical meanings.'
    };

    chatInput.value = templates[type] || '';
    chatInput.style.height = 'auto';
    chatInput.style.height = (chatInput.scrollHeight) + 'px';
    chatInput.focus();
}

// Global rename conversation function
async function renameCurrentConversation() {
    if (!activeConversationId) return;
    const newTitle = prompt('Enter a new title for this study session:');
    if (newTitle && newTitle.trim()) {
        try {
            const res = await fetch(`/api/ai/conversations/${activeConversationId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title: newTitle.trim() })
            });
            const data = await res.json();
            if (data.success) {
                const titleElem = document.querySelector(`.history-item[data-id="${activeConversationId}"] .history-title`);
                if (titleElem) titleElem.textContent = data.title;
                alert('Study session renamed successfully.');
            }
        } catch (e) {
            console.error(e);
        }
    }
}

// Global remove attachment
function removeAttachment() {
    const pill = document.getElementById('attachedFilePill');
    const input = document.getElementById('fileAttachInput');
    if (pill) pill.style.display = 'none';
    if (input) input.value = '';
}

function removeImageAttachment() {
    const pill = document.getElementById('attachedImagePill');
    const input = document.getElementById('imageAttachInput');
    if (pill) pill.style.display = 'none';
    if (input) input.value = '';
    pendingImagePath = null;
    pendingImageUrl = null;
}

document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chatForm');
    const chatInput = document.getElementById('chatInput');
    const messagesContainer = document.getElementById('chatMessages');
    const typingIndicator = document.getElementById('typingIndicator');
    const voiceBtn = document.getElementById('voiceBtn');
    const newChatBtn = document.getElementById('newChatBtn');
    const stopGenContainer = document.getElementById('stopGenContainer');
    const stopGenBtn = document.getElementById('stopGenBtn');
    const fileAttachInput = document.getElementById('fileAttachInput');
    const attachedFilePill = document.getElementById('attachedFilePill');
    const attachedFileName = document.getElementById('attachedFileName');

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

    // 2. File Attachment handling
    if (fileAttachInput) {
        fileAttachInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (!file) return;

            if (attachedFilePill && attachedFileName) {
                attachedFileName.textContent = file.name;
                attachedFilePill.style.display = 'inline-flex';
            }

            const reader = new FileReader();
            reader.onload = (event) => {
                const content = event.target.result;
                const ext = file.name.split('.').pop();
                chatInput.value = `${chatInput.value}\n\n[Attached File: ${file.name}]\n\`\`\`${ext}\n${content}\n\`\`\`\n`.trim();
                chatInput.style.height = 'auto';
                chatInput.style.height = (chatInput.scrollHeight) + 'px';
            };
            reader.readAsText(file);
        });
    }

    // 2b. Image Attachment handling for AI Vision Q&A
    const imageAttachInput = document.getElementById('imageAttachInput');
    if (imageAttachInput) {
        imageAttachInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) return;
            const formData = new FormData();
            formData.append('image', file);
            try {
                const res = await fetch('/api/ai/upload-image', { method: 'POST', body: formData });
                const data = await res.json();
                if (data.success) {
                    pendingImagePath = data.image_path;
                    pendingImageUrl = data.image_url;
                    const pill = document.getElementById('attachedImagePill');
                    const nameSpan = document.getElementById('attachedImageName');
                    if (nameSpan) nameSpan.textContent = data.filename;
                    if (pill) pill.style.display = 'inline-flex';
                } else {
                    alert(data.error || 'Failed to upload image.');
                }
            } catch (err) {
                alert('Error uploading image.');
            }
        });
    }

    // 3. Stop Generation Handler
    if (stopGenBtn) {
        stopGenBtn.addEventListener('click', () => {
            if (currentAbortController) {
                currentAbortController.abort();
                currentAbortController = null;
            }
            if (typingIndicator) typingIndicator.style.display = 'none';
            if (stopGenContainer) stopGenContainer.style.display = 'none';
            isGenerating = false;
            appendMessage('assistant', '_*Generation stopped by user.*_');
            scrollToBottom();
        });
    }

    // 4. Submit chat message
    async function submitChat(overrideText = null) {
        const text = overrideText || chatInput.value.trim();
        if ((!text && !pendingImagePath) || isGenerating) return;

        const effectiveText = text || 'Please analyze this uploaded image and explain it.';
        const imageToSend = pendingImagePath;
        const previewImgUrl = pendingImageUrl;
        lastUserMessage = effectiveText;

        if (!overrideText) {
            // Clear input & attachment
            chatInput.value = '';
            chatInput.style.height = 'auto';
            removeAttachment();
            removeImageAttachment();
            appendMessage('user', effectiveText, [], null, previewImgUrl);
            scrollToBottom();
        }

        // Show typing indicator & stop generation button
        isGenerating = true;
        if (typingIndicator) typingIndicator.style.display = 'flex';
        if (stopGenContainer) stopGenContainer.style.display = 'flex';

        currentAbortController = new AbortController();

        try {
            const learningLevel = document.getElementById('learningLevelSelect')?.value || 'Undergraduate';

            const response = await fetch('/api/ai/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                signal: currentAbortController.signal,
                body: JSON.stringify({
                    message: effectiveText,
                    conversation_id: activeConversationId,
                    learning_level: learningLevel,
                    image_path: imageToSend
                })
            });

            const data = await response.json();

            if (typingIndicator) typingIndicator.style.display = 'none';
            if (stopGenContainer) stopGenContainer.style.display = 'none';
            isGenerating = false;
            currentAbortController = null;

            if (!response.ok || data.error) {
                appendMessage('assistant', `⚠️ **Error (${response.status}):** ${data.error || 'Server returned an unexpected error.'}`);
            } else {
                activeConversationId = data.conversation_id;
                appendMessage('assistant', data.reply, data.citations, data.timestamp);
                updateHistoryTitle(data.conversation_id, data.conversation_title);
            }
        } catch (err) {
            if (err.name === 'AbortError') return;
            if (typingIndicator) typingIndicator.style.display = 'none';
            if (stopGenContainer) stopGenContainer.style.display = 'none';
            isGenerating = false;
            currentAbortController = null;
            appendMessage('assistant', `⚠️ **Connection Error:** Could not reach the AI service. Please ensure the Flask server is running.`);
        }

        scrollToBottom();
    }

    // 5. Append message to chat interface
    function appendMessage(role, content, citations = [], timestamp = null, imageUrl = null) {
        const bubble = document.createElement('div');
        bubble.className = `message-bubble ${role}`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = role === 'user' ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-graduation-cap"></i>';

        const contentBox = document.createElement('div');
        contentBox.className = 'message-content';

        if (imageUrl) {
            const imgWrap = document.createElement('div');
            imgWrap.style.marginBottom = '8px';
            imgWrap.innerHTML = `<img src="${imageUrl}" alt="Uploaded Image" style="max-width:260px;max-height:220px;border-radius:10px;border:1px solid rgba(0,212,255,0.25);">`;
            contentBox.appendChild(imgWrap);
        }

        // Parse markdown content without overwriting attached image preview
        const mdBody = document.createElement('div');
        mdBody.className = 'markdown-body';
        mdBody.innerHTML = renderMarkdown(content);
        contentBox.appendChild(mdBody);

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
                <button class="msg-btn regen-btn" title="Regenerate explanation"><i class="fa-solid fa-arrows-rotate"></i> Regenerate</button>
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

            // Regenerate action
            actionsBar.querySelector('.regen-btn').addEventListener('click', () => {
                if (lastUserMessage && !isGenerating) {
                    submitChat(lastUserMessage);
                }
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

    // 6. Client-side Markdown, Code Copy & Colourful Mermaid Diagram Rendering
    let mermaidCounter = 0;

    function enhanceRenderedContent(container) {
        if (!container) return;

        // Upgrade ```mermaid code blocks into colourful SVG diagrams
        const mermaidBlocks = container.querySelectorAll('pre > code.language-mermaid');
        mermaidBlocks.forEach(codeEl => {
            const pre = codeEl.parentElement;
            const rawChart = (codeEl.textContent || '').trim();
            if (!rawChart || !pre) return;

            const wrap = document.createElement('div');
            wrap.className = 'mermaid-diagram-wrap';

            const label = document.createElement('div');
            label.className = 'mermaid-diagram-label';
            label.innerHTML = '<i class="fa-solid fa-diagram-project"></i> Educational Diagram';
            wrap.appendChild(label);

            const target = document.createElement('div');
            target.className = 'mermaid-svg-host';
            wrap.appendChild(target);

            pre.replaceWith(wrap);

            if (window.mermaid && typeof mermaid.render === 'function') {
                const renderId = 'se-mermaid-' + (++mermaidCounter);
                mermaid.render(renderId, rawChart).then(res => {
                    target.innerHTML = res.svg;
                }).catch(() => {
                    // Fallback gracefully to formatted source if syntax is invalid
                    const fallbackPre = document.createElement('pre');
                    const fallbackCode = document.createElement('code');
                    fallbackCode.textContent = rawChart;
                    fallbackPre.appendChild(fallbackCode);
                    target.innerHTML = '';
                    target.appendChild(fallbackPre);
                });
            } else {
                const fallbackPre = document.createElement('pre');
                const fallbackCode = document.createElement('code');
                fallbackCode.textContent = rawChart;
                fallbackPre.appendChild(fallbackCode);
                target.appendChild(fallbackPre);
            }
        });

        // Add Copy Code button to every standard code block
        container.querySelectorAll('pre').forEach(pre => {
            if (pre.closest('.mermaid-diagram-wrap') || pre.querySelector('.code-copy-btn')) return;
            const codeEl = pre.querySelector('code');
            if (!codeEl) return;
            pre.style.position = 'relative';
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'code-copy-btn';
            btn.innerHTML = '<i class="fa-regular fa-copy"></i> Copy';
            btn.addEventListener('click', () => {
                navigator.clipboard.writeText(codeEl.textContent || '');
                btn.innerHTML = '<i class="fa-solid fa-check"></i> Copied';
                setTimeout(() => { btn.innerHTML = '<i class="fa-regular fa-copy"></i> Copy'; }, 1800);
            });
            pre.appendChild(btn);
            if (typeof hljs !== 'undefined' && !codeEl.classList.contains('hljs')) {
                hljs.highlightElement(codeEl);
            }
        });
    }

    function renderMarkdown(md) {
        if (!md) return '';
        // Use marked.js if loaded (from base.html CDN)
        if (typeof marked !== 'undefined') {
            marked.setOptions({ breaks: true, gfm: true });
            const rendered = marked.parse(md);
            setTimeout(() => {
                document.querySelectorAll('.message-content .markdown-body').forEach(enhanceRenderedContent);
            }, 30);
            return rendered;
        }
        // Fallback: basic regex renderer
        let html = md
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (m, lang, code) =>
                `<pre><code class="language-${lang||'code'}">${code.trim()}</code></pre>`)
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/^### (.*$)/gim, '<h3>$1</h3>')
            .replace(/^## (.*$)/gim, '<h2>$1</h2>')
            .replace(/^# (.*$)/gim, '<h1>$1</h1>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/^\> (.*$)/gim, '<blockquote>$1</blockquote>')
            .replace(/^[\-\*] (.*$)/gim, '<li>$1</li>')
            .replace(/\n\n/g, '<br><br>');
        setTimeout(() => {
            document.querySelectorAll('.message-content .markdown-body').forEach(enhanceRenderedContent);
        }, 30);
        return html;
    }

    // Format already-saved assistant messages rendered by the server on page load
    document.querySelectorAll('.message-bubble.assistant .raw-content').forEach(el => {
        const rawText = el.textContent || '';
        el.style.whiteSpace = 'normal';
        el.classList.add('markdown-body');
        el.innerHTML = renderMarkdown(rawText);
    });

    // 7. Text-to-Speech (Web Speech API)
    function speakText(text) {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const plain = text.replace(/[*#`_>-]/g, '');
            const utterance = new SpeechSynthesisUtterance(plain);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            window.speechSynthesis.speak(utterance);
        } else {
            alert('Speech Synthesis is not supported in this browser.');
        }
    }

    // 8. Speech-to-Text (Voice Recognition)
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

    // 9. Suggested Prompt Click Handler
    const promptPills = document.querySelectorAll('.prompt-pill');
    promptPills.forEach(pill => {
        pill.addEventListener('click', () => {
            if (chatInput) {
                chatInput.value = pill.textContent.trim();
                submitChat();
            }
        });
    });

    // 10. New Chat Button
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
