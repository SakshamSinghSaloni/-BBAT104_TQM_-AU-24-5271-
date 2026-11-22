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
});

/**
 * Confirmation Modal
 * Intercepts destructive actions (deletions, session termination) and requires explicit confirmation.
 */
function initConfirmationModal() {
  const modalOverlay = document.getElementById('confirmModal');
  if (!modalOverlay) return;

  const modalTitle = document.getElementById('confirmModalTitle');
  const modalMessage = document.getElementById('confirmModalMessage');
  const confirmBtn = document.getElementById('confirmModalSubmit');
  const cancelBtn = document.getElementById('confirmModalCancel');

  let activeForm = null;

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      activeForm = form;

      const title = form.getAttribute('data-confirm-title') || 'Confirm Action';
      const message = form.getAttribute('data-confirm') || 'Are you sure you want to proceed with this operation?';

      if (modalTitle) modalTitle.textContent = title;
      if (modalMessage) modalMessage.textContent = message;

      modalOverlay.classList.add('open');
    });
  });

  if (cancelBtn) {
    cancelBtn.addEventListener('click', () => {
      modalOverlay.classList.remove('open');
      activeForm = null;
    });
  }

  if (confirmBtn) {
    confirmBtn.addEventListener('click', () => {
      if (activeForm) {
        modalOverlay.classList.remove('open');
        // Bypass data-confirm check on actual submit
        activeForm.removeAttribute('data-confirm');
        activeForm.submit();
      }
    });
  }

  // Close modal when clicking outside box
  modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) {
      modalOverlay.classList.remove('open');
      activeForm = null;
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
      if (submitBtn && !form.hasAttribute('data-confirm')) {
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
