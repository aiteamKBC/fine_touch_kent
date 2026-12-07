/* Reuse Django's bundled Select2 for native dropdowns, including added inlines.
 * Existing autocomplete widgets retain their own AJAX configuration. */
(() => {
  const config = document.currentScript.dataset;
  const load = src => new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
  async function init() {
    const previousJQuery = window.jQuery;
    const previousDollar = window.$;
    try {
      if (!window.django?.jQuery) {
        await load(config.jquery);
        window.django = { ...window.django, jQuery: window.jQuery };
      }
      const $ = window.django.jQuery;
      if (!$.fn.select2) {
        window.jQuery = $;
        await load(config.select2);
      }
      const enhance = () => {
        document.querySelectorAll('select').forEach(select => {
          if (select.matches('.select2-hidden-accessible,.admin-autocomplete,.unfold-admin-autocomplete,.unfold-filter-autocomplete,.selectfilter,.selectfilterstacked') ||
              select.closest('.empty-form,.selector') || select.id.includes('__prefix__') || select.size > 1) return;
          $(select).select2({
            width: '100%',
            dir: document.documentElement.dir || 'ltr',
            minimumResultsForSearch: 8,
            dropdownParent: $(select.closest('[role="dialog"],#filter-form') || document.body),
          });
        });
      };
      enhance();
      document.addEventListener('formset:added', () => setTimeout(enhance, 0));
      document.addEventListener('htmx:afterSwap', enhance);
      document.addEventListener('reset', event => {
        setTimeout(() => $(event.target).find('select.select2-hidden-accessible').trigger('change.select2'), 0);
      });
    } catch (error) {
      // Native selects remain functional if a local dependency cannot load.
      console.warn('Kent dropdown enhancement unavailable', error);
    } finally {
      window.jQuery = previousJQuery;
      window.$ = previousDollar;
    }
  }
  if (document.readyState === 'complete') init();
  else window.addEventListener('load', init, { once: true });
})();
