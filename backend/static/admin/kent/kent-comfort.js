/* Retire the old reading preference; use the standard admin typography. */
(() => {
  document.documentElement.classList.remove('kent-large-reading');
  try { localStorage.removeItem('kent-large-reading'); } catch { /* Optional storage. */ }
})();
