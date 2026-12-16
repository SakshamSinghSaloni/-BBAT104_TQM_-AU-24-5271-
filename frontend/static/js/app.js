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
  initInstitutionMembersMonitor();
  initAdminPendingMonitor();
  initWorkspaceNotificationBanner();
  initMemberWorkspaceSync();
  initSessionCodeCopy();
  initOnboardingTabs();
  initWorkspaceSwitcher();
  initCBTRunner();
  initControllerCbtMonitor();
  initProctorConsoleMonitor();
  initCbtSubmittedMonitor();
  initDiagnosticReportControls();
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

  const allowedConfirmVariants = new Set(['btn-danger', 'btn-primary', 'btn-success', 'btn-secondary']);

  document.addEventListener('submit', (e) => {
    const form = e.target && typeof e.target.closest === 'function' ? e.target.closest('form[data-confirm]') : null;
    if (!form) return;

    e.preventDefault();
    activeForm = form;
    activeMode = 'confirm';
    resetModalControls();

    const title = form.getAttribute('data-confirm-title') || 'Confirm Action';
    const message = form.getAttribute('data-confirm') || 'Are you sure you want to proceed with this operation?';
    const submitLabel = form.getAttribute('data-confirm-submit-label') || 'Confirm';
    const cancelLabel = form.getAttribute('data-confirm-cancel-label') || 'Cancel';
    const variant = form.getAttribute('data-confirm-variant') || 'btn-danger';

    if (modalTitle) modalTitle.textContent = title;
    if (modalMessage) modalMessage.textContent = message;
    if (cancelBtn) cancelBtn.textContent = cancelLabel;
    if (confirmBtn) {
      confirmBtn.className = `btn ${allowedConfirmVariants.has(variant) ? variant : 'btn-danger'} btn-sm`;
      confirmBtn.textContent = submitLabel;
      confirmBtn.disabled = false;
    }

    modalOverlay.classList.add('open');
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
  const aliasInput = document.getElementById('short_answer_aliases_input');
  const addAliasBtn = document.getElementById('addShortAliasBtn');
  const aliasesHidden = document.getElementById('shortAnswerAliasesHidden');
  const aliasChipsWrap = document.getElementById('shortAnswerAliasChips');
  const addQuestionForm = document.getElementById('addQuestionForm');

  if (!typeSelect) return;

  const aliases = [];

  function normalizeAlias(raw) {
    return String(raw || '').trim().replace(/\s+/g, ' ');
  }

  function syncAliasesField() {
    if (aliasesHidden) {
      aliasesHidden.value = JSON.stringify(aliases);
    }
  }

  function renderAliasChips() {
    if (!aliasChipsWrap) return;
    aliasChipsWrap.textContent = '';
    aliases.forEach((label, idx) => {
      const chip = document.createElement('span');
      chip.className = 'alias-pill';

      const textSpan = document.createElement('span');
      textSpan.textContent = label;
      chip.appendChild(textSpan);

      const removeBtn = document.createElement('button');
      removeBtn.type = 'button';
      removeBtn.className = 'alias-pill-remove';
      removeBtn.setAttribute('aria-label', `Remove ${label}`);
      removeBtn.textContent = '×';
      removeBtn.addEventListener('click', () => {
        aliases.splice(idx, 1);
        syncAliasesField();
        renderAliasChips();
      });
      chip.appendChild(removeBtn);

      aliasChipsWrap.appendChild(chip);
    });
  }

  function addAliasesFromRaw(rawText) {
    if (!rawText) return;
    const primaryFolded = normalizeAlias(shortAnswerInput ? shortAnswerInput.value : '').toLowerCase();
    const parts = String(rawText).split(/[|,]+/);
    let changed = false;

    for (const part of parts) {
      const cleaned = normalizeAlias(part);
      if (!cleaned) continue;
      const folded = cleaned.toLowerCase();
      if (folded === primaryFolded) continue;
      if (aliases.some((existing) => existing.toLowerCase() === folded)) continue;
      if (aliases.length >= 9) break; // Max 10 total accepted answers (1 primary + 9 alternates)
      aliases.push(cleaned);
      changed = true;
    }

    if (changed) {
      syncAliasesField();
      renderAliasChips();
    }
  }

  if (addAliasBtn && aliasInput) {
    addAliasBtn.addEventListener('click', () => {
      addAliasesFromRaw(aliasInput.value);
      aliasInput.value = '';
      aliasInput.focus();
    });

    aliasInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        addAliasesFromRaw(aliasInput.value);
        aliasInput.value = '';
      }
    });
  }

  if (addQuestionForm && aliasInput) {
    addQuestionForm.addEventListener('submit', () => {
      if (typeSelect.value === 'short_answer' && aliasInput.value.trim()) {
        addAliasesFromRaw(aliasInput.value);
        aliasInput.value = '';
      }
      syncAliasesField();
    });
  }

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
      if (aliasInput) aliasInput.disabled = !isShort;
      if (addAliasBtn) addAliasBtn.disabled = !isShort;
      if (aliasesHidden) aliasesHidden.disabled = !isShort;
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

  const AUTO_ADVANCE_DELAY_MS = 1500;
  const audio = new QuizAudioEngine();
  let currentStep = 0;
  let activeSurge = false;
  let autoAdvanceTimer = null;
  let isAdvancing = false;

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

      if (isAdvancing) {
        lockPowerupButtonsForTransition();
        return;
      }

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

  function lockPowerupButtonsForTransition() {
    [btnFiftyFifty, btnDoubleSurge, btnSecondChance].forEach((btn) => {
      if (btn) btn.disabled = true;
    });
  }

  function renderFeedbackBanner(feedbackBox, isCorrect, ptsText, isFinalQuestion) {
    if (!feedbackBox) return;
    feedbackBox.className = isCorrect
      ? 'feedback-box feedback-correct'
      : 'feedback-box feedback-incorrect';

    const statusSpan = document.createElement('span');
    statusSpan.textContent = isCorrect
      ? `✓ Correct! Well done.${ptsText}`
      : '✕ Incorrect';

    const advanceHint = document.createElement('span');
    advanceHint.className = 'feedback-advance-note';
    advanceHint.textContent = isFinalQuestion ? 'Completing assessment...' : 'Next question...';

    feedbackBox.textContent = '';
    feedbackBox.appendChild(statusSpan);
    feedbackBox.appendChild(advanceHint);
    feedbackBox.style.display = 'flex';
  }

  /**
   * Handle Single Question Submission
   */
  async function submitStepAnswer(stepIndex) {
    if (isAdvancing || stepIndex !== currentStep) return;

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

      isAdvancing = true;
      lockPowerupButtonsForTransition();

      // Disable inputs on this card to prevent edits during feedback flash
      card.querySelectorAll('input').forEach((input) => {
        input.disabled = true;
      });

      if (submitBtn) submitBtn.style.display = 'none';

      const isFinalQuestion = stepIndex + 1 >= totalQuestions;

      // Render Feedback & Audio
      if (data.is_correct) {
        audio.playSuccess();
        triggerStreakAnimation();

        const ptsText = data.points_awarded > 0 ? ` (+${data.points_awarded} pts)` : '';
        renderFeedbackBanner(feedbackBox, true, ptsText, isFinalQuestion);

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
        renderFeedbackBanner(feedbackBox, false, '', isFinalQuestion);
      }

      // Reset local surge state
      activeSurge = false;
      const surgeBadge = document.getElementById(`surgeBadge_${stepIndex}`);
      if (surgeBadge) surgeBadge.style.display = 'none';

      if (autoAdvanceTimer !== null) {
        clearTimeout(autoAdvanceTimer);
      }
      autoAdvanceTimer = setTimeout(() => {
        advanceStep(stepIndex);
      }, AUTO_ADVANCE_DELAY_MS);

      // Update streak/inventory counters immediately while transition lock stays active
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
    if (stepIndex !== currentStep) return;

    if (autoAdvanceTimer !== null) {
      clearTimeout(autoAdvanceTimer);
      autoAdvanceTimer = null;
    }
    isAdvancing = false;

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

  // --------------------------------------------------------------------------
  // Powerup 1: 50:50 Distractor Elimination
  // --------------------------------------------------------------------------
  if (btnFiftyFifty) {
    btnFiftyFifty.addEventListener('click', async () => {
      if (isAdvancing) return;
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
      if (isAdvancing) return;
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
    if (isAdvancing && !isFinal) return;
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

      if (document.getElementById('diagnosticSummaryCard')) {
        const diagRes = await fetch(`/api/sessions/${sessionId}/diagnostics`, {
          headers: { 'Accept': 'application/json' },
        });
        if (diagRes.ok) {
          const diagData = await diagRes.json();
          updateDiagnosticSummaryCard(diagData);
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
 * Shared helpers for Institution Admin live pending notifications.
 */
function updateAdminPendingChrome(pendingCount) {
  const badge = document.getElementById('navPendingMembersBadge');
  const navLink = document.getElementById('navMembersLink');
  const dashBanner = document.getElementById('dashboardPendingBanner');
  const dashText = document.getElementById('dashboardPendingText');

  const safeCount = Math.max(0, Number(pendingCount) || 0);
  if (navLink) navLink.dataset.pendingCount = String(safeCount);
  if (badge) {
    badge.textContent = String(safeCount);
    badge.style.display = safeCount > 0 ? 'inline-flex' : 'none';
  }
  if (dashBanner && dashText) {
    dashText.textContent = `${safeCount} staff or candidate request${safeCount === 1 ? '' : 's'} awaiting your approval.`;
    dashBanner.style.display = safeCount > 0 ? 'flex' : 'none';
  }
}

function showLiveAlertBanner(message, options = {}) {
  const container = document.getElementById('adminLiveAlertContainer');
  if (!container) return;

  const opts = typeof options === 'boolean'
    ? { variant: 'warning', actionHref: options ? '/institution/members' : '', actionLabel: options ? 'Review Requests →' : '' }
    : options;
  const allowedAlerts = new Set(['warning', 'danger', 'success', 'info']);
  const variant = allowedAlerts.has(opts.variant) ? opts.variant : 'warning';

  container.textContent = '';
  const alertEl = document.createElement('div');
  alertEl.className = `alert alert-${variant}`;
  alertEl.setAttribute('role', 'alert');

  const msgSpan = document.createElement('span');
  msgSpan.textContent = message;
  alertEl.appendChild(msgSpan);

  const actionsWrap = document.createElement('div');
  actionsWrap.className = 'admin-alert-actions';

  if (opts.actionHref && opts.actionLabel) {
    const link = document.createElement('a');
    link.href = opts.actionHref;
    link.className = 'btn btn-primary btn-sm';
    link.textContent = opts.actionLabel;
    actionsWrap.appendChild(link);
  }

  if (typeof opts.onAction === 'function' && opts.buttonLabel) {
    const actionBtn = document.createElement('button');
    actionBtn.type = 'button';
    actionBtn.className = 'btn btn-primary btn-sm';
    actionBtn.textContent = opts.buttonLabel;
    actionBtn.addEventListener('click', opts.onAction);
    actionsWrap.appendChild(actionBtn);
  }

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'alert-close';
  closeBtn.setAttribute('aria-label', 'Close');
  closeBtn.textContent = '×';
  closeBtn.addEventListener('click', () => {
    container.style.display = 'none';
    container.textContent = '';
  });
  actionsWrap.appendChild(closeBtn);

  alertEl.appendChild(actionsWrap);
  container.appendChild(alertEl);
  container.style.display = 'block';
}

function showAdminJoinAlert(message, showReviewLink) {
  showLiveAlertBanner(message, showReviewLink);
}

function initWorkspaceNotificationBanner() {
  try {
    const raw = window.sessionStorage.getItem('quizzup_ws_notice');
    if (!raw) return;
    window.sessionStorage.removeItem('quizzup_ws_notice');
    const notice = JSON.parse(raw);
    if (notice && notice.message) {
      showLiveAlertBanner(notice.message, { variant: notice.variant || 'info' });
    }
  } catch (err) {
    // Ignore storage parse/access errors
  }
}

function setLiveBadgeStatus(badgeEl, label, isWarning = false) {
  if (!badgeEl) return;
  badgeEl.className = `badge ${isWarning ? 'badge-warning' : 'badge-active'}`;
  badgeEl.textContent = '';
  const dot = document.createElement('span');
  dot.className = 'pulse-dot';
  dot.setAttribute('aria-hidden', 'true');
  badgeEl.appendChild(dot);
  badgeEl.appendChild(document.createTextNode(` ${label}`));
}

/**
 * Institution Members Live Sync (~4s differential, focus-safe polling on /institution/members).
 */
function initInstitutionMembersMonitor() {
  const monitor = document.getElementById('institutionMembersMonitor');
  if (!monitor) return;

  const membersBody = document.getElementById('institutionMembersBody');
  const totalCountSpan = document.getElementById('membersTotalCount');
  const pendingPill = document.getElementById('membersPendingPill');
  const liveStatusBadge = document.getElementById('membersLiveStatus');
  const invitesContainer = document.getElementById('institutionInvitesContainer');
  const invitesCountSpan = document.getElementById('invitesTotalCount');

  const ROLE_OPTIONS = [
    { value: 'instructor', label: 'Instructor' },
    { value: 'exam_controller', label: 'Exam Controller' },
    { value: 'proctor', label: 'Proctor' },
    { value: 'cbt_candidate', label: 'CBT Candidate' },
    { value: 'institution_admin', label: 'Institution Admin' },
  ];

  function getInitialSignature() {
    const mParts = [];
    if (membersBody) {
      membersBody.querySelectorAll('tr[data-member-id]').forEach((row) => {
        mParts.push(`${row.dataset.memberId}:${row.dataset.memberRole}:${row.dataset.memberStatus}`);
      });
    }
    const iParts = [];
    if (invitesContainer) {
      invitesContainer.querySelectorAll('tr[data-invite-id]').forEach((row) => {
        iParts.push(`${row.dataset.inviteId}:${row.dataset.inviteAccepted}`);
      });
    }
    return `${mParts.join('|')}::${iParts.join('|')}`;
  }

  function getPayloadSignature(data) {
    const mParts = (data.members || []).map((m) => `${m.id}:${m.role}:${m.status}`);
    const iParts = (data.invites || []).map((inv) => `${inv.id}:${inv.accepted_at ? '1' : '0'}`);
    return `${mParts.join('|')}::${iParts.join('|')}`;
  }

  function buildMemberRow(m, institutionName) {
    const tr = document.createElement('tr');
    if (m.status === 'pending') tr.className = 'row-pending';
    tr.dataset.memberId = String(m.id);
    tr.dataset.memberRole = m.role || '';
    tr.dataset.memberStatus = m.status || '';

    const nameTd = document.createElement('td');
    const nameStrong = document.createElement('strong');
    nameStrong.textContent = m.name || `User #${m.user_id}`;
    nameTd.appendChild(nameStrong);
    tr.appendChild(nameTd);

    const emailTd = document.createElement('td');
    const emailCode = document.createElement('code');
    emailCode.textContent = m.email || '';
    emailTd.appendChild(emailCode);
    tr.appendChild(emailTd);

    const roleTd = document.createElement('td');
    const roleBadge = document.createElement('span');
    roleBadge.className = 'badge badge-secondary';
    roleBadge.style.textTransform = 'capitalize';
    roleBadge.textContent = (m.role || '').replace(/_/g, ' ');
    roleTd.appendChild(roleBadge);
    tr.appendChild(roleTd);

    const statusTd = document.createElement('td');
    const statusBadge = document.createElement('span');
    if (m.status === 'active') {
      statusBadge.className = 'badge badge-active';
      statusBadge.textContent = 'Active';
    } else if (m.status === 'pending') {
      statusBadge.className = 'badge badge-warning';
      statusBadge.textContent = 'Pending Approval';
    } else {
      statusBadge.className = 'badge badge-ended';
      statusBadge.textContent = m.status || '';
    }
    statusTd.appendChild(statusBadge);
    tr.appendChild(statusTd);

    const actionTd = document.createElement('td');
    actionTd.style.textAlign = 'right';
    const actionsWrap = document.createElement('div');
    actionsWrap.className = 'member-actions-wrap';

    const form = document.createElement('form');
    form.action = `/institution/members/${m.id}/review`;
    form.method = 'post';

    const select = document.createElement('select');
    select.name = 'role';
    select.className = 'form-control member-role-select';
    ROLE_OPTIONS.forEach((opt) => {
      const optionEl = document.createElement('option');
      optionEl.value = opt.value;
      optionEl.textContent = opt.label;
      if (m.role === opt.value) optionEl.selected = true;
      select.appendChild(optionEl);
    });
    form.appendChild(select);

    function addSubmitBtn(label, statusVal, btnClass) {
      const btn = document.createElement('button');
      btn.type = 'submit';
      btn.name = 'member_status';
      btn.value = statusVal;
      btn.className = `btn ${btnClass} btn-sm`;
      btn.textContent = label;
      form.appendChild(btn);
    }

    if (m.status === 'pending') {
      addSubmitBtn('Approve', 'active', 'btn-success');
      addSubmitBtn('Reject', 'rejected', 'btn-danger');
    } else if (m.status === 'active') {
      addSubmitBtn('Update Role', 'active', 'btn-secondary');
      addSubmitBtn('Suspend', 'suspended', 'btn-danger');
    } else {
      addSubmitBtn('Reactivate', 'active', 'btn-success');
    }

    actionsWrap.appendChild(form);

    if (m.status !== 'active' && m.status !== 'pending') {
      const removeForm = document.createElement('form');
      removeForm.action = `/institution/members/${m.id}/remove`;
      removeForm.method = 'post';
      removeForm.setAttribute(
        'data-confirm',
        `Remove ${m.name || 'this member'} from ${institutionName}? This clears their membership record and frees any workspace seat.`
      );
      removeForm.setAttribute('data-confirm-title', 'Remove Member');
      removeForm.setAttribute('data-confirm-submit-label', 'Remove Member');
      removeForm.setAttribute('data-confirm-variant', 'btn-danger');

      const removeBtn = document.createElement('button');
      removeBtn.type = 'submit';
      removeBtn.className = 'btn btn-danger btn-sm';
      removeBtn.title = 'Remove inactive member from directory';
      removeBtn.textContent = 'Remove';
      removeForm.appendChild(removeBtn);
      actionsWrap.appendChild(removeForm);
    }

    actionTd.appendChild(actionsWrap);
    tr.appendChild(actionTd);
    return tr;
  }

  function renderInvites(invites) {
    if (!invitesContainer) return;
    if (invitesCountSpan) invitesCountSpan.textContent = String(invites.length);
    invitesContainer.textContent = '';

    if (invites.length === 0) {
      const empty = document.createElement('p');
      empty.style.color = 'var(--text-muted)';
      empty.style.textAlign = 'center';
      empty.style.padding = '1.5rem';
      empty.textContent = 'No invitations sent yet.';
      invitesContainer.appendChild(empty);
      return;
    }

    const wrap = document.createElement('div');
    wrap.className = 'table-responsive';
    const table = document.createElement('table');
    table.className = 'table';

    const thead = document.createElement('thead');
    const headTr = document.createElement('tr');
    ['Email', 'Intended Role', 'Status', 'Expires At'].forEach((hdr) => {
      const th = document.createElement('th');
      th.textContent = hdr;
      headTr.appendChild(th);
    });
    thead.appendChild(headTr);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    invites.forEach((inv) => {
      const tr = document.createElement('tr');
      tr.dataset.inviteId = String(inv.id);
      tr.dataset.inviteAccepted = inv.accepted_at ? '1' : '0';

      const emailTd = document.createElement('td');
      const code = document.createElement('code');
      code.textContent = inv.email || '';
      emailTd.appendChild(code);
      tr.appendChild(emailTd);

      const roleTd = document.createElement('td');
      roleTd.textContent = inv.intended_role || '';
      tr.appendChild(roleTd);

      const statusTd = document.createElement('td');
      const badge = document.createElement('span');
      badge.className = `badge ${inv.accepted_at ? 'badge-active' : 'badge-warning'}`;
      badge.textContent = inv.accepted_at ? 'Accepted' : 'Pending';
      statusTd.appendChild(badge);
      tr.appendChild(statusTd);

      const expTd = document.createElement('td');
      expTd.style.fontSize = '0.85rem';
      expTd.style.color = 'var(--text-muted)';
      expTd.textContent = (inv.expires_at || '').slice(0, 19).replace('T', ' ');
      tr.appendChild(expTd);

      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    wrap.appendChild(table);
    invitesContainer.appendChild(wrap);
  }

  function setLiveStatusLabel(label, isWarning = false) {
    setLiveBadgeStatus(liveStatusBadge, label, isWarning);
  }

  let lastSignature = getInitialSignature();
  const navLink = document.getElementById('navMembersLink');
  let lastPendingCount = navLink ? (parseInt(navLink.dataset.pendingCount || '0', 10) || 0) : 0;
  let deferredPayload = null;

  function applyMembersPayload(data) {
    const members = data.members || [];
    const invites = data.invites || [];
    const pendingCount = Number(data.pending_count || 0);
    const institutionName = (data.institution && data.institution.name) || 'this institution';

    if (membersBody) {
      membersBody.textContent = '';
      members.forEach((m) => membersBody.appendChild(buildMemberRow(m, institutionName)));
    }
    if (totalCountSpan) totalCountSpan.textContent = String(members.length);
    if (pendingPill) {
      pendingPill.textContent = `${pendingCount} Pending`;
      pendingPill.style.display = pendingCount > 0 ? 'inline-block' : 'none';
    }
    updateAdminPendingChrome(pendingCount);
    renderInvites(invites);

    if (pendingCount > lastPendingCount) {
      showAdminJoinAlert(
        `New membership request received (${pendingCount} awaiting approval below).`,
        false
      );
    }

    lastPendingCount = pendingCount;
    lastSignature = getPayloadSignature(data);
    deferredPayload = null;
    setLiveStatusLabel('Live Sync', false);
  }

  if (membersBody) {
    membersBody.addEventListener('focusout', () => {
      setTimeout(() => {
        if (deferredPayload && !membersBody.contains(document.activeElement)) {
          applyMembersPayload(deferredPayload);
        }
      }, 0);
    });
  }

  async function pollMembers() {
    if (document.visibilityState === 'hidden') return;
    try {
      const res = await fetch('/api/institutions/current/members', {
        headers: { 'Accept': 'application/json' },
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 403) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      const nextSignature = getPayloadSignature(data);
      if (nextSignature === lastSignature) return;

      // Avoid interrupting an admin mid-interaction with role dropdowns/action buttons
      if (membersBody && membersBody.contains(document.activeElement)) {
        deferredPayload = data;
        setLiveStatusLabel('Updates Waiting', true);
        return;
      }

      applyMembersPayload(data);
    } catch (err) {
      // Ignore transient polling failures
    }
  }

  const pollTimer = setInterval(pollMembers, 4000);
}

/**
 * Global Institution Admin Notification Monitor (~10s polling on non-Members admin pages).
 */
function initAdminPendingMonitor() {
  const navLink = document.getElementById('navMembersLink');
  if (!navLink || document.getElementById('institutionMembersMonitor')) return;

  let lastKnownCount = parseInt(navLink.dataset.pendingCount || '0', 10) || 0;

  async function pollPendingCount() {
    if (document.visibilityState === 'hidden') return;
    try {
      const res = await fetch('/api/institutions/current/pending-count', {
        headers: { 'Accept': 'application/json' },
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 403) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      const count = Math.max(0, Number(data.pending_count || 0));
      updateAdminPendingChrome(count);

      if (count > lastKnownCount) {
        const latest = data.latest_pending;
        const applicant = latest && latest.name
          ? `${latest.name}${latest.email ? ` (${latest.email})` : ''}`
          : 'a new user';
        showAdminJoinAlert(
          `New membership request from ${applicant} — ${count} pending approval.`,
          true
        );
      }
      lastKnownCount = count;
    } catch (err) {
      // Ignore transient polling failures
    }
  }

  const pollTimer = setInterval(pollPendingCount, 10000);
}

/**
 * Two-Way Member Workspace Monitor (~4s visibility-aware polling on GET /api/auth/me).
 * Detects approval/reactivation, suspension/rejection/removal, and role changes in real time.
 */
function initMemberWorkspaceSync() {
  const wsContainer = document.getElementById('mainWorkspaceContainer');
  if (!wsContainer || wsContainer.dataset.wsWatch !== '1') return;
  if (document.getElementById('learningRunnerApp') || document.getElementById('cbtRunnerApp')) return;

  const initInstId = wsContainer.dataset.wsInstId || '';
  const initRole = wsContainer.dataset.wsRole || '';
  const initStatus = wsContainer.dataset.wsStatus || 'none';
  let lastNoticeSignature = `${initInstId}:${initRole}:${initStatus}`;

  function formatRoleLabel(role) {
    return (role || '').replace(/_/g, ' ').replace(/\b\w/g, (ch) => ch.toUpperCase());
  }

  function isUserEditingNonNavForm() {
    const activeEl = document.activeElement;
    if (!activeEl) return false;
    const tag = activeEl.tagName;
    if (tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT') return false;
    return !activeEl.closest('#workspaceSwitchForm');
  }

  function saveNoticeAndSync(message, variant, redirectPath = null) {
    try {
      window.sessionStorage.setItem('quizzup_ws_notice', JSON.stringify({ message, variant }));
    } catch (err) {
      // Ignore storage failures
    }
    clearInterval(pollTimer);
    if (redirectPath && window.location.pathname !== redirectPath) {
      window.location.assign(redirectPath);
    } else {
      window.location.reload();
    }
  }

  async function pollWorkspaceStatus() {
    if (document.visibilityState === 'hidden') return;
    try {
      const res = await fetch('/api/auth/me', { headers: { 'Accept': 'application/json' } });
      if (!res.ok) {
        if (res.status === 401) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      const nextInstId = data.active_institution_id != null ? String(data.active_institution_id) : '';
      const nextRole = data.active_role || '';
      let nextStatus = null;
      if (Object.prototype.hasOwnProperty.call(data, 'active_membership_status')) {
        nextStatus = data.active_membership_status || 'none';
      } else if (Array.isArray(data.memberships)) {
        const matched = nextInstId
          ? data.memberships.find((m) => String(m.institution_id) === nextInstId)
          : null;
        nextStatus = matched ? (matched.status || 'active') : 'none';
      } else {
        return;
      }
      const nextSig = `${nextInstId}:${nextRole}:${nextStatus}`;

      if (nextSig === lastNoticeSignature) return;

      const isRevoked = (
        nextStatus === 'suspended'
        || nextStatus === 'rejected'
        || nextStatus === 'none'
        || (initInstId && nextInstId !== initInstId)
      );

      if (isRevoked && initStatus !== 'none') {
        let msg = 'Your workspace membership status changed.';
        let variant = 'warning';
        if (nextStatus === 'suspended') {
          msg = 'Your institution membership was suspended by an administrator. Workspace tools have been locked.';
          variant = 'danger';
        } else if (nextStatus === 'rejected') {
          msg = 'Your institution membership request was declined by an administrator.';
          variant = 'danger';
        } else if (nextStatus === 'none' || (initInstId && nextInstId !== initInstId)) {
          msg = 'Your institution membership was removed by an administrator.';
          variant = 'warning';
        }
        const safePath = (window.location.pathname === '/dashboard' || window.location.pathname === '/profile')
          ? null
          : '/dashboard';
        saveNoticeAndSync(msg, variant, safePath);
        return;
      }

      if (initStatus !== 'active' && nextStatus === 'active') {
        const orgName = data.active_institution_name || 'your institution';
        saveNoticeAndSync(
          `Your membership in ${orgName} is now active (${formatRoleLabel(nextRole)}).`,
          'success'
        );
        return;
      }

      if (initStatus === 'active' && nextStatus === 'active' && nextRole !== initRole) {
        const msg = `Your workspace role was updated to ${formatRoleLabel(nextRole)}.`;
        if (isUserEditingNonNavForm()) {
          lastNoticeSignature = nextSig;
          showLiveAlertBanner(msg, {
            variant: 'info',
            buttonLabel: 'Reload Workspace',
            onAction: () => window.location.reload(),
          });
          return;
        }
        saveNoticeAndSync(msg, 'info');
      }
    } catch (err) {
      // Ignore transient network errors
    }
  }

  const pollTimer = setInterval(pollWorkspaceStatus, 4000);
}

/**
 * Click-to-Copy interaction for Session Code Hero Badge
 */
function initSessionCodeCopy() {
  const badge = document.getElementById('sessionCodeBadge');
  if (!badge) return;

  // Capture canonical code once at init so repeat clicks never overwrite it with feedback text.
  const canonicalCode = (badge.dataset.code || badge.textContent || '').trim();
  if (!canonicalCode) return;
  badge.dataset.code = canonicalCode;

  let copyResetTimer = null;

  badge.addEventListener('click', async () => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(canonicalCode);
      } else {
        const temp = document.createElement('textarea');
        temp.value = canonicalCode;
        temp.setAttribute('readonly', '');
        temp.style.position = 'fixed';
        temp.style.opacity = '0';
        document.body.appendChild(temp);
        temp.select();
        document.execCommand('copy');
        document.body.removeChild(temp);
      }

      if (copyResetTimer !== null) {
        clearTimeout(copyResetTimer);
      }

      badge.textContent = '✓ COPIED!';
      badge.classList.add('is-copied');

      copyResetTimer = setTimeout(() => {
        badge.textContent = canonicalCode;
        badge.classList.remove('is-copied');
        copyResetTimer = null;
      }, 1000);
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
    if (cards.length === 0) return;
    showQuestion((currentIdx + 1) % cards.length);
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

/**
 * Exam Controller CBT Analytics & Publishing Live Monitor (~4s scoped differential polling).
 */
function initControllerCbtMonitor() {
  const monitor = document.getElementById('controllerCbtMonitor');
  if (!monitor) return;

  const sessionId = monitor.dataset.sessionId;
  if (!sessionId || monitor.dataset.resultsPublished === '1') return;

  const completedEl = document.getElementById('ctrlCompletedCount');
  const averageEl = document.getElementById('ctrlAverageScore');
  const highestEl = document.getElementById('ctrlHighestScore');
  const anomaliesEl = document.getElementById('ctrlTotalAnomalies');
  const liveBadge = document.getElementById('controllerLiveStatus');
  const publishArea = document.getElementById('controllerPublishArea');
  const gradebookBody = document.getElementById('controllerGradebookBody');

  function getInitialSig() {
    const rows = [];
    if (gradebookBody) {
      gradebookBody.querySelectorAll('tr[data-gradebook-sig]').forEach((tr) => {
        rows.push(tr.dataset.gradebookSig);
      });
    }
    return `${monitor.dataset.resultsPublished}::${rows.join('|')}`;
  }

  function buildGradebookSig(data) {
    const rows = (data.gradebook || []).map(
      (r) => `${r.registration_id}:${r.attempt_status}:${r.correct_count}:${r.wrong_count}:${r.score}:${r.anomaly_count}`
    );
    return `${data.results_published ? '1' : '0'}::${rows.join('|')}`;
  }

  function buildGradebookRow(r) {
    const tr = document.createElement('tr');
    tr.dataset.gradebookSig = `${r.registration_id}:${r.attempt_status}:${r.correct_count}:${r.wrong_count}:${r.score}:${r.anomaly_count}`;

    const rollTd = document.createElement('td');
    const rollCode = document.createElement('code');
    rollCode.textContent = r.roll_number || '';
    rollTd.appendChild(rollCode);
    tr.appendChild(rollTd);

    const nameTd = document.createElement('td');
    nameTd.textContent = r.candidate_name || '';
    tr.appendChild(nameTd);

    const statusTd = document.createElement('td');
    const badge = document.createElement('span');
    badge.className = 'badge badge-secondary';
    badge.textContent = r.attempt_status || '';
    statusTd.appendChild(badge);
    tr.appendChild(statusTd);

    const cwTd = document.createElement('td');
    cwTd.textContent = `${r.correct_count} / ${r.wrong_count}`;
    tr.appendChild(cwTd);

    const scoreTd = document.createElement('td');
    const scoreStrong = document.createElement('strong');
    scoreStrong.textContent = `${r.score} / ${r.max_score}`;
    scoreTd.appendChild(scoreStrong);
    scoreTd.appendChild(document.createTextNode(` (${r.percentage}%)`));
    tr.appendChild(scoreTd);

    const anomTd = document.createElement('td');
    anomTd.textContent = String(r.anomaly_count ?? 0);
    tr.appendChild(anomTd);
    return tr;
  }

  let lastSig = getInitialSig();

  async function pollAnalytics() {
    if (document.visibilityState === 'hidden') return;
    try {
      const res = await fetch(`/api/controller/cbt/sessions/${sessionId}/analytics`, {
        headers: { 'Accept': 'application/json' },
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 403 || res.status === 404) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      const nextSig = buildGradebookSig(data);
      if (nextSig === lastSig) return;
      lastSig = nextSig;

      if (completedEl) completedEl.textContent = `${data.completed_count} / ${data.total_registered}`;
      if (averageEl) averageEl.textContent = `${data.average_score} / ${data.max_score}`;
      if (highestEl) highestEl.textContent = String(data.highest_score ?? 0);
      if (anomaliesEl) anomaliesEl.textContent = String(data.total_anomalies ?? 0);

      if (gradebookBody) {
        gradebookBody.textContent = '';
        (data.gradebook || []).forEach((row) => gradebookBody.appendChild(buildGradebookRow(row)));
      }

      if (document.getElementById('diagnosticSummaryCard')) {
        const diagRes = await fetch(`/api/controller/cbt/sessions/${sessionId}/diagnostics`, {
          headers: { 'Accept': 'application/json' },
        });
        if (diagRes.ok) {
          const diagData = await diagRes.json();
          updateDiagnosticSummaryCard(diagData);
        }
      }

      if (data.results_published) {
        monitor.dataset.resultsPublished = '1';
        if (liveBadge) liveBadge.style.display = 'none';
        if (publishArea) {
          publishArea.textContent = '';
          const pubSpan = document.createElement('span');
          pubSpan.className = 'badge badge-active';
          pubSpan.textContent = `Official Results Published (${data.published_at || ''})`;
          publishArea.appendChild(pubSpan);
        }
        clearInterval(pollTimer);
      }
    } catch (err) {
      // Ignore transient network errors
    }
  }

  const pollTimer = setInterval(pollAnalytics, 4000);
}

/**
 * Live Proctoring Console Monitor (~4s visibility-aware, input/focus-safe polling).
 */
function initProctorConsoleMonitor() {
  const monitor = document.getElementById('proctorConsoleMonitor');
  if (!monitor) return;

  const sessionId = monitor.dataset.sessionId;
  if (!sessionId) return;

  const onlineEl = document.getElementById('proctorOnlineCount');
  const staleEl = document.getElementById('proctorStaleCount');
  const offlineEl = document.getElementById('proctorOfflineCount');
  const submittedEl = document.getElementById('proctorSubmittedCount');
  const anomaliesEl = document.getElementById('proctorTotalAnomalies');
  const rosterEl = document.getElementById('proctorRosterCount');
  const liveBadge = document.getElementById('proctorLiveStatus');
  const candidatesBody = document.getElementById('proctorCandidatesBody');
  const eventsCountEl = document.getElementById('proctorEventsCount');
  const eventsContainer = document.getElementById('proctorEventsContainer');

  let lastCandidatesSig = '';
  let lastEventsSig = '';
  let deferredCandidates = null;

  function buildCandidatesSig(candidates) {
    return (candidates || [])
      .map(
        (c) =>
          `${c.registration_id}:${c.participant_id || ''}:${c.attempt_status}:${c.connection_state}:${c.heartbeat_age_seconds ?? ''}:${c.remaining_seconds}:${c.time_extension_minutes}:${c.anomaly_count}:${c.warning_count}`
      )
      .join('|');
  }

  function buildEventsSig(events) {
    return (events || []).map((ev) => `${ev.id}:${ev.event_type}`).join('|');
  }

  function isProctorInteracting() {
    if (!candidatesBody) return false;
    if (candidatesBody.contains(document.activeElement)) return true;
    const inputs = candidatesBody.querySelectorAll('input[type="text"], input[type="checkbox"]');
    for (const inp of inputs) {
      if (inp.type === 'checkbox' && inp.checked) return true;
      if (inp.type === 'text' && inp.value.trim().length > 0) return true;
    }
    return false;
  }

  function buildConnectionBadge(state) {
    const span = document.createElement('span');
    if (state === 'online') span.className = 'badge badge-active';
    else if (state === 'stale') span.className = 'badge badge-warning';
    else if (state === 'offline') span.className = 'badge badge-danger';
    else span.className = 'badge badge-secondary';
    span.textContent = state || '';
    return span;
  }

  function buildProctorCandidateRow(c) {
    const tr = document.createElement('tr');

    const rollTd = document.createElement('td');
    const rollCode = document.createElement('code');
    rollCode.textContent = c.roll_number || '';
    rollTd.appendChild(rollCode);
    tr.appendChild(rollTd);

    const nameTd = document.createElement('td');
    const nameStrong = document.createElement('strong');
    nameStrong.textContent = c.candidate_name || '';
    nameTd.appendChild(nameStrong);
    const attDiv = document.createElement('div');
    attDiv.style.fontSize = '0.78rem';
    attDiv.style.color = 'var(--text-muted)';
    attDiv.textContent = c.attempt_status || '';
    nameTd.appendChild(attDiv);
    tr.appendChild(nameTd);

    const connTd = document.createElement('td');
    connTd.appendChild(buildConnectionBadge(c.connection_state));
    tr.appendChild(connTd);

    const hbTd = document.createElement('td');
    hbTd.textContent = c.heartbeat_age_seconds != null ? `${c.heartbeat_age_seconds}s ago` : '—';
    tr.appendChild(hbTd);

    const remTd = document.createElement('td');
    const mins = Math.floor((Number(c.remaining_seconds) || 0) / 60);
    const secs = (Number(c.remaining_seconds) || 0) % 60;
    remTd.appendChild(document.createTextNode(`${mins}m ${secs}s`));
    if ((Number(c.time_extension_minutes) || 0) > 0) {
      remTd.appendChild(document.createTextNode(' '));
      const extSpan = document.createElement('span');
      extSpan.className = 'badge badge-warning';
      extSpan.textContent = `+${c.time_extension_minutes}m`;
      remTd.appendChild(extSpan);
    }
    tr.appendChild(remTd);

    const flagsTd = document.createElement('td');
    const anomBadge = document.createElement('span');
    anomBadge.className = `badge ${(Number(c.anomaly_count) || 0) > 0 ? 'badge-danger' : 'badge-secondary'}`;
    anomBadge.textContent = `${c.anomaly_count || 0} flags`;
    flagsTd.appendChild(anomBadge);
    flagsTd.appendChild(document.createTextNode(' '));
    const warnBadge = document.createElement('span');
    warnBadge.className = 'badge badge-secondary';
    warnBadge.textContent = `${c.warning_count || 0} warns`;
    flagsTd.appendChild(warnBadge);
    tr.appendChild(flagsTd);

    const actionTd = document.createElement('td');
    if (c.participant_id) {
      const wrap = document.createElement('div');
      wrap.style.display = 'flex';
      wrap.style.flexDirection = 'column';
      wrap.style.gap = '0.35rem';
      wrap.style.minWidth = '240px';

      const warnForm = document.createElement('form');
      warnForm.action = `/proctor/sessions/${sessionId}/participants/${c.participant_id}/warn`;
      warnForm.method = 'post';
      warnForm.style.display = 'flex';
      warnForm.style.gap = '0.25rem';
      const warnIn = document.createElement('input');
      warnIn.type = 'text';
      warnIn.name = 'message';
      warnIn.className = 'form-control';
      warnIn.placeholder = 'Warning message...';
      warnIn.required = true;
      warnIn.minLength = 2;
      warnIn.style.padding = '0.25rem 0.45rem';
      warnIn.style.fontSize = '0.8rem';
      const warnBtn = document.createElement('button');
      warnBtn.type = 'submit';
      warnBtn.className = 'btn btn-secondary btn-sm';
      warnBtn.textContent = 'Warn';
      warnForm.appendChild(warnIn);
      warnForm.appendChild(warnBtn);
      wrap.appendChild(warnForm);

      if (c.attempt_status === 'active') {
        const extForm = document.createElement('form');
        extForm.action = `/proctor/sessions/${sessionId}/participants/${c.participant_id}/extend-time`;
        extForm.method = 'post';
        extForm.style.display = 'flex';
        extForm.style.gap = '0.25rem';
        extForm.setAttribute(
          'data-confirm',
          `Grant extra CBT timer minutes to ${c.roll_number}? This extension is recorded in audit logs.`
        );
        const minIn = document.createElement('input');
        minIn.type = 'number';
        minIn.name = 'extra_minutes';
        minIn.className = 'form-control';
        minIn.min = '1';
        minIn.max = '120';
        minIn.value = '5';
        minIn.style.width = '62px';
        minIn.style.padding = '0.25rem 0.35rem';
        minIn.style.fontSize = '0.8rem';
        minIn.required = true;
        const extReason = document.createElement('input');
        extReason.type = 'text';
        extReason.name = 'reason';
        extReason.className = 'form-control';
        extReason.placeholder = 'Extension reason...';
        extReason.required = true;
        extReason.minLength = 4;
        extReason.style.padding = '0.25rem 0.45rem';
        extReason.style.fontSize = '0.8rem';
        const extBtn = document.createElement('button');
        extBtn.type = 'submit';
        extBtn.className = 'btn btn-primary btn-sm';
        extBtn.textContent = '+Min';
        extForm.appendChild(minIn);
        extForm.appendChild(extReason);
        extForm.appendChild(extBtn);
        wrap.appendChild(extForm);

        const fsForm = document.createElement('form');
        fsForm.action = `/proctor/sessions/${sessionId}/participants/${c.participant_id}/force-submit`;
        fsForm.method = 'post';
        fsForm.style.display = 'flex';
        fsForm.style.gap = '0.25rem';
        fsForm.style.alignItems = 'center';
        fsForm.setAttribute(
          'data-confirm',
          `Force-submit candidate ${c.roll_number} immediately? Answers cannot be resumed afterward.`
        );
        const fsReason = document.createElement('input');
        fsReason.type = 'text';
        fsReason.name = 'reason';
        fsReason.className = 'form-control';
        fsReason.placeholder = 'Force-submit reason...';
        fsReason.required = true;
        fsReason.minLength = 4;
        fsReason.style.padding = '0.25rem 0.45rem';
        fsReason.style.fontSize = '0.8rem';
        const dqLabel = document.createElement('label');
        dqLabel.style.fontSize = '0.75rem';
        dqLabel.style.display = 'inline-flex';
        dqLabel.style.alignItems = 'center';
        dqLabel.style.gap = '0.2rem';
        dqLabel.style.whiteSpace = 'nowrap';
        const dqBox = document.createElement('input');
        dqBox.type = 'checkbox';
        dqBox.name = 'disqualify';
        dqBox.value = '1';
        dqLabel.appendChild(dqBox);
        dqLabel.appendChild(document.createTextNode(' DQ'));
        const fsBtn = document.createElement('button');
        fsBtn.type = 'submit';
        fsBtn.className = 'btn btn-danger btn-sm';
        fsBtn.textContent = 'Force End';
        fsForm.appendChild(fsReason);
        fsForm.appendChild(dqLabel);
        fsForm.appendChild(fsBtn);
        wrap.appendChild(fsForm);
      }
      actionTd.appendChild(wrap);
    } else {
      const waitSpan = document.createElement('span');
      waitSpan.style.color = 'var(--text-muted)';
      waitSpan.style.fontSize = '0.82rem';
      waitSpan.textContent = 'Not entered exam room';
      actionTd.appendChild(waitSpan);
    }
    tr.appendChild(actionTd);
    return tr;
  }

  function renderProctorEvents(events) {
    if (!eventsContainer) return;
    if (eventsCountEl) eventsCountEl.textContent = String(events.length);
    eventsContainer.textContent = '';

    if (events.length === 0) {
      const p = document.createElement('p');
      p.style.color = 'var(--text-muted)';
      p.style.margin = '0';
      p.textContent = 'No browser anomalies or proctor interventions recorded.';
      eventsContainer.appendChild(p);
      return;
    }

    const wrap = document.createElement('div');
    wrap.className = 'table-responsive';
    const table = document.createElement('table');
    table.className = 'table';

    const thead = document.createElement('thead');
    const headTr = document.createElement('tr');
    ['Timestamp (UTC)', 'Roll No', 'Event Type', 'Details'].forEach((hdr) => {
      const th = document.createElement('th');
      th.textContent = hdr;
      headTr.appendChild(th);
    });
    thead.appendChild(headTr);
    table.appendChild(thead);

    const tbody = document.createElement('tbody');
    events.forEach((ev) => {
      const tr = document.createElement('tr');
      const tsTd = document.createElement('td');
      const tsCode = document.createElement('code');
      tsCode.textContent = ev.occurred_at || '';
      tsTd.appendChild(tsCode);
      tr.appendChild(tsTd);

      const rTd = document.createElement('td');
      const rCode = document.createElement('code');
      rCode.textContent = ev.roll_number || '';
      rTd.appendChild(rCode);
      tr.appendChild(rTd);

      const tTd = document.createElement('td');
      const badge = document.createElement('span');
      badge.className = 'badge badge-secondary';
      badge.textContent = ev.event_type || '';
      tTd.appendChild(badge);
      tr.appendChild(tTd);

      const dTd = document.createElement('td');
      const dCode = document.createElement('code');
      dCode.style.fontSize = '0.8rem';
      dCode.textContent = ev.details || '';
      dTd.appendChild(dCode);
      tr.appendChild(dTd);
      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    wrap.appendChild(table);
    eventsContainer.appendChild(wrap);
  }

  function applyCandidates(candidates) {
    if (candidatesBody) {
      candidatesBody.textContent = '';
      candidates.forEach((c) => candidatesBody.appendChild(buildProctorCandidateRow(c)));
    }
    lastCandidatesSig = buildCandidatesSig(candidates);
    deferredCandidates = null;
    setLiveBadgeStatus(liveBadge, 'Live Sync', false);
  }

  if (candidatesBody) {
    candidatesBody.addEventListener('focusout', () => {
      setTimeout(() => {
        if (deferredCandidates && !isProctorInteracting()) {
          applyCandidates(deferredCandidates);
        }
      }, 0);
    });
  }

  async function pollProctor() {
    if (document.visibilityState === 'hidden') return;
    try {
      const res = await fetch(`/api/proctor/sessions/${sessionId}`, {
        headers: { 'Accept': 'application/json' },
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 403 || res.status === 404) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      const summary = data.summary || {};
      if (onlineEl) onlineEl.textContent = String(summary.online ?? 0);
      if (staleEl) staleEl.textContent = String(summary.stale ?? 0);
      if (offlineEl) offlineEl.textContent = String(summary.offline ?? 0);
      if (submittedEl) submittedEl.textContent = String(summary.submitted ?? 0);
      if (anomaliesEl) anomaliesEl.textContent = String(summary.total_anomalies ?? 0);
      if (rosterEl) rosterEl.textContent = String(summary.total_roster ?? 0);

      const events = data.recent_events || [];
      const nextEventsSig = buildEventsSig(events);
      if (nextEventsSig !== lastEventsSig) {
        lastEventsSig = nextEventsSig;
        renderProctorEvents(events);
      }

      const candidates = data.candidates || [];
      const nextCandSig = buildCandidatesSig(candidates);
      if (nextCandSig !== lastCandidatesSig) {
        if (isProctorInteracting()) {
          deferredCandidates = candidates;
          setLiveBadgeStatus(liveBadge, 'Updates Waiting', true);
        } else {
          applyCandidates(candidates);
        }
      }
    } catch (err) {
      // Ignore transient polling failures
    }
  }

  const pollTimer = setInterval(pollProctor, 4000);
}

/**
 * Candidate Post-Submit Receipt Live Publish Watcher (~4s polling until Exam Controller publishes).
 */
function initCbtSubmittedMonitor() {
  const monitor = document.getElementById('cbtReceiptMonitor');
  if (!monitor || monitor.dataset.resultsPublished === '1') return;

  const sessionCode = monitor.dataset.sessionCode;
  const admitCode = monitor.dataset.admitCode || '';
  if (!sessionCode) return;

  const statusCell = document.getElementById('cbtReceiptPublishStatus');
  const actionsWrap = document.getElementById('cbtReceiptActions');

  async function pollPublishStatus() {
    if (document.visibilityState === 'hidden') return;
    try {
      const qs = admitCode ? `?admit_code=${encodeURIComponent(admitCode)}` : '';
      const res = await fetch(`/api/cbt/sessions/${encodeURIComponent(sessionCode)}/receipt${qs}`, {
        headers: { 'Accept': 'application/json' },
      });
      if (!res.ok) {
        if (res.status === 401 || res.status === 403 || res.status === 404) clearInterval(pollTimer);
        return;
      }

      const data = await res.json();
      if (!data.results_published) return;

      monitor.dataset.resultsPublished = '1';
      clearInterval(pollTimer);

      if (statusCell) {
        statusCell.textContent = '';
        const pubBadge = document.createElement('span');
        pubBadge.className = 'badge badge-active';
        pubBadge.textContent = 'Published';
        statusCell.appendChild(pubBadge);
      }

      const targetAdmit = data.admit_code || admitCode;
      if (actionsWrap && !document.getElementById('viewOfficialScorecardBtn')) {
        const btn = document.createElement('a');
        btn.id = 'viewOfficialScorecardBtn';
        btn.href = `/cbt/${encodeURIComponent(sessionCode)}/result${targetAdmit ? `?admit_code=${encodeURIComponent(targetAdmit)}` : ''}`;
        btn.className = 'btn btn-primary';
        btn.textContent = 'View Official Scorecard & Answer Key';
        actionsWrap.insertBefore(btn, actionsWrap.firstChild);
      }

      showLiveAlertBanner(
        'Official CBT results have been published! Click below to view your scorecard and answer key.',
        { variant: 'success' }
      );
    } catch (err) {
      // Ignore transient network errors
    }
  }

  const pollTimer = setInterval(pollPublishStatus, 4000);
}

/**
 * Shared DOM updater for #diagnosticSummaryCard (used by both Classroom/Learning and CBT monitors).
 */
function updateDiagnosticSummaryCard(diagData) {
  const card = document.getElementById('diagnosticSummaryCard');
  if (!card || !diagData || !diagData.summary) return;

  const s = diagData.summary;
  const evalEl = document.getElementById('diagCardEvaluated');
  const strugEl = document.getElementById('diagCardStruggling');
  const troublesEl = document.getElementById('diagCardTroubles');
  const avgEl = document.getElementById('diagCardAvgAcc');
  const weakestBody = document.getElementById('diagCardWeakestBody');

  if (evalEl) evalEl.textContent = `${s.evaluated_students} / ${s.total_roster}`;
  if (strugEl) {
    strugEl.textContent = String(s.struggling_overall_count);
    strugEl.className = s.struggling_overall_count > 0 ? 'diag-text-danger' : 'diag-text-success';
  }
  if (troublesEl) {
    const plural = s.students_with_troubles_count === 1 ? '' : 's';
    troublesEl.textContent = `${s.students_with_troubles_count} student${plural}`;
    troublesEl.className = s.students_with_troubles_count > 0 ? 'diag-text-warning' : 'diag-text-success';
  }
  if (avgEl) avgEl.textContent = `${s.average_accuracy_pct}%`;

  if (weakestBody) {
    weakestBody.textContent = '';
    if ((s.evaluated_students || 0) <= 0) {
      weakestBody.textContent = 'Waiting for submitted attempts to compute Student, Topic, and Question-Type struggle areas (< 50% threshold).';
      return;
    }

    weakestBody.appendChild(document.createTextNode('Weakest Topic: '));
    const topicStrong = document.createElement('strong');
    topicStrong.textContent = s.weakest_topic ? s.weakest_topic.topic : 'N/A';
    weakestBody.appendChild(topicStrong);
    if (s.weakest_topic) {
      weakestBody.appendChild(
        document.createTextNode(
          ` (${s.weakest_topic.struggling_students_count}/${s.weakest_topic.evaluated_students} struggled, ${s.weakest_topic.average_accuracy_pct}% acc)`
        )
      );
    }

    weakestBody.appendChild(document.createTextNode(' \u2022 Weakest Type: '));
    const typeStrong = document.createElement('strong');
    typeStrong.textContent = s.weakest_question_type ? s.weakest_question_type.label : 'N/A';
    weakestBody.appendChild(typeStrong);
    if (s.weakest_question_type) {
      weakestBody.appendChild(
        document.createTextNode(
          ` (${s.weakest_question_type.struggling_students_count}/${s.weakest_question_type.evaluated_students} struggled, ${s.weakest_question_type.average_accuracy_pct}% acc)`
        )
      );
    }
  }
}

/**
 * Interactive Student Trouble Matrix filtering and search on /sessions/{id}/diagnostics
 * and /controller/sessions/{id}/diagnostics (100% CSP-clean).
 */
function initDiagnosticReportControls() {
  const page = document.getElementById('diagnosticReportPage');
  if (!page) return;

  const filterBtns = Array.from(page.querySelectorAll('.diag-filter-btn[data-diag-filter]'));
  const dimBtns = Array.from(page.querySelectorAll('.diag-dim-filter-btn[data-dim-filter-axis]'));
  const searchInput = document.getElementById('diagStudentSearch');
  const rows = Array.from(page.querySelectorAll('tr.diag-student-row'));
  const emptyMsg = document.getElementById('diagEmptyFilterMsg');
  const dimBar = document.getElementById('diagActiveDimBar');
  const dimBarText = document.getElementById('diagActiveDimText');
  const clearDimBtn = document.getElementById('diagClearDimBtn');
  const studentSection = document.getElementById('studentDiagnosticSection');

  let activeFilter = 'all';
  let activeDim = null; // { axis: 'question_type' | 'topic', key: string, label: string }

  function parseJsonList(raw) {
    if (!raw) return [];
    try {
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }

  function applyFilter() {
    const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
    let visibleCount = 0;

    rows.forEach((tr) => {
      const band = tr.dataset.band || '';
      const needsAttn = tr.dataset.needsAttention === '1';
      const searchText = tr.dataset.searchText || '';

      let matchesMode = true;
      if (activeFilter === 'struggling') {
        matchesMode = band === 'struggling';
      } else if (activeFilter === 'troubles') {
        matchesMode = needsAttn;
      }

      let matchesDim = true;
      if (activeDim) {
        const list = activeDim.axis === 'question_type'
          ? parseJsonList(tr.dataset.weakQtypes)
          : parseJsonList(tr.dataset.weakTopics);
        matchesDim = list.includes(activeDim.key);
      }

      const matchesSearch = !query || searchText.includes(query);
      const show = matchesMode && matchesDim && matchesSearch;
      tr.style.display = show ? '' : 'none';
      if (show) visibleCount += 1;
    });

    if (dimBar && dimBarText) {
      if (activeDim) {
        const axisLabel = activeDim.axis === 'question_type' ? 'Question Type' : 'Topic';
        dimBarText.textContent = `Filtered by ${axisLabel}: ${activeDim.label} (${visibleCount} student${visibleCount === 1 ? '' : 's'})`;
        dimBar.style.display = 'flex';
      } else {
        dimBar.style.display = 'none';
      }
    }

    if (emptyMsg) {
      emptyMsg.style.display = visibleCount === 0 && rows.length > 0 ? 'block' : 'none';
    }
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeFilter = btn.dataset.diagFilter || 'all';
      filterBtns.forEach((b) => b.classList.toggle('is-active', b === btn));
      applyFilter();
    });
  });

  dimBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const axis = btn.dataset.dimFilterAxis || '';
      const key = btn.dataset.dimFilterKey || '';
      const label = btn.dataset.dimFilterLabel || key;
      const isSame = activeDim && activeDim.axis === axis && activeDim.key === key;
      activeDim = isSame ? null : { axis, key, label };
      dimBtns.forEach((b) => {
        const match = activeDim && b.dataset.dimFilterAxis === activeDim.axis && b.dataset.dimFilterKey === activeDim.key;
        b.classList.toggle('is-active', Boolean(match));
      });
      applyFilter();
      if (activeDim && studentSection) {
        studentSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

  if (clearDimBtn) {
    clearDimBtn.addEventListener('click', () => {
      activeDim = null;
      dimBtns.forEach((b) => b.classList.remove('is-active'));
      applyFilter();
    });
  }

  if (searchInput) {
    searchInput.addEventListener('input', applyFilter);
  }
}



