document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.top nav');

  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
    });
    nav.addEventListener('click', (event) => {
      if (event.target.closest('a')) {
        nav.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  const modeButton = document.querySelector('[data-mode-toggle]');
  const modeLabel = document.querySelector('[data-mode-label]');
  const modeIcon = document.querySelector('.mode-icon');
  const body = document.body;
  const applyMode = (mode) => {
    const dark = mode === 'dark';
    document.documentElement.dataset.mode = mode;
    body.dataset.mode = mode;
    if (modeButton) {
      modeButton.setAttribute('aria-pressed', String(dark));
      modeButton.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
    }
    if (modeLabel) modeLabel.textContent = dark ? 'Light mode' : 'Dark mode';
    if (modeIcon) modeIcon.textContent = dark ? '☀' : '☾';
  };
  applyMode(document.documentElement.dataset.mode || 'light');
  modeButton?.addEventListener('click', () => {
    const next = body.dataset.mode === 'dark' ? 'light' : 'dark';
    localStorage.setItem('campus-mode', next);
    applyMode(next);
  });

  document.querySelectorAll('[data-copy-link]').forEach((button) => {
    button.addEventListener('click', async () => {
      const link = new URL(button.dataset.copyLink, window.location.href).href;
      const status = document.getElementById(button.dataset.copyStatus);
      if (!status) return;
      try {
        if (!navigator.clipboard || !window.isSecureContext) throw new Error('Clipboard unavailable');
        await navigator.clipboard.writeText(link);
        status.textContent = 'Link copied.';
      } catch {
        status.textContent = `Copy this link manually: ${link}`;
      }
    });
  });

  window.setTimeout(() => document.documentElement.classList.remove('has-loader'), 220);
});
