/* ==========================================================================
   project-tracker dashboard — shared page script
   Single source for the three interactions every page needs: expand/collapse
   an .entry-row, filter rows by status, and deep-link to a row via #hash
   (from this page or a cross-ref on another page). Loaded by every page;
   no page carries its own inline <script> for these concerns.

   Standardized ids (fixes drift in the hand-authored original, which had
   `filter-tabs` on one page and `filterTabs` on another):
     - filter tab container: #filter-tabs (status) / #source-filter-tabs
       (source) — each carries data-facet="status"|"source" so wireFilters()
       can generalize instead of hardcoding one container.
     - filter tab buttons:   .filter-tab[data-filter="<value|all>"]
   A page may have zero, one, or both facet containers — they combine via
   AND (a row shows only if every present facet's active value is "all" or
   matches that row's corresponding data-status/data-source attribute).
   Every generated page may provide status filters; source filters are limited
   to status/tasks/open-items. A page that omits both containers simply causes
   this script to no-op for filtering.
   ========================================================================== */

(function () {
  function entryBody(row) {
    var body = row.nextElementSibling;
    return body && body.classList.contains('entry-body') ? body : null;
  }

  function setExpanded(row, expanding) {
    var body = entryBody(row);
    var toggle = row.querySelector('.chevron');
    row.classList.toggle('expanded', expanding);
    if (toggle) toggle.setAttribute('aria-expanded', expanding ? 'true' : 'false');
    if (body) body.style.display = expanding ? 'block' : 'none';
  }

  function activateEntry(id) {
    if (!id) return;
    var el = document.getElementById(id);
    if (!el) return;
    if (el.classList.contains('entry-row')) {
      setExpanded(el, true);
      el.scrollIntoView({ block: 'center' });
      return;
    }
    if (el.tagName === 'DETAILS') {
      el.open = true;
      el.scrollIntoView({ block: 'center' });
    }
  }

  function wireRowToggle() {
    document.querySelectorAll('.entry-row').forEach(function (row) {
      var body = entryBody(row);
      var chevron = row.querySelector('.chevron');
      var toggle;
      if (body && row.id) {
        body.id = row.id + '-details';
      }
      if (chevron) {
        toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'chevron';
        toggle.setAttribute('aria-label', 'Toggle details');
        toggle.setAttribute('aria-expanded', row.classList.contains('expanded') ? 'true' : 'false');
        if (body) toggle.setAttribute('aria-controls', body.id);
        chevron.replaceWith(toggle);
        toggle.addEventListener('click', function (e) {
          e.stopPropagation();
          setExpanded(row, !row.classList.contains('expanded'));
        });
      }

      row.addEventListener('click', function (e) {
        if (e.target.closest('a')) return;
        setExpanded(row, !row.classList.contains('expanded'));
      });
    });
  }

  var FACET_ROW_ATTR = { status: 'data-status', source: 'data-source' };

  function wireFilters() {
    var containers = Array.prototype.slice.call(document.querySelectorAll('[data-facet]'));
    if (!containers.length) return;
    var rows = Array.prototype.slice.call(document.querySelectorAll('.entry-row'));
    var active = {};

    function applyFilters() {
      rows.forEach(function (row) {
        var body = entryBody(row);
        var show = Object.keys(active).every(function (facet) {
          var value = active[facet];
          return value === 'all' || value.split(',').indexOf(row.getAttribute(FACET_ROW_ATTR[facet])) !== -1;
        });
        row.style.display = show ? '' : 'none';
        if (body) body.style.display = show ? (row.classList.contains('expanded') ? 'block' : 'none') : 'none';
      });
    }

    containers.forEach(function (container) {
      var facet = container.getAttribute('data-facet');
      var tabs = Array.prototype.slice.call(container.querySelectorAll('.filter-tab'));
      active[facet] = 'all';
      tabs.forEach(function (tab) {
        tab.setAttribute('aria-pressed', tab.classList.contains('active') ? 'true' : 'false');
        tab.addEventListener('click', function () {
          tabs.forEach(function (t) {
            t.classList.remove('active');
            t.setAttribute('aria-pressed', 'false');
          });
          tab.classList.add('active');
          tab.setAttribute('aria-pressed', 'true');
          active[facet] = tab.getAttribute('data-filter');
          applyFilters();
        });
      });
    });

    document.querySelectorAll('[data-reset-facet]').forEach(function (reset) {
      reset.addEventListener('click', function () {
        var facet = reset.getAttribute('data-reset-facet');
        var container = document.querySelector('[data-facet="' + facet + '"]');
        if (!container) return;
        active[facet] = 'all';
        container.querySelectorAll('.filter-tab').forEach(function (tab) {
          tab.classList.remove('active');
          tab.setAttribute('aria-pressed', 'false');
        });
        applyFilters();
      });
    });
  }

  function wireHashLinks() {
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[href^="#"]');
      if (a) activateEntry(a.getAttribute('href').slice(1));
    });
  }

  function enhanceOutline() {
    var rail = document.querySelector('.outline-rail');
    if (!rail) return;

    Array.prototype.slice.call(rail.querySelectorAll('a[href^="#"]')).forEach(function (link) {
      var id = link.getAttribute('href').slice(1);
      var target = document.getElementById(id);
      if (!target) return;

      if (target.classList.contains('entry-row')) {
        link.classList.add('rail-detail');
        return;
      }

      if (!target.classList.contains('sechead') && !/^H[1-6]$/.test(target.tagName)) return;
      var sibling = target.nextElementSibling;
      while (sibling && !sibling.classList.contains('entries-grid')) sibling = sibling.nextElementSibling;
      if (!sibling) return;

      Array.prototype.slice.call(sibling.querySelectorAll('.entry-row[id]')).forEach(function (row) {
        var detail = document.createElement('a');
        detail.className = 'rail-detail';
        detail.href = '#' + row.id;
        detail.textContent = row.querySelector('.entry-id').textContent.trim() + ' — ' + row.querySelector('.entry-title').textContent.trim();
        rail.insertBefore(detail, link.nextSibling);
        link = detail;
      });
    });

    var links = Array.prototype.slice.call(rail.querySelectorAll('a[href^="#"]'));
    var items = links.map(function (link) {
      return { link: link, target: document.getElementById(link.getAttribute('href').slice(1)) };
    }).filter(function (item) { return item.target; });

    function updateActive() {
      var active = items[0];
      items.forEach(function (item) {
        if (item.target.getBoundingClientRect().top <= 150) active = item;
      });
      links.forEach(function (link) { link.classList.remove('active'); });
      if (active) active.link.classList.add('active');
    }

    window.addEventListener('scroll', updateActive, { passive: true });
    updateActive();
  }

  document.addEventListener('DOMContentLoaded', function () {
    wireRowToggle();
    wireFilters();
    wireHashLinks();
    enhanceOutline();
    if (window.location.hash) activateEntry(window.location.hash.slice(1));
  });
})();
