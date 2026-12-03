/**
 * Online Quiz System — Client-Side Application Logic
 * Confirmation dialogs, input sanitization, and double-submission prevention.
 */

document.addEventListener('DOMContentLoaded', () => {
  initConfirmationModal();
  initFlashDismiss();
  initDoubleSubmitPrevention();
  initQuestionTypeSwitcher();
  initProfileSettings();
  initLearningRunner();
  initSessionResultsMonitor();
  initSessionCodeCopy();
  initOnboardingTabs();
  initWorkspaceSwitcher();
  initCBTRunner();
});

/**
 * Confirmation Modal
 * Intercepts destructive actions (`data-confirm`) and `/join` Roll No. entries (`data-confirm-join`).
 */
function initConfirmationModal() {
  const modalOverlay = document.getElementById('confirmModal');
  if (!modalOverlay) return;

  const modalTitle = document.getElementById('confirmModalTitle');
  const modalMessage = document.getElementById('confirmModalMessage');
  const confirmBtn = document.getElementById('confirmModalSubmit');
  const cancelBtn = document.getElementById('confirmModalCancel');

  let activeForm = null;
  let activeMode = null;

  function resetModalControls() {
    if (confirmBtn) {
      confirmBtn.className = 'btn btn-danger btn-sm';
      confirmBtn.textContent = 'Confirm';
      confirmBtn.disabled = false;
    }
    if (cancelBtn) {
      cancelBtn.textContent = 'Cancel';
    }
  }

  function closeModal(focusRollInput = false) {
    modalOverlay.classList.remove('open');
    const shouldFocusRoll = focusRollInput && activeMode === 'join';
    activeForm = null;
    activeMode = null;
    resetModalControls();
    if (shouldFocusRoll) {
      const rollInput = document.getElementById('student_identifier');
      if (rollInput) {
        rollInput.focus();
        rollInput.select();
      }
    }
  }

  function buildJoinConfirmContent(code, studentName, rollNo) {
    const wrapper = document.createElement('div');
    const box = document.createElement('div');
    box.className = 'join-confirm-summary';

    const rows = [
      { label: 'Session Code', value: code, isRoll: false },
      { label: 'Full Name', value: studentName, isRoll: false },
      { label: 'Roll Number / ID', value: rollNo, isRoll: true },
    ];
    rows.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'join-confirm-row';

      const lbl = document.createElement('span');
      lbl.className = 'join-confirm-label';
      lbl.textContent = item.label;

      const val = document.createElement('span');
      if (item.isRoll) {
        val.className = 'join-confirm-roll';
      } else {
        val.style.fontWeight = '600';
      }
      val.textContent = item.value;

      row.appendChild(lbl);
      row.appendChild(val);
      box.appendChild(row);
    });

    const note = document.createElement('p');
    note.className = 'join-confirm-note';
    note.textContent = 'Please verify your Roll Number carefully. Once joined, duplicate entries with this Roll Number are blocked for this session.';

    wrapper.appendChild(box);
    wrapper.appendChild(note);
    return wrapper;
  }

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      activeForm = form;
      activeMode = 'confirm';
      resetModalControls();

      const title = form.getAttribute('data-confirm-title') || 'Confirm Action';
      const message = form.getAttribute('data-confirm') || 'Are you sure you want to proceed with this operation?';

      if (modalTitle) modalTitle.textContent = title;
      if (modalMessage) modalMessage.textContent = message;

      modalOverlay.classList.add('open');
    });
  });

  const joinForm = document.getElementById('joinForm');
  if (joinForm && joinForm.hasAttribute('data-confirm-join')) {
    joinForm.addEventListener('submit', (e) => {
      if (!joinForm.hasAttribute('data-confirm-join')) return;
      if (typeof joinForm.reportValidity === 'function' && !joinForm.reportValidity()) {
        return;
      }

      e.preventDefault();
      const codeInput = document.getElementById('session_code');
      const nameInput = document.getElementById('student_name');
      const rollInput = document.getElementById('student_identifier');

      const cleanCode = (codeInput ? codeInput.value : '').trim().toUpperCase();
      const cleanName = (nameInput ? nameInput.value : '').trim();
      const cleanRoll = (rollInput ? rollInput.value : '').trim().toUpperCase();

      if (codeInput) codeInput.value = cleanCode;
      if (nameInput) nameInput.value = cleanName;
      if (rollInput) rollInput.value = cleanRoll;

      activeForm = joinForm;
      activeMode = 'join';

      if (modalTitle) modalTitle.textContent = 'Verify Your Roll Number';
      if (modalMessage) {
        modalMessage.textContent = '';
        modalMessage.appendChild(buildJoinConfirmContent(cleanCode, cleanName, cleanRoll));
      }
      if (cancelBtn) cancelBtn.textContent = 'Edit Roll No.';
      if (confirmBtn) {
        confirmBtn.className = 'btn btn-primary btn-sm';
        confirmBtn.textContent = 'Confirm & Enter Room';
        confirmBtn.disabled = false;
      }

      modalOverlay.classList.add('open');
    });
  }

  if (cancelBtn) {
    cancelBtn.addEventListener('click', () => {
      closeModal(true);
    });
  }

  if (confirmBtn) {
    confirmBtn.addEventListener('click', () => {
      if (activeForm) {
        const formToSubmit = activeForm;
        const submittedMode = activeMode;
        confirmBtn.disabled = true;
        modalOverlay.classList.remove('open');
        activeForm = null;
        activeMode = null;

        if (submittedMode === 'join') {
          formToSubmit.removeAttribute('data-confirm-join');
          const joinBtn = formToSubmit.querySelector('button[type="submit"]');
          if (joinBtn) {
            joinBtn.disabled = true;
            joinBtn.textContent = 'Entering Room...';
          }
        } else {
          formToSubmit.removeAttribute('data-confirm');
        }
        formToSubmit.submit();
      }
    });
  }

  // Close modal when clicking outside box
  modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) {
      closeModal(true);
    }
  });
}

/**
 * Flash message dismiss button handler.
 */
function initFlashDismiss() {
  document.querySelectorAll('.alert-close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const alert = btn.closest('.alert');
      if (alert) alert.remove();
    });
  });
}

/**
 * Prevents rapid double-click submissions.
 */
function initDoubleSubmitPrevention() {
  document.querySelectorAll('form').forEach((form) => {
    // Skip AJAX-managed profile update forms
    if (form.id === 'profileNameForm' || form.id === 'profilePasswordForm') return;

    form.addEventListener('submit', () => {
      const submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn && !form.hasAttribute('data-confirm') && !form.hasAttribute('data-confirm-join')) {
        setTimeout(() => {
          submitBtn.disabled = true;
          submitBtn.dataset.originalText = submitBtn.textContent;
          submitBtn.textContent = 'Processing...';
        }, 50);
      }
    });
  });
}

/**
 * Dynamic form switching for question creation (MCQ vs True/False vs Short Answer).
 */
function initQuestionTypeSwitcher() {
  const typeSelect = document.getElementById('question_type');
  const mcqSection = document.getElementById('mcq_options_section');
  const tfSection = document.getElementById('tf_options_section');
  const textAnswerSection = document.getElementById('text_answer_section');
  const shortAnswerInput = document.getElementById('short_answer_input');

  if (!typeSelect) return;

  function updateVisibility() {
    const selected = typeSelect.value;
    const isMcq = (selected === 'mcq');
    const isTf = (selected === 'true_false');
    const isShort = (selected === 'short_answer');

    // 1. MCQ Section
    if (mcqSection) {
      mcqSection.style.display = isMcq ? 'block' : 'none';
      const opt1 = document.getElementById('mcq_option_1');
      const opt2 = document.getElementById('mcq_option_2');
      if (opt1) opt1.required = isMcq;
      if (opt2) opt2.required = isMcq;
      mcqSection.querySelectorAll('input').forEach((input) => {
        input.disabled = !isMcq;
      });
    }

    // 2. True / False Section
    if (tfSection) {
      tfSection.style.display = isTf ? 'block' : 'none';
      tfSection.querySelectorAll('input').forEach((input) => {
        input.disabled = !isTf;
      });
    }

    // 3. Short Answer Section
    if (textAnswerSection) {
      textAnswerSection.style.display = isShort ? 'block' : 'none';
      if (shortAnswerInput) {
        shortAnswerInput.disabled = !isShort;
        shortAnswerInput.required = isShort;
      }
    }
  }

  typeSelect.addEventListener('change', updateVisibility);
  updateVisibility();
}

/**
 * Escapes HTML characters to prevent XSS in dynamic DOM insertions.
 */
function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

/**
 * Helper to render an alert inside a container element with dismiss capability.
 */
function renderAlert(container, type, message) {
  if (!container) return;
  const icon = (type === 'success') ? '✓' : '⚠';
  container.innerHTML = `
    <div class="alert alert-${type}" style="margin-bottom: 0;">
      <span>${icon} ${escapeHtml(message)}</span>
      <button type="button" class="alert-close" aria-label="Close">&times;</button>
    </div>
  `;
  container.style.display = 'block';

  const closeBtn = container.querySelector('.alert-close');
  if (closeBtn) {
    closeBtn.addEventListener('click', () => {
      container.style.display = 'none';
      container.innerHTML = '';
    });
  }
}

/**
 * Instructor Profile Page:
 * - Progressive disclosure accordion toggle for edit forms.
 * - Asynchronous AJAX submissions for name update and password change (zero full-page reloads).
 * - Real-time DOM updates for profile name, avatar initial, and navbar badge.
 */
function initProfileSettings() {
  const toggleBtn = document.getElementById('toggleProfileEditBtn');
  const editSection = document.getElementById('profileEditSection');

  // 1. Accordion Toggle
  if (toggleBtn && editSection) {
    const toggleIcon = document.getElementById('toggleProfileEditIcon');
    const toggleText = document.getElementById('toggleProfileEditText');

    toggleBtn.addEventListener('click', () => {
      const isHidden = (editSection.style.display === 'none' || editSection.style.display === '');
      if (isHidden) {
        editSection.style.display = 'block';
        editSection.classList.add('accordion-revealed');
        if (toggleIcon) toggleIcon.textContent = '✕';
        if (toggleText) toggleText.textContent = 'Close Editing';
        toggleBtn.classList.remove('btn-secondary');
        toggleBtn.classList.add('btn-primary');
        editSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } else {
        editSection.style.display = 'none';
        editSection.classList.remove('accordion-revealed');
        if (toggleIcon) toggleIcon.textContent = '✏️';
        if (toggleText) toggleText.textContent = 'Update Profile & Security';
        toggleBtn.classList.remove('btn-primary');
        toggleBtn.classList.add('btn-secondary');
      }
    });
  }

  // 2. Display Name Form AJAX Handler (Zero Page Reload)
  const nameForm = document.getElementById('profileNameForm');
  const nameAlertBox = document.getElementById('nameAlertBox');
  const saveNameBtn = document.getElementById('saveNameBtn');

  if (nameForm && !nameForm.dataset.bound) {
    nameForm.dataset.bound = 'true';
    nameForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const nameInput = document.getElementById('name');
      const newName = nameInput ? nameInput.value.trim() : '';

      if (!newName) {
        renderAlert(nameAlertBox, 'danger', 'Display name cannot be empty or solely whitespace.');
        return;
      }

      const origText = saveNameBtn ? saveNameBtn.textContent : 'Save Changes';
      if (saveNameBtn) {
        saveNameBtn.disabled = true;
        saveNameBtn.textContent = 'Saving...';
      }

      try {
        const response = await fetch('/api/auth/profile', {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ name: newName }),
        });

        const data = await response.json().catch(() => ({}));

        if (response.ok) {
          renderAlert(nameAlertBox, 'success', 'Profile display name updated successfully.');

          // Live DOM updates across the page without reloading
          const updatedName = data.name || newName;
          const nameHeader = document.getElementById('userDisplayNameHeader');
          if (nameHeader) nameHeader.textContent = updatedName;

          const avatarCircle = document.getElementById('userAvatarCircle');
          if (avatarCircle && updatedName) {
            avatarCircle.textContent = updatedName.charAt(0).toUpperCase();
          }

          const navBadge = document.getElementById('navUserBadge');
          if (navBadge) {
            navBadge.textContent = '👤 ' + updatedName;
          }
        } else {
          renderAlert(nameAlertBox, 'danger', data.detail || 'Failed to update profile display name.');
        }
      } catch (err) {
        renderAlert(nameAlertBox, 'danger', 'A network error occurred while updating profile.');
      } finally {
        if (saveNameBtn) {
          saveNameBtn.disabled = false;
          saveNameBtn.textContent = origText;
        }
      }
    });
  }

  // 3. Password Change Form AJAX Handler (Zero Page Reload)
  const passwordForm = document.getElementById('profilePasswordForm');
  const passwordAlertBox = document.getElementById('passwordAlertBox');
  const changePasswordBtn = document.getElementById('changePasswordBtn');

  if (passwordForm && !passwordForm.dataset.bound) {
    passwordForm.dataset.bound = 'true';
    passwordForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const currentPwdInput = document.getElementById('current_password');
      const newPwdInput = document.getElementById('new_password');
      const confirmPwdInput = document.getElementById('confirm_password');

      const currentPassword = currentPwdInput ? currentPwdInput.value : '';
      const newPassword = newPwdInput ? newPwdInput.value : '';
      const confirmPassword = confirmPwdInput ? confirmPwdInput.value : '';

      // Client-side validations
      if (!currentPassword) {
        renderAlert(passwordAlertBox, 'danger', 'Please enter your current password.');
        return;
      }
      if (newPassword !== confirmPassword) {
        renderAlert(passwordAlertBox, 'danger', 'New password and confirmation do not match.');
        return;
      }
      if (newPassword.length < 6) {
        renderAlert(passwordAlertBox, 'danger', 'New password must be at least 6 characters long.');
        return;
      }

      const origText = changePasswordBtn ? changePasswordBtn.textContent : 'Change Password';
      if (changePasswordBtn) {
        changePasswordBtn.disabled = true;
        changePasswordBtn.textContent = 'Updating...';
      }

      try {
        const response = await fetch('/api/auth/change-password', {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            current_password: currentPassword,
            new_password: newPassword,
          }),
        });

        const data = await response.json().catch(() => ({}));

        if (response.ok) {
          renderAlert(passwordAlertBox, 'success', data.message || 'Password updated successfully.');
          passwordForm.reset();
        } else {
          renderAlert(passwordAlertBox, 'danger', data.detail || 'Failed to update password.');
        }
      } catch (err) {
        renderAlert(passwordAlertBox, 'danger', 'A network error occurred while changing password.');
      } finally {
        if (changePasswordBtn) {
          changePasswordBtn.disabled = false;
          changePasswordBtn.textContent = origText;
        }
      }
    });
  }
}

/* ==========================================================================
   Learning Mode: Interactive Stepper, Audio Synthesizer, & Powerup Engine
   ========================================================================== */

/**
 * Web Audio Synthesizer
 * Generates lightweight, synthesized audio tones using standard AudioContext.
 * Zero external MP3 downloads required.
 */
class QuizAudioEngine {
  constructor() {
    this.ctx = null;
    this.enabled = (localStorage.getItem('quiz_sound_enabled') !== 'false');
  }

  _getCtx() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) this.ctx = new AudioCtx();
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
    return this.ctx;
  }

  toggle() {
    this.enabled = !this.enabled;
    localStorage.setItem('quiz_sound_enabled', this.enabled ? 'true' : 'false');
    return this.enabled;
  }

  playTone(freq, duration, type = 'sine', startTimeOffset = 0) {
    if (!this.enabled) return;
    try {
      const ctx = this._getCtx();
      if (!ctx) return;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      osc.type = type;
      osc.frequency.setValueAtTime(freq, ctx.currentTime + startTimeOffset);

      gain.gain.setValueAtTime(0.12, ctx.currentTime + startTimeOffset);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + startTimeOffset + duration);

      osc.connect(gain);
      gain.connect(ctx.destination);

      osc.start(ctx.currentTime + startTimeOffset);
      osc.stop(ctx.currentTime + startTimeOffset + duration);
    } catch (e) {
      // Graceful fallback if audio is restricted by browser policy
    }
  }

  playSuccess() {
    // Pleasant ascending chord: C5 (523Hz), E5 (659Hz), G5 (784Hz)
    this.playTone(523.25, 0.12, 'triangle', 0);
    this.playTone(659.25, 0.12, 'triangle', 0.1);
    this.playTone(783.99, 0.25, 'triangle', 0.2);
  }

  playError() {
    // Soft low descending tone: Eb3 (155Hz) -> C3 (130Hz)
    this.playTone(180, 0.15, 'sawtooth', 0);
    this.playTone(135, 0.25, 'sawtooth', 0.12);
  }

  playPowerupUnlock() {
    // Sparkling celebratory chime: G5 -> C6 -> E6 -> G6
    this.playTone(783.99, 0.08, 'sine', 0);
    this.playTone(1046.50, 0.08, 'sine', 0.08);
    this.playTone(1318.51, 0.08, 'sine', 0.16);
    this.playTone(1567.98, 0.28, 'sine', 0.24);
  }

  playDoubleSurge() {
    // Ascending power sweep
    this.playTone(320, 0.1, 'sine', 0);
    this.playTone(480, 0.1, 'sine', 0.08);
    this.playTone(640, 0.25, 'triangle', 0.16);
  }
}

/**
 * Initializes the Learning Mode question stepper, real-time AJAX grading,
 * powerup inventory dock, and Spaced Retrieval Second Chance modal.
 */
function initLearningRunner() {
  const runnerApp = document.getElementById('learningRunnerApp');
  if (!runnerApp) return;

  const sessionCode = runnerApp.dataset.sessionCode;
  const participantId = parseInt(runnerApp.dataset.participantId, 10);
  const totalQuestions = parseInt(runnerApp.dataset.totalQuestions, 10);

  const audio = new QuizAudioEngine();
  let currentStep = 0;
  let activeSurge = false;

  // UI Elements
  const progressBar = document.getElementById('learningProgressBar');
  const streakCountSpan = document.getElementById('streakCount');
  const streakBadge = document.getElementById('streakBadge');
  const powerupNotice = document.getElementById('powerupNotice');
  const soundToggleBtn = document.getElementById('soundToggleBtn');

  // Powerup Buttons
  const btnFiftyFifty = document.getElementById('btnFiftyFifty');
  const btnDoubleSurge = document.getElementById('btnDoubleSurge');
  const btnSecondChance = document.getElementById('btnSecondChance');
  const countFiftyFifty = document.getElementById('countFiftyFifty');
  const countDoubleSurge = document.getElementById('countDoubleSurge');
  const countSecondChance = document.getElementById('countSecondChance');

  // Completion Elements
  const learningCompleteCard = document.getElementById('learningCompleteCard');
  const finalRedemptionPrompt = document.getElementById('finalRedemptionPrompt');
  const btnFinalRedemption = document.getElementById('btnFinalRedemption');

  // Redemption Modal Elements
  const redemptionModal = document.getElementById('redemptionModal');
  const redemptionPrompt = document.getElementById('redemptionQuestionPrompt');
  const redemptionOptionsContainer = document.getElementById('redemptionOptionsContainer');
  const redemptionFeedback = document.getElementById('redemptionFeedback');
  const redemptionSubmitBtn = document.getElementById('redemptionSubmitBtn');
  const redemptionCancelBtn = document.getElementById('redemptionCancelBtn');

  let activeRedemptionData = null;

  // Initialize Sound Toggle
  if (soundToggleBtn) {
    soundToggleBtn.textContent = audio.enabled ? '🔊 Sound ON' : '🔇 Sound OFF';
    soundToggleBtn.addEventListener('click', () => {
      const isEnabled = audio.toggle();
      soundToggleBtn.textContent = isEnabled ? '🔊 Sound ON' : '🔇 Sound OFF';
    });
  }

  function updateProgressBar() {
    if (progressBar && totalQuestions > 0) {
      const pct = Math.min(100, Math.round((currentStep / totalQuestions) * 100));
      progressBar.style.width = `${pct}%`;
    }
  }

  function triggerStreakAnimation() {
    if (streakBadge) {
      streakBadge.classList.remove('streak-bump');
      void streakBadge.offsetWidth; // Trigger reflow
      streakBadge.classList.add('streak-bump');
    }
  }

  function showPowerupNotice(message) {
    if (!powerupNotice) return;
    powerupNotice.textContent = message;
    powerupNotice.style.display = 'inline-block';
    setTimeout(() => {
      powerupNotice.style.display = 'none';
      powerupNotice.textContent = '';
    }, 4500);
  }

  /**
   * Refreshes live powerup inventory, streak, and button states from server.
   */
  async function refreshGameStatus() {
    try {
      const res = await fetch(`/session/${sessionCode}/game-status?participant_id=${participantId}`);
      if (!res.ok) return;
      const status = await res.json();

      // 1. Streak Counter
      if (streakCountSpan) {
        streakCountSpan.textContent = status.streak || 0;
      }

      // 2. Count Inventory
      const inv = status.inventory || [];
      const fiftyCount = inv.filter((p) => p === 'fifty_fifty').length;
      const surgeCount = inv.filter((p) => p === 'double_surge').length;
      const secondChanceCount = inv.filter((p) => p === 'second_chance').length;

      if (countFiftyFifty) countFiftyFifty.textContent = fiftyCount;
      if (countDoubleSurge) countDoubleSurge.textContent = surgeCount;
      if (countSecondChance) countSecondChance.textContent = secondChanceCount;

      // Current Question Type check
      const currentCard = document.getElementById(`stepCard_${currentStep}`);
      const isMcq = currentCard && currentCard.dataset.questionType === 'mcq';

      // 50:50 Availability
      if (btnFiftyFifty) {
        btnFiftyFifty.disabled = (fiftyCount === 0 || !isMcq);
      }

      // Double Surge Availability
      if (btnDoubleSurge) {
        if (activeSurge || status.active_multiplier > 1) {
          btnDoubleSurge.classList.add('surge-active');
          btnDoubleSurge.disabled = true;
        } else {
          btnDoubleSurge.classList.remove('surge-active');
          btnDoubleSurge.disabled = (surgeCount === 0);
        }
      }

      // Second Chance Availability (enforcing 3-question cooldown)
      if (btnSecondChance) {
        if (status.second_chance_ready) {
          btnSecondChance.disabled = false;
          btnSecondChance.classList.add('second-chance-ready');
          btnSecondChance.title = 'Second Chance Ready! Click to redeem a previously missed question.';
        } else if (secondChanceCount > 0) {
          btnSecondChance.disabled = true;
          btnSecondChance.classList.remove('second-chance-ready');
          btnSecondChance.title = 'Second Chance on cooldown: unlocks 3 questions after a missed answer.';
        } else {
          btnSecondChance.disabled = true;
          btnSecondChance.classList.remove('second-chance-ready');
          btnSecondChance.title = 'Second Chance powerup (unlocks every 3 correct answers)';
        }
      }

      // Check Final Redemption prompt if quiz is complete
      if (currentStep >= totalQuestions && finalRedemptionPrompt) {
        if (secondChanceCount > 0 && status.missed_questions_count > 0) {
          finalRedemptionPrompt.style.display = 'block';
        } else {
          finalRedemptionPrompt.style.display = 'none';
        }
      }
    } catch (err) {
      // Network error suppression
    }
  }

  /**
   * Handle Single Question Submission
   */
  async function submitStepAnswer(stepIndex) {
    const card = document.getElementById(`stepCard_${stepIndex}`);
    if (!card) return;

    const questionId = parseInt(card.dataset.questionId, 10);
    const questionType = card.dataset.questionType;
    let chosenAnswer = '';

    if (questionType === 'mcq' || questionType === 'true_false') {
      const checked = card.querySelector(`input[name="learning_q_${questionId}"]:checked`);
      if (!checked) {
        alert('Please select an answer option before checking.');
        return;
      }
      chosenAnswer = checked.value;
    } else {
      const textInput = card.querySelector('.short-answer-field');
      chosenAnswer = textInput ? textInput.value.trim() : '';
      if (!chosenAnswer) {
        alert('Please type an answer before checking.');
        return;
      }
    }

    const submitBtn = document.getElementById(`submitBtn_${stepIndex}`);
    const nextBtn = document.getElementById(`nextBtn_${stepIndex}`);
    const feedbackBox = document.getElementById(`feedback_${stepIndex}`);

    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Checking...';
    }

    try {
      const res = await fetch(`/session/${sessionCode}/answer`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          participant_id: participantId,
          question_id: questionId,
          answer_text: chosenAnswer,
          question_index: stepIndex,
          is_retry: false,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Error evaluating answer.');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Submit Answer & Check →';
        }
        return;
      }

      // Disable inputs on this card to prevent edits
      card.querySelectorAll('input').forEach((input) => {
        input.disabled = true;
      });

      // Hide Submit, Reveal Next
      if (submitBtn) submitBtn.style.display = 'none';
      if (nextBtn) nextBtn.style.display = 'inline-block';

      // Render Feedback & Audio
      if (data.is_correct) {
        audio.playSuccess();
        triggerStreakAnimation();

        const ptsText = data.points_awarded > 0 ? ` (+${data.points_awarded} pts)` : '';
        feedbackBox.className = 'feedback-box feedback-correct';
        feedbackBox.innerHTML = `<span>✓ Correct! Well done.${ptsText}</span>`;
        feedbackBox.style.display = 'flex';

        if (data.powerup_awarded) {
          audio.playPowerupUnlock();
          const powerupLabels = {
            fifty_fifty: '🎯 50:50',
            double_surge: '⚡ Double Surge',
            second_chance: '🛡️ Second Chance',
          };
          const name = powerupLabels[data.powerup_awarded] || data.powerup_awarded;
          showPowerupNotice(`🎉 Streak Reward! Unlocked ${name}!`);
        }
      } else {
        audio.playError();
        feedbackBox.className = 'feedback-box feedback-incorrect';
        feedbackBox.innerHTML = `<span>✕ Incorrect</span>`;
        feedbackBox.style.display = 'flex';
      }

      // Reset local surge state
      activeSurge = false;
      const surgeBadge = document.getElementById(`surgeBadge_${stepIndex}`);
      if (surgeBadge) surgeBadge.style.display = 'none';

      // Refresh status dock
      await refreshGameStatus();
    } catch (err) {
      alert('A network error occurred while submitting your answer.');
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Answer & Check →';
      }
    }
  }

  /**
   * Advance to the next question step or complete quiz.
   */
  function advanceStep(stepIndex) {
    const currentCard = document.getElementById(`stepCard_${stepIndex}`);
    if (currentCard) currentCard.style.display = 'none';

    currentStep = stepIndex + 1;
    updateProgressBar();

    if (currentStep < totalQuestions) {
      const nextCard = document.getElementById(`stepCard_${currentStep}`);
      if (nextCard) {
        nextCard.style.display = 'block';
        nextCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
      refreshGameStatus();
    } else {
      // All questions answered
      const questionsContainer = document.getElementById('learningQuestionsContainer');
      if (questionsContainer) questionsContainer.style.display = 'none';
      if (learningCompleteCard) {
        learningCompleteCard.style.display = 'block';
        learningCompleteCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
      refreshGameStatus();
    }
  }

  // --------------------------------------------------------------------------
  // Attach Step Button Listeners (CSP Level 3 Compliant)
  // --------------------------------------------------------------------------
  document.querySelectorAll('.btn-submit-step').forEach((btn) => {
    btn.addEventListener('click', () => {
      const stepIdx = parseInt(btn.dataset.stepIndex, 10);
      submitStepAnswer(stepIdx);
    });
  });

  document.querySelectorAll('.btn-next-step').forEach((btn) => {
    btn.addEventListener('click', () => {
      const stepIdx = parseInt(btn.dataset.stepIndex, 10);
      advanceStep(stepIdx);
    });
  });

  // --------------------------------------------------------------------------
  // Powerup 1: 50:50 Distractor Elimination
  // --------------------------------------------------------------------------
  if (btnFiftyFifty) {
    btnFiftyFifty.addEventListener('click', async () => {
      const currentCard = document.getElementById(`stepCard_${currentStep}`);
      if (!currentCard) return;

      const questionId = parseInt(currentCard.dataset.questionId, 10);
      btnFiftyFifty.disabled = true;

      try {
        const res = await fetch(`/session/${sessionCode}/powerup`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            participant_id: participantId,
            powerup: 'fifty_fifty',
            current_question_id: questionId,
            current_question_index: currentStep,
          }),
        });

        const data = await res.json();
        if (!res.ok) {
          alert(data.detail || 'Could not activate 50:50.');
          await refreshGameStatus();
          return;
        }

        audio.playPowerupUnlock();

        // Mark eliminated choices on active card
        const eliminated = data.eliminated_options || [];
        eliminated.forEach((optText) => {
          const optLabel = currentCard.querySelector(`.option-label[data-option-value="${optText}"]`);
          if (optLabel) {
            optLabel.classList.add('eliminated');
            const radio = optLabel.querySelector('input[type="radio"]');
            if (radio) {
              radio.disabled = true;
              radio.checked = false;
            }
          }
        });

        await refreshGameStatus();
      } catch (err) {
        alert('Network error activating 50:50.');
        await refreshGameStatus();
      }
    });
  }

  // --------------------------------------------------------------------------
  // Powerup 2: Double Surge (2× Multiplier)
  // --------------------------------------------------------------------------
  if (btnDoubleSurge) {
    btnDoubleSurge.addEventListener('click', async () => {
      const currentCard = document.getElementById(`stepCard_${currentStep}`);
      if (!currentCard) return;

      const questionId = parseInt(currentCard.dataset.questionId, 10);
      btnDoubleSurge.disabled = true;

      try {
        const res = await fetch(`/session/${sessionCode}/powerup`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            participant_id: participantId,
            powerup: 'double_surge',
            current_question_id: questionId,
            current_question_index: currentStep,
          }),
        });

        const data = await res.json();
        if (!res.ok) {
          alert(data.detail || 'Could not activate Double Surge.');
          await refreshGameStatus();
          return;
        }

        audio.playDoubleSurge();
        activeSurge = true;

        const surgeBadge = document.getElementById(`surgeBadge_${currentStep}`);
        if (surgeBadge) surgeBadge.style.display = 'inline-block';

        btnDoubleSurge.classList.add('surge-active');
        await refreshGameStatus();
      } catch (err) {
        alert('Network error activating Double Surge.');
        await refreshGameStatus();
      }
    });
  }

  // --------------------------------------------------------------------------
  // Powerup 3: Spaced Retrieval Second Chance & Final Redemption
  // --------------------------------------------------------------------------
  async function triggerSecondChance(isFinal = false) {
    const currentCard = document.getElementById(`stepCard_${currentStep}`);
    const currentQId = currentCard ? parseInt(currentCard.dataset.questionId, 10) : null;

    try {
      const res = await fetch(`/session/${sessionCode}/powerup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          participant_id: participantId,
          powerup: 'second_chance',
          current_question_id: currentQId,
          current_question_index: currentStep,
          is_final_round: isFinal,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Could not activate Second Chance.');
        await refreshGameStatus();
        return;
      }

      audio.playPowerupUnlock();
      activeRedemptionData = data.retry_question;

      // Render Modal Content
      if (redemptionPrompt) {
        redemptionPrompt.textContent = activeRedemptionData.question_text;
      }

      if (redemptionOptionsContainer) {
        redemptionOptionsContainer.innerHTML = '';
        const opts = activeRedemptionData.options || [];

        if (activeRedemptionData.question_type === 'mcq' || activeRedemptionData.question_type === 'true_false') {
          const choices = (opts && opts.length > 0) ? opts : ['True', 'False'];
          choices.forEach((opt) => {
            const label = document.createElement('label');
            label.className = 'option-label';
            label.innerHTML = `
              <input type="radio" name="redemptionOption" value="${escapeHtml(opt)}">
              <span>${escapeHtml(opt)}</span>
            `;
            redemptionOptionsContainer.appendChild(label);
          });
        } else {
          redemptionOptionsContainer.innerHTML = `
            <div class="form-group">
              <input type="text" id="redemptionTextInput" class="form-control" placeholder="Type your retry answer here..." autocomplete="off">
            </div>
          `;
        }
      }

      if (redemptionFeedback) {
        redemptionFeedback.style.display = 'none';
        redemptionFeedback.innerHTML = '';
      }

      if (redemptionSubmitBtn) {
        redemptionSubmitBtn.disabled = false;
        redemptionSubmitBtn.textContent = 'Submit Redemption Answer';
      }

      if (redemptionModal) {
        redemptionModal.classList.add('open');
      }
    } catch (err) {
      alert('Network error activating Second Chance.');
    }
  }

  if (btnSecondChance) {
    btnSecondChance.addEventListener('click', () => triggerSecondChance(false));
  }

  if (btnFinalRedemption) {
    btnFinalRedemption.addEventListener('click', () => triggerSecondChance(true));
  }

  if (redemptionCancelBtn && redemptionModal) {
    redemptionCancelBtn.addEventListener('click', () => {
      redemptionModal.classList.remove('open');
      activeRedemptionData = null;
      refreshGameStatus();
    });
  }

  // Handle Redemption Submit
  if (redemptionSubmitBtn) {
    redemptionSubmitBtn.addEventListener('click', async () => {
      if (!activeRedemptionData) return;

      let chosen = '';
      if (activeRedemptionData.question_type === 'mcq' || activeRedemptionData.question_type === 'true_false') {
        const checked = redemptionOptionsContainer.querySelector('input[name="redemptionOption"]:checked');
        if (!checked) {
          alert('Please choose an answer for your redemption attempt.');
          return;
        }
        chosen = checked.value;
      } else {
        const textIn = document.getElementById('redemptionTextInput');
        chosen = textIn ? textIn.value.trim() : '';
        if (!chosen) {
          alert('Please type an answer for your redemption attempt.');
          return;
        }
      }

      redemptionSubmitBtn.disabled = true;
      redemptionSubmitBtn.textContent = 'Grading...';

      try {
        const res = await fetch(`/session/${sessionCode}/answer`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            participant_id: participantId,
            question_id: activeRedemptionData.id,
            answer_text: chosen,
            question_index: currentStep,
            is_retry: true,
          }),
        });

        const data = await res.json();
        if (!res.ok) {
          alert(data.detail || 'Error evaluating redemption answer.');
          redemptionSubmitBtn.disabled = false;
          redemptionSubmitBtn.textContent = 'Submit Redemption Answer';
          return;
        }

        if (data.is_correct) {
          audio.playSuccess();
          triggerStreakAnimation();
          redemptionFeedback.className = 'feedback-box feedback-correct';
          redemptionFeedback.innerHTML = `<span>✓ Redeemed! Correct answer. Points restored (+${data.points_awarded} pts).</span>`;
        } else {
          audio.playError();
          redemptionFeedback.className = 'feedback-box feedback-incorrect';
          redemptionFeedback.innerHTML = `<span>✕ Redemption Missed.</span>`;
        }
        redemptionFeedback.style.display = 'flex';

        // Disable modal options
        redemptionOptionsContainer.querySelectorAll('input').forEach((inp) => {
          inp.disabled = true;
        });

        // Close after brief delay
        setTimeout(() => {
          if (redemptionModal) redemptionModal.classList.remove('open');
          activeRedemptionData = null;
          refreshGameStatus();
        }, 1800);
      } catch (err) {
        alert('Network error submitting redemption answer.');
        redemptionSubmitBtn.disabled = false;
        redemptionSubmitBtn.textContent = 'Submit Redemption Answer';
      }
    });
  }

  // Initial load
  updateProgressBar();
  refreshGameStatus();
}

/**
 * Live Session Results Auto-Monitor
 * Performs a simple 4-second polling fetch against /api/sessions/{id}/results while session is active.
 * Pauses automatically when tab is hidden (document.visibilityState === 'hidden') to conserve client resources.
 * Future Kaizen: Upgrade to adaptive decay-and-burst polling when scaling up.
 */
function initSessionResultsMonitor() {
  const monitor = document.getElementById('sessionResultsMonitor');
  if (!monitor) return;

  const sessionId = monitor.dataset.sessionId;
  let sessionStatus = monitor.dataset.sessionStatus;
  const quizMode = monitor.dataset.quizMode || 'class_test';
  const sessionCode = monitor.dataset.sessionCode || '';

  if (!sessionId || sessionStatus !== 'active') return;

  const statParticipants = document.getElementById('statTotalParticipants');
  const statSubmissions = document.getElementById('statTotalSubmissions');
  const statAvg = document.getElementById('statAverageScore');
  const statHigh = document.getElementById('statHighestScore');
  const liveSyncBadge = document.getElementById('liveSyncStatus');
  const statusBadge = document.getElementById('sessionStatusBadge');
  const leaderboardContainer = document.getElementById('leaderboardContainer');
  const questionStatsContainer = document.getElementById('questionStatsContainer');

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  async function pollResults() {
    // Skip if page is not visible
    if (document.visibilityState === 'hidden') return;

    try {
      const res = await fetch(`/api/sessions/${sessionId}/results`, {
        headers: { 'Accept': 'application/json' }
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 404) {
          clearInterval(pollTimer);
        }
        return;
      }

      const data = await res.json();

      // Update stat cards
      if (statParticipants) statParticipants.textContent = data.total_participants;
      if (statSubmissions) statSubmissions.textContent = data.total_submissions;
      if (statAvg) {
        statAvg.innerHTML = `${data.average_score} <span style="font-size: 1rem; color: var(--text-muted);">/ ${data.max_score}</span>`;
      }
      if (statHigh) {
        statHigh.innerHTML = `${data.highest_score} <span style="font-size: 1rem; color: var(--text-muted);">/ ${data.max_score}</span>`;
      }

      // Update status if session ended remotely
      if (data.status !== 'active') {
        sessionStatus = data.status;
        clearInterval(pollTimer);
        if (liveSyncBadge) liveSyncBadge.style.display = 'none';
        if (statusBadge) {
          statusBadge.className = 'badge badge-ended';
          statusBadge.textContent = 'ended';
        }
      }

      // Update Leaderboard
      if (leaderboardContainer) {
        if (!data.leaderboard || data.leaderboard.length === 0) {
          leaderboardContainer.innerHTML = `
            <p id="leaderboardEmptyMsg" style="text-align: center; color: var(--text-muted); padding: 2rem;">
              No participants have joined this session yet. Share session code <code>${escapeHtml(sessionCode)}</code> with students!
            </p>
          `;
        } else {
          const isLearning = (data.quiz_mode || quizMode) === 'learning';
          let rowsHtml = '';
          data.leaderboard.forEach((p, idx) => {
            let rankSymbol = `#${idx + 1}`;
            if (p.has_submitted) {
              if (idx === 0) rankSymbol = '🥇';
              else if (idx === 1) rankSymbol = '🥈';
              else if (idx === 2) rankSymbol = '🥉';
            }

            const pctColor = p.percentage >= 50 ? 'var(--success)' : 'var(--danger)';
            const learningCols = isLearning ? `
              <td><span class="badge badge-secondary">🔥 ${p.peak_streak || 0}</span></td>
              <td><span class="badge badge-primary">${p.powerups_used || 0} used</span></td>
              <td><span class="badge badge-warning">${p.retries || 0}</span></td>
            ` : '';

            const statusBadgeHtml = p.has_submitted
              ? '<span class="badge badge-active">Submitted</span>'
              : '<span class="badge badge-warning">In Progress</span>';

            rowsHtml += `
              <tr>
                <td>${rankSymbol}</td>
                <td><strong>${escapeHtml(p.student_name)}</strong></td>
                <td><code>${escapeHtml(p.student_identifier)}</code></td>
                <td><strong>${p.score}</strong> / ${p.max_score}</td>
                <td>
                  <span style="font-weight: 600; color: ${pctColor};">
                    ${p.percentage}%
                  </span>
                </td>
                ${learningCols}
                <td>${statusBadgeHtml}</td>
              </tr>
            `;
          });

          const learningHeaders = isLearning ? `
            <th>Peak Streak</th>
            <th>Powerups</th>
            <th>Retries</th>
          ` : '';

          leaderboardContainer.innerHTML = `
            <div class="table-responsive">
              <table class="table">
                <thead>
                  <tr>
                    <th style="width: 60px;">Rank</th>
                    <th>Student Name</th>
                    <th>Roll Number / ID</th>
                    <th>Score</th>
                    <th>Percentage</th>
                    ${learningHeaders}
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody id="leaderboardTbody">
                  ${rowsHtml}
                </tbody>
              </table>
            </div>
          `;
        }
      }

      // Update Question Stats if container exists
      if (questionStatsContainer && data.question_stats) {
        if (data.question_stats.length === 0) {
          questionStatsContainer.innerHTML = `
            <p id="questionStatsEmptyMsg" style="text-align: center; color: var(--text-muted); padding: 1.5rem;">
              No question data available.
            </p>
          `;
        } else {
          let qRows = '';
          data.question_stats.forEach((q, idx) => {
            const barColor = q.accuracy_rate >= 70 ? 'var(--success)' : (q.accuracy_rate >= 40 ? 'var(--warning)' : 'var(--danger)');
            qRows += `
              <tr>
                <td>${idx + 1}</td>
                <td>${escapeHtml(q.question_text)}</td>
                <td><span class="badge badge-secondary">${escapeHtml((q.question_type || '').toUpperCase())}</span></td>
                <td>${q.correct_responses} / ${q.total_responses}</td>
                <td>
                  <div style="display: flex; align-items: center; gap: 0.6rem;">
                    <div style="flex: 1; max-width: 120px; background: #e2e8f0; height: 8px; border-radius: 4px; overflow: hidden;">
                      <div style="background: ${barColor}; height: 100%; width: ${q.accuracy_rate}%;"></div>
                    </div>
                    <span style="font-weight: 600; font-size: 0.85rem;">${q.accuracy_rate}%</span>
                  </div>
                </td>
              </tr>
            `;
          });

          questionStatsContainer.innerHTML = `
            <div class="table-responsive">
              <table class="table">
                <thead>
                  <tr>
                    <th style="width: 50px;">#</th>
                    <th>Question Prompt</th>
                    <th>Type</th>
                    <th>Correct / Total</th>
                    <th>Accuracy Rate</th>
                  </tr>
                </thead>
                <tbody id="questionStatsTbody">
                  ${qRows}
                </tbody>
              </table>
            </div>
          `;
        }
      }
    } catch (err) {
      // Ignore background network transient hiccups
    }
  }

  // Poll every 4 seconds (simple, easy live sync)
  const pollTimer = setInterval(pollResults, 4000);
}

/**
 * Click-to-Copy interaction for Session Code Hero Badge
 */
function initSessionCodeCopy() {
  const badge = document.getElementById('sessionCodeBadge');
  if (!badge) return;

  badge.addEventListener('click', async () => {
    const code = badge.dataset.code || badge.textContent.trim();
    if (!code) return;

    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(code);
      } else {
        const temp = document.createElement('textarea');
        temp.value = code;
        document.body.appendChild(temp);
        temp.select();
        document.execCommand('copy');
        document.body.removeChild(temp);
      }

      const originalText = badge.textContent;
      badge.textContent = '✓ COPIED!';
      badge.style.background = 'rgba(16, 185, 129, 0.2)';
      badge.style.borderColor = 'var(--success)';
      badge.style.color = 'var(--success)';

      setTimeout(() => {
        badge.textContent = originalText;
        badge.style.background = 'rgba(59, 130, 246, 0.1)';
        badge.style.borderColor = 'rgba(59, 130, 246, 0.35)';
        badge.style.color = 'var(--primary)';
      }, 1500);
    } catch (e) {
      // Graceful fallback: text is already highlighted via user-select: all
    }
  });
}

/**
 * Multi-path registration tab switcher (Solo Educator / Register Institution / Join Institution).
 */
function initOnboardingTabs() {
  const tabsRoot = document.getElementById('onboardingTabs');
  if (!tabsRoot) return;

  const tabs = tabsRoot.querySelectorAll('[data-onboarding-tab]');
  tabs.forEach((tabBtn) => {
    tabBtn.addEventListener('click', () => {
      const target = tabBtn.getAttribute('data-onboarding-tab');
      tabs.forEach((b) => b.classList.remove('active'));
      tabBtn.classList.add('active');

      document.querySelectorAll('.onboarding-panel').forEach((panel) => {
        panel.classList.remove('active');
      });
      const targetPanel = document.getElementById(`onboarding-panel-${target}`);
      if (targetPanel) targetPanel.classList.add('active');
    });
  });
}

/**
 * Auto-submit multi-institution workspace switcher when selection changes.
 */
function initWorkspaceSwitcher() {
  const select = document.getElementById('workspaceSwitcherSelect');
  const form = document.getElementById('workspaceSwitchForm');
  if (!select || !form) return;

  select.addEventListener('change', () => {
    form.submit();
  });
}

/**
 * Real CBT 5-State NTA Exam Runner Engine (Phase 5).
 * Handles continuous autosave, server-synced timer, palette transitions, and Poka-Yoke submission.
 */
function initCBTRunner() {
  const root = document.getElementById('cbtRunnerApp');
  if (!root) return;

  const sessionCode = root.dataset.sessionCode || '';
  const admitCode = root.dataset.admitCode || '';
  const cards = Array.from(document.querySelectorAll('.cbt-question-card'));
  const palBtns = Array.from(document.querySelectorAll('.cbt-palette-btn'));
  if (!cards.length || !sessionCode) return;

  let currentIdx = 0;
  let remainingSeconds = Math.max(0, Number(root.dataset.remainingSeconds || 0));
  let isFinalized = false;
  let shortDebounceTimer = null;

  const timerDisplay = document.getElementById('cbtTimerDisplay');
  const saveStatus = document.getElementById('cbtSaveStatus');
  const btnPrev = document.getElementById('cbtBtnPrev');
  const btnNextOnly = document.getElementById('cbtBtnNextOnly');
  const btnClear = document.getElementById('cbtBtnClear');
  const btnMarkReview = document.getElementById('cbtBtnMarkReview');
  const btnSaveNext = document.getElementById('cbtBtnSaveNext');
  const btnOpenSubmit = document.getElementById('cbtBtnOpenSubmit');

  const submitModal = document.getElementById('cbtSubmitModal');
  const submitCancel = document.getElementById('cbtSubmitCancel');
  const submitConfirm = document.getElementById('cbtSubmitConfirm');

  function formatDuration(totalSec) {
    const clamped = Math.max(0, Math.floor(totalSec));
    const hrs = Math.floor(clamped / 3600);
    const mins = Math.floor((clamped % 3600) / 60);
    const secs = clamped % 60;
    return [hrs, mins, secs].map((n) => String(n).padStart(2, '0')).join(':');
  }

  function renderTimer() {
    if (!timerDisplay) return;
    timerDisplay.textContent = formatDuration(remainingSeconds);
    timerDisplay.classList.toggle('cbt-timer-urgent', remainingSeconds <= 300);
  }

  function readCardAnswer(card) {
    const radios = card.querySelectorAll('.cbt-answer-radio');
    if (radios.length) {
      const checked = Array.from(radios).find((r) => r.checked);
      return checked ? checked.value.trim() : '';
    }
    const textInput = card.querySelector('.cbt-answer-text');
    return textInput ? textInput.value.trim() : '';
  }

  function updateLegendCounts() {
    const counts = {
      not_visited: 0,
      not_answered: 0,
      answered: 0,
      marked_review: 0,
      answered_marked_review: 0,
    };
    cards.forEach((c) => {
      const st = c.dataset.paletteState || 'not_visited';
      if (Object.prototype.hasOwnProperty.call(counts, st)) {
        counts[st] += 1;
      }
    });
    const setTxt = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };
    setTxt('cntNotVisited', counts.not_visited);
    setTxt('cntNotAnswered', counts.not_answered);
    setTxt('cntAnswered', counts.answered);
    setTxt('cntMarkedReview', counts.marked_review);
    setTxt('cntAnsweredMarked', counts.answered_marked_review);
    setTxt('sumAnswered', counts.answered);
    setTxt('sumAnsweredMarked', counts.answered_marked_review);
    setTxt('sumMarkedReview', counts.marked_review);
    setTxt('sumNotAnswered', counts.not_answered);
    setTxt('sumNotVisited', counts.not_visited);
  }

  function applyLocalState(idx, state, ans) {
    const card = cards[idx];
    const palBtn = palBtns[idx];
    if (!card || !palBtn) return;

    card.dataset.paletteState = state;
    card.dataset.selectedAnswer = ans || '';
    palBtn.className = `cbt-palette-btn cbt-state-${state}${idx === currentIdx ? ' is-current' : ''}`;
    palBtn.dataset.paletteState = state;
    updateLegendCounts();
  }

  function redirectSubmitted() {
    if (isFinalized) return;
    isFinalized = true;
    const suffix = admitCode ? `?admit_code=${encodeURIComponent(admitCode)}` : '';
    window.location.href = `/cbt/${encodeURIComponent(sessionCode)}/submitted${suffix}`;
  }

  async function syncResponseToServer(idx, state, ans) {
    const card = cards[idx];
    if (!card || isFinalized) return;
    if (saveStatus) saveStatus.textContent = 'Saving...';

    const payload = {
      question_id: Number(card.dataset.questionId),
      selected_answer: ans || null,
      palette_state: state,
      time_spent_sec: Number(card.dataset.timeSpent || 0),
      admit_code: admitCode || null,
    };

    try {
      const resp = await fetch(`/api/cbt/sessions/${encodeURIComponent(sessionCode)}/response`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (resp.status === 409) {
        redirectSubmitted();
        return;
      }
      if (!resp.ok) {
        if (saveStatus) saveStatus.textContent = 'Save warning — retry shortly';
        return;
      }
      const data = await resp.json();
      if (typeof data.remaining_seconds === 'number') {
        remainingSeconds = data.remaining_seconds;
        renderTimer();
      }
      if (saveStatus) saveStatus.textContent = 'Synced with server';
    } catch (err) {
      if (saveStatus) saveStatus.textContent = 'Offline — will sync on reconnect';
    }
  }

  function showQuestion(nextIdx) {
    if (nextIdx < 0 || nextIdx >= cards.length) return;
    cards.forEach((c, i) => {
      c.style.display = i === nextIdx ? 'block' : 'none';
    });
    palBtns.forEach((b, i) => {
      b.classList.toggle('is-current', i === nextIdx);
    });
    currentIdx = nextIdx;

    const activeCard = cards[currentIdx];
    if (activeCard.dataset.paletteState === 'not_visited') {
      const ans = readCardAnswer(activeCard);
      const targetState = ans ? 'answered' : 'not_answered';
      applyLocalState(currentIdx, targetState, ans);
      syncResponseToServer(currentIdx, targetState, ans);
    }
    if (btnPrev) btnPrev.disabled = currentIdx === 0;
  }

  function advanceNext() {
    if (currentIdx < cards.length - 1) {
      showQuestion(currentIdx + 1);
    }
  }

  // Initial question Q1 enters as not_answered if never visited yet
  renderTimer();
  showQuestion(0);

  // Continuous autosave on answer edits
  cards.forEach((card, idx) => {
    card.querySelectorAll('.cbt-answer-radio').forEach((radio) => {
      radio.addEventListener('change', () => {
        const ans = readCardAnswer(card);
        const curState = card.dataset.paletteState;
        const nextState =
          curState === 'marked_review' || curState === 'answered_marked_review'
            ? 'answered_marked_review'
            : 'answered';
        applyLocalState(idx, nextState, ans);
        syncResponseToServer(idx, nextState, ans);
      });
    });

    const textInput = card.querySelector('.cbt-answer-text');
    if (textInput) {
      textInput.addEventListener('input', () => {
        clearTimeout(shortDebounceTimer);
        shortDebounceTimer = setTimeout(() => {
          const ans = readCardAnswer(card);
          const curState = card.dataset.paletteState;
          const nextState = ans
            ? (curState === 'marked_review' || curState === 'answered_marked_review'
                ? 'answered_marked_review'
                : 'answered')
            : (curState === 'marked_review' || curState === 'answered_marked_review'
                ? 'marked_review'
                : 'not_answered');
          applyLocalState(idx, nextState, ans);
          syncResponseToServer(idx, nextState, ans);
        }, 350);
      });
    }
  });

  palBtns.forEach((btn, idx) => {
    btn.addEventListener('click', () => showQuestion(idx));
  });

  if (btnPrev) {
    btnPrev.addEventListener('click', () => {
      if (currentIdx > 0) showQuestion(currentIdx - 1);
    });
  }

  if (btnNextOnly) {
    btnNextOnly.addEventListener('click', advanceNext);
  }

  if (btnClear) {
    btnClear.addEventListener('click', () => {
      const card = cards[currentIdx];
      card.querySelectorAll('.cbt-answer-radio').forEach((r) => {
        r.checked = false;
      });
      const textInput = card.querySelector('.cbt-answer-text');
      if (textInput) textInput.value = '';
      applyLocalState(currentIdx, 'not_answered', '');
      syncResponseToServer(currentIdx, 'not_answered', '');
    });
  }

  if (btnMarkReview) {
    btnMarkReview.addEventListener('click', () => {
      const card = cards[currentIdx];
      const ans = readCardAnswer(card);
      const targetState = ans ? 'answered_marked_review' : 'marked_review';
      applyLocalState(currentIdx, targetState, ans);
      syncResponseToServer(currentIdx, targetState, ans);
      advanceNext();
    });
  }

  if (btnSaveNext) {
    btnSaveNext.addEventListener('click', () => {
      const card = cards[currentIdx];
      const ans = readCardAnswer(card);
      const targetState = ans ? 'answered' : 'not_answered';
      applyLocalState(currentIdx, targetState, ans);
      syncResponseToServer(currentIdx, targetState, ans);
      advanceNext();
    });
  }

  async function finalizeSubmission() {
    if (isFinalized) return;
    if (submitConfirm) submitConfirm.disabled = true;
    try {
      await fetch(`/api/cbt/sessions/${encodeURIComponent(sessionCode)}/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ admit_code: admitCode || null }),
      });
      redirectSubmitted();
    } catch (err) {
      if (submitConfirm) submitConfirm.disabled = false;
    }
  }

  if (btnOpenSubmit && submitModal) {
    btnOpenSubmit.addEventListener('click', () => {
      updateLegendCounts();
      submitModal.classList.add('open');
    });
  }
  if (submitCancel && submitModal) {
    submitCancel.addEventListener('click', () => submitModal.classList.remove('open'));
  }
  if (submitConfirm) {
    submitConfirm.addEventListener('click', finalizeSubmission);
  }

  // Authoritative second countdown + periodic server UTC heartbeat
  let tickCount = 0;
  setInterval(async () => {
    if (isFinalized) return;
    const activeCard = cards[currentIdx];
    if (activeCard) {
      activeCard.dataset.timeSpent = String(Number(activeCard.dataset.timeSpent || 0) + 1);
    }
    remainingSeconds = Math.max(0, remainingSeconds - 1);
    renderTimer();

    if (remainingSeconds <= 0) {
      await finalizeSubmission();
      return;
    }

    tickCount += 1;
    if (tickCount % 20 === 0) {
      try {
        const hb = await fetch(`/api/cbt/sessions/${encodeURIComponent(sessionCode)}/heartbeat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ admit_code: admitCode || null }),
        });
        if (hb.ok) {
          const data = await hb.json();
          if (data.expired) {
            redirectSubmitted();
            return;
          }
          if (typeof data.remaining_seconds === 'number') {
            remainingSeconds = data.remaining_seconds;
            renderTimer();
          }
          if (Array.isArray(data.warnings) && data.warnings.length > 0) {
            const banner = document.getElementById('cbtProctorWarningBanner');
            const bannerText = document.getElementById('cbtProctorWarningText');
            if (banner && bannerText) {
              bannerText.textContent = data.warnings[data.warnings.length - 1];
              banner.style.display = 'block';
            }
          }
        }
      } catch (err) {
        // Ignore transient disconnect on heartbeat; next sync recovers cleanly
      }
    }
  }, 1000);

  // Non-invasive browser integrity telemetry (tab blur, fullscreen exit, copy attempt, network state)
  function sendTelemetry(eventType, details) {
    if (isFinalized) return;
    try {
      fetch(`/api/cbt/sessions/${encodeURIComponent(sessionCode)}/telemetry`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        keepalive: true,
        body: JSON.stringify({
          event_type: eventType,
          details: details || null,
          admit_code: admitCode || null,
        }),
      }).catch(() => {});
    } catch (e) {
      // Never block active exam flow
    }
  }

  let hasEnteredFullscreen = false;
  const fsBtn = document.getElementById('cbtBtnFullscreen');
  if (fsBtn && root.requestFullscreen) {
    fsBtn.addEventListener('click', () => {
      root.requestFullscreen().then(() => {
        hasEnteredFullscreen = true;
      }).catch(() => {});
    });
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      sendTelemetry('tab_blur', { question_index: currentIdx });
    }
  });

  document.addEventListener('fullscreenchange', () => {
    if (document.fullscreenElement) {
      hasEnteredFullscreen = true;
    } else if (hasEnteredFullscreen) {
      sendTelemetry('fullscreen_exit', { question_index: currentIdx });
    }
  });

  root.addEventListener('copy', (ev) => {
    ev.preventDefault();
    sendTelemetry('copy_attempt', { action: 'copy' });
  });
  root.addEventListener('cut', (ev) => {
    ev.preventDefault();
    sendTelemetry('copy_attempt', { action: 'cut' });
  });
  root.addEventListener('contextmenu', (ev) => {
    ev.preventDefault();
    sendTelemetry('copy_attempt', { action: 'contextmenu' });
  });
  window.addEventListener('offline', () => sendTelemetry('disconnected', null));
  window.addEventListener('online', () => sendTelemetry('reconnected', null));
}


