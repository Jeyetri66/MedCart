// Small progressive enhancement: prevent accidental repeated form submission.
document.querySelectorAll('form').forEach((form) => {
  form.addEventListener('submit', () => {
    const button = form.querySelector('button[type="submit"], button:not([type])');
    if (button && !button.dataset.keepLabel) {
      button.dataset.keepLabel = button.textContent;
      button.textContent = 'Please wait…';
      button.disabled = true;
    }
  });
});
