// Inspect behaviour shared by inspect artifacts.
// Pairs with theme.css (.artifact-shell/.artifact-sidebar/.toc/.artifact-card/.chip/.submitbar) and with
// submit-handler.js, which must be inlined ahead of this file.
//
// Contract with the renderer:
//   - every section is <article class="artifact-card card" id="s{n}" data-title="...">
//   - the rail holds <a href="#s{n}" data-target="s{n}"> entries
//   - decision chips are <button class="chip" data-section="s{n}" data-value="...">
//   - notes are <textarea data-note="s{n}">
(function () {
  'use strict';

  var DECISIONS = [
    ['approve', 'Approve'],
    ['change', 'Change'],
    ['defer', 'Defer']
  ];

  function ready(fn) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  ready(function () {
    var cards = Array.prototype.slice.call(document.querySelectorAll('.artifact-card[id], .card[id]'));
    if (!cards.length) return;

    var links = {};
    Array.prototype.forEach.call(document.querySelectorAll('.toc a[data-target]'), function (link) {
      links[link.dataset.target] = link;
    });

    var state = {};
    cards.forEach(function (card) { state[card.id] = { decision: '', note: '' }; });

    var countNode = document.querySelector('[data-count]');
    var statusNode = document.querySelector('[data-status]');

    function setStatus(message, isError) {
      if (!statusNode) return;
      statusNode.textContent = message;
      statusNode.classList.toggle('error', Boolean(isError));
    }

    function updateCount() {
      if (!countNode) return;
      var marked = cards.filter(function (card) { return state[card.id].decision; }).length;
      countNode.textContent = marked + ' of ' + cards.length + ' reviewed';
    }

    function choose(card, value) {
      var entry = state[card.id];
      entry.decision = entry.decision === value ? '' : value;
      if (entry.decision) {
        card.dataset.decision = entry.decision;
      } else {
        delete card.dataset.decision;
      }
      var link = links[card.id];
      if (link) {
        if (entry.decision) link.dataset.state = entry.decision;
        else delete link.dataset.state;
      }
      Array.prototype.forEach.call(
        card.querySelectorAll('.chip[data-section="' + card.id + '"]'),
        function (chip) {
          chip.setAttribute('aria-pressed', String(chip.dataset.value === entry.decision));
        }
      );
      updateCount();
    }

    cards.forEach(function (card) {
      Array.prototype.forEach.call(card.querySelectorAll('.chip'), function (chip) {
        chip.addEventListener('click', function () { choose(card, chip.dataset.value); });
      });
      var note = card.querySelector('[data-note]');
      if (note) {
        note.addEventListener('input', function () { state[card.id].note = note.value; });
      }
    });

    // Scroll-spy: the rail entry for the section nearest the top stays current.
    function spy() {
      var best = null;
      var bestDistance = Infinity;
      cards.forEach(function (card) {
        var distance = Math.abs(card.getBoundingClientRect().top - 90);
        if (distance < bestDistance) { bestDistance = distance; best = card; }
      });
      cards.forEach(function (card) {
        var link = links[card.id];
        var active = card === best;
        card.classList.toggle('is-active', active);
        if (link) link.setAttribute('aria-current', String(active));
      });
    }

    var scheduled = false;
    function onScroll() {
      if (scheduled) return;
      scheduled = true;
      window.requestAnimationFrame(function () { scheduled = false; spy(); });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    spy();

    var submit = document.querySelector('[data-submit]');
    if (!submit) { updateCount(); return; }

    submit.addEventListener('click', function () {
      var overall = document.querySelector('[data-overall]');
      var sections = cards
        .map(function (card) {
          var entry = state[card.id];
          if (!entry.decision && !entry.note.trim()) return null;
          return {
            id: card.id,
            title: card.dataset.title || '',
            decision: entry.decision || 'approve',
            note: entry.note.trim()
          };
        })
        .filter(Boolean);

      if (!sections.length && !(overall && overall.value.trim())) {
        setStatus('Mark a section or write a response before sending.', true);
        return;
      }

      var payload = {
        skill: 'html-artifact',
        kind: document.body.dataset.kind || 'digest',
        artifact: document.title,
        version: 1,
        data: {
          source: document.body.dataset.source || '',
          overall: overall ? overall.value.trim() : '',
          sections: sections
        }
      };

      setStatus('Sending…', false);
      window.submitToAgent(payload, {
        redactSecrets: true,
        onResult: function (message) { setStatus(message, false); }
      });
    });

    updateCount();
  });
})();
