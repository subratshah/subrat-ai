(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root && root.document) api.initialize(root.document, root);
})(typeof window !== 'undefined' ? window : null, function () {
  'use strict';

  function valueOf(node) {
    var field = node.matches && node.matches('input,textarea')
      ? node
      : node.querySelector && node.querySelector('[contenteditable],input,textarea');
    return String(field && 'value' in field ? field.value : (field || node).textContent || '').trim();
  }

  function answerOf(nodes) {
    var type = nodes[0].type;
    if (type === 'radio') {
      var selected = nodes.find(function (node) { return node.checked; });
      return selected ? selected.value : '';
    }
    if (type === 'checkbox') {
      return nodes.filter(function (node) { return node.checked; }).map(function (node) { return node.value; });
    }
    return valueOf(nodes[0]);
  }

  function snapshot(doc) {
    var sections = {}, questions = {};
    Array.from(doc.querySelectorAll('[data-feedback-section]')).forEach(function (node) {
      sections[node.dataset.feedbackSection] = valueOf(node);
    });
    Array.from(doc.querySelectorAll('[data-question] input, [data-question] textarea')).forEach(function (node) {
      var group = node.closest('[data-question]');
      var id = group && group.dataset.question;
      if (id) (questions[id] || (questions[id] = [])).push(node);
    });
    Object.keys(questions).forEach(function (id) { questions[id] = answerOf(questions[id]); });
    return { sections: sections, questions: questions };
  }

  function collectChanges(doc, initial) {
    var current = snapshot(doc), sections = [], answers = [];
    Object.keys(current.sections).forEach(function (id) {
      if (current.sections[id] !== initial.sections[id]) {
        var section = doc.querySelector('[data-feedback-section="' + id.replace(/"/g, '\\"') + '"]');
        sections.push({ id: id, title: section ? (section.dataset.feedbackTitle || '') : '', feedback: current.sections[id] });
      }
    });
    Object.keys(current.questions).forEach(function (id) {
      if (JSON.stringify(current.questions[id]) !== JSON.stringify(initial.questions[id])) {
        var group = doc.querySelector('[data-question="' + id.replace(/"/g, '\\"') + '"]');
        answers.push({ id: id, label: group ? (group.dataset.questionLabel || '') : '', value: current.questions[id] });
      }
    });
    return { sections: sections, answers: answers };
  }

  // submit-handler.js owns the envelope in the browser. The local branch only
  // exists so this file stays require-able for unit tests without a window.
  function envelope(kind, data, doc) {
    if (typeof window !== 'undefined' && window.artifactEnvelope) {
      return window.artifactEnvelope(kind, data, doc);
    }
    var root = doc.querySelector('[data-artifact]');
    return {
      skill: 'html-artifact',
      kind: (doc.body.dataset && doc.body.dataset.kind) || kind,
      artifact: (doc.body.dataset && doc.body.dataset.artifact) || (root && root.dataset.artifact) || doc.title,
      version: 1,
      data: data
    };
  }

  function payloadFor(doc, initial) {
    var changes = collectChanges(doc, initial);
    var general = doc.querySelector('[data-digest-general-feedback]');
    var generalFeedback = general ? valueOf(general) : '';
    if (!changes.sections.length && !changes.answers.length && !generalFeedback) return null;
    return envelope('digest', Object.assign(changes, generalFeedback ? { generalFeedback: generalFeedback } : {}), doc);
  }

  function initialize(doc, view) {
    var send = doc.querySelector('[data-digest-submit]');
    if (!send) return;
    var toast = doc.querySelector('[data-digest-status]');
    var initial = snapshot(doc);
    var general = doc.querySelector('[data-digest-general-feedback]');

    var toastTimer;
    function show(message, failed, persistent) {
      if (!toast) return;
      view.clearTimeout(toastTimer);
      toast.textContent = message;
      toast.hidden = false;
      toast.setAttribute('role', failed ? 'alert' : 'status');
      toast.dataset.delivery = failed ? 'failed' : (persistent ? 'delivered' : 'pending');
      if (!persistent) toastTimer = view.setTimeout(function () { toast.hidden = true; }, 3500);
    }

    send.addEventListener('click', function () {
      var payload = payloadFor(doc, initial);
      if (!payload) {
        show('Nothing changed.', false);
        return;
      }
      show('Copying feedback and sending…', false);
      view.submitToAgent(payload, {
        redactSecrets: true,
        clipboardFallback: false,
        onResult: function (message) {
          initial = snapshot(doc);
          if (general) general.value = '';
          show('Delivered to callback at ' + new Date().toLocaleTimeString() + '. Feedback also copied.', false, true);
        },
        onFailure: function () {
          show('Not delivered. Feedback was copied; paste it into the agent thread.', true, true);
        }
      });
    });
  }

  return { valueOf: valueOf, answerOf: answerOf, snapshot: snapshot, collectChanges: collectChanges, payloadFor: payloadFor, initialize: initialize };
});
