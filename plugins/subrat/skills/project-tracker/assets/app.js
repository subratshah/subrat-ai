/* Shared project-tracker interactions: disclosures, persisted facet filters,
   result feedback, deep links, and section-aware outline navigation. */

(function (factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', function () {
      api.init(document, window);
    });
  }
})(function () {
  var FACET_ROW_ATTR = { status: 'data-status', source: 'data-source' };
  var ALLOWED_FACETS = {
    status: ['blocked', 'open,at_risk,fyi', 'in_progress', 'done,resolved'],
    source: ['github', 'slack', 'jira', 'confluence']
  };

  function entryBody(row) {
    var body = row.nextElementSibling;
    return body && body.classList.contains('entry-body') ? body : null;
  }

  function itemLabel(row) {
    var id = row.querySelector('.entry-id');
    var title = row.querySelector('.entry-title');
    var parts = [];
    if (id && id.textContent.trim()) parts.push(id.textContent.trim());
    if (title && title.textContent.trim()) parts.push(title.textContent.trim());
    return parts.join(': ') || 'item';
  }

  function updateDisclosureLabel(row, expanded) {
    var toggle = row.querySelector('button.chevron');
    if (!toggle) return;
    toggle.setAttribute('aria-label', (expanded ? 'Collapse' : 'Expand') + ' details for ' + itemLabel(row));
  }

  function setExpanded(row, expanding) {
    var body = entryBody(row);
    var toggle = row.querySelector('button.chevron');
    row.classList.toggle('expanded', expanding);
    if (toggle) toggle.setAttribute('aria-expanded', expanding ? 'true' : 'false');
    updateDisclosureLabel(row, expanding);
    if (body) body.hidden = !expanding || row.hidden;
  }

  function wireRowToggle(doc) {
    doc.querySelectorAll('.entry-row').forEach(function (row) {
      var body = entryBody(row);
      var placeholder = row.querySelector('.chevron');
      if (!placeholder) return;
      if (body && row.id) body.id = row.id + '-details';

      var toggle = doc.createElement('button');
      toggle.type = 'button';
      toggle.className = 'chevron';
      if (body) toggle.setAttribute('aria-controls', body.id);
      placeholder.replaceWith(toggle);
      toggle.addEventListener('click', function () {
        setExpanded(row, !row.classList.contains('expanded'));
      });
      setExpanded(row, row.classList.contains('expanded'));
    });
  }

  function normalizeFacetValue(facet, value) {
    return ALLOWED_FACETS[facet] && ALLOWED_FACETS[facet].indexOf(value) !== -1 ? value : null;
  }

  function statusCalloutState(value) {
    var normalized = normalizeFacetValue('status', value);
    return normalized ? { status: normalized } : null;
  }

  function statusCalloutHref(value) {
    var state = statusCalloutState(value);
    return state ? rewriteTrackerHref('tasks.html', state) : null;
  }

  function readFilterState(locationOrSearch) {
    var search = typeof locationOrSearch === 'string'
      ? locationOrSearch
      : (locationOrSearch && locationOrSearch.search) || '';
    var params = new URLSearchParams(search);
    var state = {};
    Object.keys(ALLOWED_FACETS).forEach(function (facet) {
      var value = normalizeFacetValue(facet, params.get(facet));
      if (value) state[facet] = value;
    });
    return state;
  }

  function rewriteTrackerHref(href, state) {
    if (!href || href.charAt(0) === '#' || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href)) return href;
    var hashIndex = href.indexOf('#');
    var hash = hashIndex === -1 ? '' : href.slice(hashIndex);
    var beforeHash = hashIndex === -1 ? href : href.slice(0, hashIndex);
    var queryIndex = beforeHash.indexOf('?');
    var path = queryIndex === -1 ? beforeHash : beforeHash.slice(0, queryIndex);
    var query = queryIndex === -1 ? '' : beforeHash.slice(queryIndex + 1);
    var normalizedPath = path.replace(/^\.\//, '');
    if (!/^[^/]+\.html$/.test(normalizedPath)) return href;

    var params = new URLSearchParams(query);
    Object.keys(ALLOWED_FACETS).forEach(function (facet) {
      if (state[facet]) params.set(facet, state[facet]);
      else params.delete(facet);
    });
    var serialized = params.toString();
    return path + (serialized ? '?' + serialized : '') + hash;
  }

  function rowMatchesFilters(status, source, effective) {
    return Object.keys(effective).every(function (facet) {
      var value = effective[facet];
      if (!value || value === 'all') return true;
      var rowValue = facet === 'status' ? status : source;
      return value.split(',').indexOf(rowValue) !== -1;
    });
  }

  function writeFilterURL(win, state) {
    try {
      var url = new URL(win.location.href);
      Object.keys(ALLOWED_FACETS).forEach(function (facet) {
        if (state[facet]) url.searchParams.set(facet, state[facet]);
        else url.searchParams.delete(facet);
      });
      win.history.replaceState(null, '', url.href);
    } catch (_error) {
      /* file:// viewers without History API still keep in-page filtering. */
    }
  }

  function rewriteTrackerLinks(doc, state) {
    doc.querySelectorAll('a[href]').forEach(function (link) {
      if (link.hasAttribute('data-status-filter')) {
        var calloutHref = statusCalloutHref(link.getAttribute('data-status-filter'));
        if (calloutHref) link.setAttribute('href', calloutHref);
        return;
      }
      var original = link.getAttribute('data-filter-base-href') || link.getAttribute('href');
      if (!link.hasAttribute('data-filter-base-href')) link.setAttribute('data-filter-base-href', original);
      link.setAttribute('href', rewriteTrackerHref(original, state));
    });
  }

  function directRows(grid) {
    return Array.prototype.filter.call(grid.children, function (child) {
      return child.classList && child.classList.contains('entry-row');
    });
  }

  function syncSectionVisibility(doc) {
    doc.querySelectorAll('.entries-grid').forEach(function (grid) {
      var rows = directRows(grid);
      if (!rows.length) return;
      var hasVisibleRows = rows.some(function (row) { return !row.hidden; });
      grid.hidden = !hasVisibleRows;
      var heading = grid.previousElementSibling;
      if (heading && heading.classList.contains('sechead')) heading.hidden = !hasVisibleRows;
    });
  }

  function wireFilters(doc, win) {
    var containers = Array.prototype.slice.call(doc.querySelectorAll('[data-facet]'));
    var rows = Array.prototype.slice.call(doc.querySelectorAll('.entry-row'));
    var state = readFilterState(win.location);

    function enabledTabs(container) {
      return Array.prototype.slice.call(container.querySelectorAll('.filter-tab:not(:disabled)'));
    }

    function effectiveState() {
      var effective = {};
      containers.forEach(function (container) {
        var facet = container.getAttribute('data-facet');
        var tabs = enabledTabs(container);
        var allowed = tabs.map(function (tab) { return tab.getAttribute('data-filter'); });
        effective[facet] = allowed.indexOf(state[facet]) !== -1 ? state[facet] : 'all';
      });
      return effective;
    }

    function syncFacetUI() {
      var effective = effectiveState();
      containers.forEach(function (container) {
        var facet = container.getAttribute('data-facet');
        var facetValue = effective[facet];
        enabledTabs(container).forEach(function (tab) {
          var active = tab.getAttribute('data-filter') === facetValue;
          tab.classList.toggle('active', active);
          tab.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
      });
    }

    function applyFilters() {
      var effective = effectiveState();
      var visible = 0;
      rows.forEach(function (row) {
        var show = rowMatchesFilters(
          row.getAttribute(FACET_ROW_ATTR.status),
          row.getAttribute(FACET_ROW_ATTR.source),
          effective
        );
        row.hidden = !show;
        if (show) visible += 1;
        var body = entryBody(row);
        if (body) body.hidden = !show || !row.classList.contains('expanded');
      });

      syncSectionVisibility(doc);
      var visibleCount = doc.querySelector('[data-visible-count]');
      var totalCount = doc.querySelector('[data-total-count]');
      var empty = doc.querySelector('[data-filter-empty]');
      if (visibleCount) visibleCount.textContent = String(visible);
      if (totalCount) totalCount.textContent = String(rows.length);
      if (empty) empty.hidden = rows.length === 0 || visible !== 0;
      doc.dispatchEvent(new win.CustomEvent('tracker:filterchange', {
        detail: { visible: visible, total: rows.length }
      }));
    }

    function persistAndApply() {
      syncFacetUI();
      writeFilterURL(win, state);
      rewriteTrackerLinks(doc, state);
      applyFilters();
    }

    containers.forEach(function (container) {
      var facet = container.getAttribute('data-facet');
      enabledTabs(container).forEach(function (tab) {
        tab.addEventListener('click', function () {
          state[facet] = tab.getAttribute('data-filter');
          persistAndApply();
        });
      });
    });

    doc.querySelectorAll('[data-reset-facet]').forEach(function (reset) {
      if (reset.disabled) return;
      reset.addEventListener('click', function () {
        delete state[reset.getAttribute('data-reset-facet')];
        persistAndApply();
      });
    });

    doc.querySelectorAll('[data-clear-filters]').forEach(function (clear) {
      clear.addEventListener('click', function () {
        state = {};
        persistAndApply();
        var results = doc.querySelector('.filter-results');
        if (results) results.focus();
      });
    });

    function ensureVisible(row) {
      var changed = false;
      var effective = effectiveState();
      Object.keys(effective).forEach(function (facet) {
        var value = effective[facet];
        if (value === 'all') return;
        var rowValue = row.getAttribute(FACET_ROW_ATTR[facet]);
        if (value.split(',').indexOf(rowValue) === -1) {
          delete state[facet];
          changed = true;
        }
      });
      if (changed) persistAndApply();
    }

    persistAndApply();
    return { apply: applyFilters, ensureVisible: ensureVisible };
  }

  function sectionGrid(target) {
    var sibling = target.nextElementSibling;
    while (sibling && !sibling.classList.contains('sechead')) {
      if (sibling.classList.contains('entries-grid')) return sibling;
      sibling = sibling.nextElementSibling;
    }
    return null;
  }

  function enhanceOutline(doc, win) {
    var rail = doc.querySelector('.outline-rail');
    if (!rail) return { update: function () {} };
    var sections = [];

    Array.prototype.slice.call(rail.querySelectorAll('a[href^="#"]')).forEach(function (link) {
      var target = doc.getElementById(link.getAttribute('href').slice(1));
      if (!target || target.classList.contains('entry-row')) return;
      link.classList.add('rail-section');
      var grid = sectionGrid(target);
      var details = [];
      if (grid) {
        directRows(grid).forEach(function (row) {
          var id = row.querySelector('.entry-id');
          var title = row.querySelector('.entry-title');
          if (!row.id || !id || !title) return;
          var detail = doc.createElement('a');
          detail.className = 'rail-detail';
          detail.href = '#' + row.id;
          detail.textContent = id.textContent.trim() + ' — ' + title.textContent.trim();
          detail.hidden = true;
          rail.insertBefore(detail, link.nextSibling);
          link = detail;
          details.push({ link: detail, row: row });
        });
      }
      sections.push({ link: rail.querySelector('a[href="#' + target.id + '"]'), target: target, grid: grid, details: details });
    });

    function update() {
      sections.forEach(function (section) {
        var rows = section.grid ? directRows(section.grid) : [];
        section.link.hidden = rows.length > 0 && !rows.some(function (row) { return !row.hidden; });
      });
      var visibleSections = sections.filter(function (section) { return !section.link.hidden; });
      var active = visibleSections[0] || null;
      visibleSections.forEach(function (section) {
        if (!section.target.hidden && section.target.getBoundingClientRect().top <= 150) active = section;
      });
      sections.forEach(function (section) {
        var isActive = section === active;
        section.link.classList.toggle('active', isActive);
        if (isActive) section.link.setAttribute('aria-current', 'location');
        else section.link.removeAttribute('aria-current');
        section.details.forEach(function (detail) {
          detail.link.hidden = !isActive || detail.row.hidden;
        });
      });
    }

    var scheduled = false;
    win.addEventListener('scroll', function () {
      if (scheduled) return;
      scheduled = true;
      win.requestAnimationFrame(function () {
        scheduled = false;
        update();
      });
    }, { passive: true });
    doc.addEventListener('tracker:filterchange', update);
    win.addEventListener('hashchange', update);
    update();
    return { update: update };
  }

  function activateEntry(doc, id) {
    if (!id) return;
    var el = doc.getElementById(id);
    if (!el) return;
    if (el.classList.contains('entry-row')) {
      setExpanded(el, true);
      el.scrollIntoView({ block: 'center' });
    } else if (el.tagName === 'DETAILS') {
      el.open = true;
      el.scrollIntoView({ block: 'center' });
    }
  }

  function init(doc, win) {
    wireRowToggle(doc);
    var outline = enhanceOutline(doc, win);
    var filters = wireFilters(doc, win);

    function openId(id) {
      var row = doc.getElementById(id);
      if (row && row.classList.contains('entry-row')) filters.ensureVisible(row);
      activateEntry(doc, id);
      outline.update();
    }

    doc.addEventListener('click', function (event) {
      var link = event.target.closest('a[href^="#"]');
      if (link) openId(link.getAttribute('href').slice(1));
    });
    if (win.location.hash) openId(win.location.hash.slice(1));
    outline.update();
  }

  return {
    init: init,
    normalizeFacetValue: normalizeFacetValue,
    statusCalloutState: statusCalloutState,
    statusCalloutHref: statusCalloutHref,
    readFilterState: readFilterState,
    rewriteTrackerHref: rewriteTrackerHref,
    rowMatchesFilters: rowMatchesFilters
  };
});
