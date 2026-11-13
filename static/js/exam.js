/**
 * SMART EDUCATION - ONLINE EXAMINATION SYSTEM CONTROLLER
 * Live countdown timer, question palette navigation, auto-submission
 */

document.addEventListener('DOMContentLoaded', () => {
    const examForm = document.getElementById('examForm');
    const timerDisplay = document.getElementById('timerText');
    const timerBox = document.querySelector('.timer-box');
    const questionCards = document.querySelectorAll('.question-card');
    const paletteButtons = document.querySelectorAll('.palette-btn');
    const prevBtn = document.getElementById('prevQuestionBtn');
    const nextBtn = document.getElementById('nextQuestionBtn');
    const reviewBtn = document.getElementById('markReviewBtn');
    const clearBtn = document.getElementById('clearResponseBtn');

    if (!examForm || questionCards.length === 0) return;

    let currentIndex = 0;
    const totalQuestions = questionCards.length;
    const reviewStatus = new Array(totalQuestions).fill(false);

    // 1. Timer Initialization
    const durationMinutes = parseInt(examForm.dataset.duration || 30);
    let timeRemainingSeconds = durationMinutes * 60;

    const timerInterval = setInterval(() => {
        timeRemainingSeconds--;

        if (timeRemainingSeconds <= 0) {
            clearInterval(timerInterval);
            alert('Time has expired! Submitting your examination answers now.');
            examForm.submit();
            return;
        }

        const mins = Math.floor(timeRemainingSeconds / 60);
        const secs = timeRemainingSeconds % 60;
        if (timerDisplay) {
            timerDisplay.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
        }

        // Highlight warning when less than 5 minutes remain
        if (timeRemainingSeconds < 300 && timerBox) {
            timerBox.classList.add('timer-warning');
        }
    }, 1000);

    // 2. Question Display Management
    function showQuestion(index) {
        questionCards.forEach((card, idx) => {
            card.style.display = idx === index ? 'block' : 'none';
        });

        paletteButtons.forEach((btn, idx) => {
            btn.classList.toggle('current', idx === index);
        });

        if (prevBtn) prevBtn.disabled = index === 0;
        if (nextBtn) {
            if (index === totalQuestions - 1) {
                nextBtn.innerHTML = 'Finish <i class="fa-solid fa-check"></i>';
            } else {
                nextBtn.innerHTML = 'Next <i class="fa-solid fa-arrow-right"></i>';
            }
        }

        currentIndex = index;
    }

    // Initialize first question
    showQuestion(0);

    // 3. Navigation Palette Clicks
    paletteButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.dataset.index);
            showQuestion(idx);
        });
    });

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            if (currentIndex > 0) showQuestion(currentIndex - 1);
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            if (currentIndex < totalQuestions - 1) {
                showQuestion(currentIndex + 1);
            }
        });
    }

    // 4. Update Palette State on Radio Selection
    document.querySelectorAll('.question-card input[type="radio"]').forEach(radio => {
        radio.addEventListener('change', () => {
            updatePaletteState(currentIndex);
        });
    });

    // 5. Clear Response Button
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            const currentCard = questionCards[currentIndex];
            const radios = currentCard.querySelectorAll('input[type="radio"]');
            radios.forEach(r => r.checked = false);
            updatePaletteState(currentIndex);
        });
    }

    // 6. Mark for Review Button
    if (reviewBtn) {
        reviewBtn.addEventListener('click', () => {
            reviewStatus[currentIndex] = !reviewStatus[currentIndex];
            updatePaletteState(currentIndex);
        });
    }

    function updatePaletteState(idx) {
        const card = questionCards[idx];
        const hasAnswer = !!card.querySelector('input[type="radio"]:checked');
        const btn = paletteButtons[idx];

        if (btn) {
            btn.classList.remove('answered', 'review');
            if (reviewStatus[idx]) {
                btn.classList.add('review');
            } else if (hasAnswer) {
                btn.classList.add('answered');
            }
        }
    }

    // 7. Exam Form Submission Confirmation
    examForm.addEventListener('submit', (e) => {
        const answeredCount = document.querySelectorAll('.question-card input[type="radio"]:checked').length;
        const confirmSubmit = confirm(`You have answered ${answeredCount} of ${totalQuestions} questions.\nAre you sure you want to finalize and submit?`);
        if (!confirmSubmit) {
            e.preventDefault();
        } else {
            clearInterval(timerInterval);
        }
    });
});
