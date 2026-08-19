// Subrat HTML-artifact submit handler.
//
// Inline this file inside a <script> block in every editable artifact and
// wire the single Submit control to submitToClaude(payload).
//
// Exposed on window:
//   submitToAgent(payload, options)  primary export
//   submitToClaude(payload, options) alias, kept for familiarity
//   copyToClipboard(text, options)   use for ANY clipboard write in an artifact
//   artifactEnvelope(kind, data)     build the documented payload envelope
//
// Delivery modes, in order:
//   1. receiver — the generating agent injected window.__SUBRAT_SUBMIT_URL__
//      before writing the file; the payload is POSTed there and lands in the
//      session as a notification.
//   2. clipboard — no URL, or the POST failed. The payload is copied and the
//      user pastes it back. Modern clipboard API first, execCommand second,
//      and a non-blocking pre-selected textarea banner as the last resort.
//
// Payload envelope:
//   { skill, kind, artifact, data, version: 1 }

(function () {
  'use strict';

  var SECRET_PATTERNS = [
    ['private-key', /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----/g],
    ['aws-key-id', /\bAKIA[0-9A-Z]{16}\b/g],
    ['github-token', /\bgh[opsur]_[A-Za-z0-9]{20,}\b/g],
    ['slack-token', /\bxox[abprse]-[A-Za-z0-9-]{10,}\b/g],
    ['openai-key', /\bsk-[A-Za-z0-9_-]{20,}\b/g],
    ['google-key', /\bAIza[0-9A-Za-z_-]{30,}\b/g],
    ['jwt', /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b/g],
    ['url-userinfo', /\b[a-z][a-z0-9+.-]*:\/\/[^\s/:@"']+:[^\s/@"']+@/gi]
  ];

  function redactKnownSecrets(json) {
    var count = 0;
    SECRET_PATTERNS.forEach(function (pair) {
      json = json.replace(pair[1], function (match) {
        count += 1;
        if (pair[0] === 'url-userinfo') return '{{REDACTED:url-userinfo}}';
        return '{{REDACTED:' + pair[0] + ':…' + match.slice(-4) + '}}';
      });
    });
    return { json: json, count: count };
  }

  function submitToAgent(payload, options) {
    options = options || {};
    var json = JSON.stringify(payload, null, 2);
    var note = '';

    if (options.redactSecrets) {
      var redacted = redactKnownSecrets(json);
      if (redacted.count > 0) {
        json = redacted.json;
        note = ' (' + redacted.count + ' secret-looking value'
          + (redacted.count === 1 ? '' : 's') + ' redacted)';
      }
    }

    var url = options.url || window.__SUBRAT_SUBMIT_URL__;
    if (!url) return clipboardSubmit(json, options, note);

    // Start clipboard access in the click gesture, before the callback can fail.
    // ponytail: one shared copy path; split only if artifacts need distinct payloads.
    var copied = copyToClipboard(json, { onResult: function () {} });

    var controller = typeof AbortController === 'function' ? new AbortController() : null;
    var timer = setTimeout(function () {
      if (controller) controller.abort();
    }, options.timeoutMs || 8000);
    var request = fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: json,
      signal: controller ? controller.signal : undefined
    });
    if (!controller) {
      request = Promise.race([
        request,
        new Promise(function (_, reject) {
          setTimeout(function () { reject(new Error('Submit timed out')); }, options.timeoutMs || 8000);
        })
      ]);
    }
    return request.then(function (response) {
      return copied.then(function (copyResult) {
        if (!response.ok) return submitFailure(json, options, note, copyResult);
        var message = (options.receiverMessage || 'Sent to the agent.') + note;
        if (copyResult === 'copied') message += ' Payload copied.';
        notify(options, message);
        return 'receiver';
      });
    }).catch(function () {
      return copied.then(function (copyResult) {
        return submitFailure(json, options, note, copyResult);
      });
    }).then(function (result) {
      clearTimeout(timer);
      return result;
    });
  }

  function submitFailure(json, options, note, copyResult) {
    if (options.clipboardFallback !== false) {
      if (copyResult === 'copied') {
        notify(options, (options.clipboardMessage || 'Copied — paste it back into the agent thread.') + note);
        return Promise.resolve('clipboard');
      }
      return clipboardSubmit(json, options, note);
    }
    var message = (options.failureMessage || 'Send failed. Copy feedback and paste it into the agent thread.')
      + (note || '');
    if (typeof options.onFailure === 'function') options.onFailure(message, json);
    else notify(options, message);
    return Promise.resolve('failed');
  }

  function clipboardSubmit(json, options, note) {
    var message = (options.clipboardMessage
      || 'Copied — paste it back into the agent thread.') + (note || '');
    var merged = {};
    Object.keys(options).forEach(function (key) { merged[key] = options[key]; });
    merged.message = message;
    merged.returnTag = 'clipboard';
    return copyToClipboard(json, merged);
  }

  function copyToClipboard(text, options) {
    options = options || {};
    var message = options.message || 'Copied to clipboard.';
    return tryAsyncClipboard(text).then(function (ok) {
      if (!ok) ok = copyViaExecCommand(text);
      if (ok) {
        notify(options, message);
        return options.returnTag || 'copied';
      }
      showManualFallback(text);
      return 'manual';
    });
  }

  function tryAsyncClipboard(text) {
    try {
      return navigator.clipboard.writeText(text).then(function () {
        return true;
      }, function () {
        return false;
      });
    } catch (error) {
      return Promise.resolve(false);
    }
  }

  function copyViaExecCommand(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('aria-hidden', 'true');
    area.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;opacity:0';
    document.body.appendChild(area);
    area.focus();
    area.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (error) { ok = false; }
    area.remove();
    return ok;
  }

  function notify(options, message) {
    if (typeof options.onResult === 'function') {
      options.onResult(message);
      return;
    }
    var toast = document.createElement('div');
    toast.textContent = message;
    toast.setAttribute('role', 'status');
    toast.style.cssText = 'position:fixed;bottom:16px;left:50%;transform:translateX(-50%);'
      + 'background:#14181d;color:#fff;padding:10px 14px;border-radius:8px;'
      + 'font:14px system-ui,sans-serif;z-index:99999;box-shadow:0 4px 14px rgba(0,0,0,.25)';
    document.body.appendChild(toast);
    setTimeout(function () { toast.remove(); }, 3500);
  }

  // Last resort only: both clipboard paths failed. Never a modal; the page
  // stays usable while the user copies manually.
  function showManualFallback(json) {
    var wrap = document.createElement('div');
    wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', 'Manual copy required');
    wrap.style.cssText = 'position:fixed;left:50%;bottom:12px;transform:translateX(-50%);'
      + 'width:min(720px,calc(100% - 24px));background:#14181d;color:#fff;border-radius:10px;'
      + 'padding:10px 12px;box-shadow:0 6px 24px rgba(0,0,0,.3);z-index:99999;'
      + 'font:13px system-ui,sans-serif;display:grid;grid-template-columns:1fr auto;'
      + 'column-gap:8px;align-items:start';

    var main = document.createElement('div');
    var line = document.createElement('div');
    line.textContent = 'Automatic copy is unavailable here. Select the text below, copy it, and paste it back.';
    line.style.marginBottom = '6px';
    main.appendChild(line);

    var area = document.createElement('textarea');
    area.value = json;
    area.readOnly = true;
    area.spellcheck = false;
    area.style.cssText = 'width:100%;min-height:60px;max-height:160px;resize:vertical;'
      + 'padding:6px 8px;font:12px ui-monospace,monospace;background:#fff;color:#111;'
      + 'border:none;border-radius:6px;outline:none;box-sizing:border-box';
    main.appendChild(area);

    var close = document.createElement('button');
    close.type = 'button';
    close.textContent = '×';
    close.setAttribute('aria-label', 'Dismiss');
    close.style.cssText = 'background:transparent;border:none;color:#fff;font-size:18px;'
      + 'cursor:pointer;line-height:1;padding:2px 4px;align-self:start';
    close.addEventListener('click', function () { wrap.remove(); });

    wrap.appendChild(main);
    wrap.appendChild(close);
    document.body.appendChild(wrap);
    setTimeout(function () { area.focus(); area.select(); }, 0);
  }

  // One place builds the envelope. Both collectors used to assemble it
  // independently, which is how the inspect collector drifted to reporting
  // kind 'digest' and the document title instead of the generated path.
  function artifactEnvelope(kind, data, doc) {
    doc = doc || document;
    var root = doc.querySelector('[data-artifact]');
    return {
      skill: 'html-artifact',
      kind: (doc.body && doc.body.dataset && doc.body.dataset.kind) || kind,
      artifact: (doc.body && doc.body.dataset && doc.body.dataset.artifact)
        || (root && root.dataset.artifact)
        || doc.title,
      version: 1,
      data: data
    };
  }

  window.submitToAgent = submitToAgent;
  window.submitToClaude = submitToAgent;
  window.copyToClipboard = copyToClipboard;
  window.artifactEnvelope = artifactEnvelope;
})();
