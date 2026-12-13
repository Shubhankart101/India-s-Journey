// Opening screen shared by the React/static site and the Django pages: a waving national flag while the
// national anthem plays. The page opens only after the anthem has ended (shown once per browser session).
(function () {
  'use strict';
  var KEY = 'ij-anthem-played';
  var script = document.currentScript;
  var audioUrl = script && script.src ? new URL('anthem.ogg', script.src).href : '/splash/anthem.ogg';

  // Automated browsers (e2e tests) cannot sit through the anthem.
  if (navigator.webdriver) return;
  // Shown on every fresh visit; skipped only if it already played in the last 20 minutes (e.g. returning from sign-in).
  try { if (Date.now() - Number(localStorage.getItem(KEY) || 0) < 20 * 60 * 1000) return; } catch (e) { /* storage blocked: still show it */ }

  var flagUrl = script && script.src ? new URL('../flag/india-flag.gif', script.src).href : '/flag/india-flag.gif';

  var css = '' +
    '#ij-anthem{position:fixed;inset:0;z-index:2147483000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:24px;text-align:center;color:#1d1d1f;' +
    'background:radial-gradient(circle at 50% 30%,#fff 0,#fdf6ec 55%,#f1e4cf 100%);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;transition:opacity .8s ease}' +
    '#ij-anthem.done{opacity:0;pointer-events:none}' +
    '#ij-anthem .ij-flagwrap{display:flex;align-items:flex-start;filter:drop-shadow(0 14px 18px rgba(0,0,0,.22))}' +
    '#ij-anthem .ij-pole{width:10px;height:min(48vh,360px);border-radius:6px;background:linear-gradient(90deg,#8a6b3b,#e7c98c 45%,#7a5a2c);position:relative}' +
    '#ij-anthem .ij-pole:before{content:"";position:absolute;left:-2px;top:-8px;width:14px;height:14px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff2c2,#c9972d)}' +
    '#ij-anthem img{display:block;width:min(70vw,480px);height:auto;margin-top:6px}' +
    '#ij-anthem h1{margin:0;font-size:clamp(1.5rem,4vw,2.3rem);letter-spacing:.02em}' +
    '#ij-anthem p{margin:0;max-width:34em;color:#555;font-size:1rem}' +
    '#ij-anthem .ij-title{font-size:1.1rem;color:#8a4b00;font-weight:600}' +
    '#ij-anthem button{font:inherit;font-weight:600;padding:12px 26px;border-radius:999px;border:0;cursor:pointer;color:#fff;background:linear-gradient(90deg,#ff9933,#e4571b);box-shadow:0 6px 16px rgba(228,87,27,.35)}' +
    '#ij-anthem button[hidden]{display:none}' +
    '#ij-anthem button:focus-visible{outline:3px solid #138808;outline-offset:3px}' +
    '#ij-anthem .ij-bar{width:min(70vw,360px);height:5px;border-radius:5px;background:rgba(0,0,0,.12);overflow:hidden}' +
    '#ij-anthem .ij-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff9933,#fff 50%,#138808);box-shadow:0 0 0 1px rgba(0,0,0,.08)}' +
    '#ij-anthem .ij-lyrics{position:relative;height:2.2em;width:min(90vw,30em);font-size:clamp(1.3rem,3.4vw,1.9rem);font-weight:600;color:#8a4b00}' +
    '#ij-anthem .ij-lyrics span{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:0;transform:translateY(8px);transition:opacity .3s,transform .3s}' +
    '#ij-anthem .ij-lyrics span.on{opacity:1;transform:none}' +
    '#ij-anthem:before{content:"";position:absolute;inset:0;background:radial-gradient(circle at 15% 90%,rgba(255,153,51,.22),transparent 40%),radial-gradient(circle at 85% 90%,rgba(19,136,8,.2),transparent 40%);pointer-events:none}' +
    '@media (prefers-reduced-motion:reduce){#ij-anthem .ij-lyrics span{transition:none}}' +
    'html.ij-anthem-lock,html.ij-anthem-lock body{overflow:hidden!important}';

  var markup = '' +
    '<div class="ij-flagwrap" aria-hidden="true"><div class="ij-pole"></div>' +
    '<img src="' + flagUrl + '" alt="National flag of India" width="283" height="203"></div>' +
    '<h1 lang="hi">जन गण मन</h1>' +
    '<p class="ij-sub">Jana Gana Mana · National Anthem of India</p>' +
    '<p class="ij-title">India\'s Journey</p>' +
    '<div class="ij-lyrics" lang="hi" aria-hidden="true"><span>जन गण मन अधिनायक जय हे</span><span>भारत भाग्य विधाता</span><span>पंजाब सिन्ध गुजरात मराठा</span><span>द्राविड़ उत्कल बंग</span><span>विन्ध्य हिमाचल यमुना गंगा</span><span>उच्छल जलधि तरंग</span><span>तव शुभ नामे जागे</span><span>तव शुभ आशिष मांगे</span><span>गाहे तव जय गाथा</span><span>जन गण मंगल दायक जय हे</span><span>भारत भाग्य विधाता</span><span>जय हे, जय हे, जय हे</span><span>जय जय जय जय हे</span></div>' +
    '<p class="ij-msg" role="status" aria-live="polite">The site opens when the national anthem ends.</p>' +
    '<button type="button" hidden>Begin with the national anthem</button>' +
    '<div class="ij-bar" aria-hidden="true"><i></i></div>';

  var style = document.createElement('style');
  style.textContent = css;
  var overlay = document.createElement('div');
  overlay.id = 'ij-anthem';
  overlay.setAttribute('role', 'dialog');
  overlay.setAttribute('aria-modal', 'true');
  overlay.setAttribute('aria-label', 'National anthem of India');
  overlay.innerHTML = markup;
  document.head.appendChild(style);
  document.documentElement.classList.add('ij-anthem-lock');

  var audio = new Audio(audioUrl);
  audio.preload = 'auto';
  var button = overlay.querySelector('button');
  var msg = overlay.querySelector('.ij-msg');
  var bar = overlay.querySelector('.ij-bar i');
  var finished = false;
  var lines = overlay.querySelectorAll('.ij-lyrics span');

  function open() {
    if (finished) return;
    finished = true;
    try { localStorage.setItem(KEY, String(Date.now())); } catch (e) { /* ignore */ }
    overlay.classList.add('done');
    window.__ijAnthemDone = true;
    try { window.dispatchEvent(new Event('ij-anthem-done')); } catch (e) { /* ignore */ }
    document.documentElement.classList.remove('ij-anthem-lock');
    setTimeout(function () { overlay.remove(); style.remove(); }, 900);
  }

  function start() {
    var promise = audio.play();
    if (promise && promise.then) {
      promise.then(function () {
        button.hidden = true;
        msg.textContent = 'Please stand for the national anthem.';
      }, function (err) {
        // Browsers block sound until the visitor interacts, so ask for one tap.
        if (err && err.name === 'NotAllowedError') {
          button.hidden = false;
          msg.textContent = 'Tap to hear the national anthem; the site opens when it ends.';
          button.focus();
        } else open();
      });
    }
  }

  audio.addEventListener('timeupdate', function () {
    if (!audio.duration) return;
    var ratio = Math.min(1, audio.currentTime / audio.duration);
    bar.style.width = (ratio * 100) + '%';
    for (var i = 0; i < lines.length; i++) lines[i].classList.toggle('on', i === Math.min(lines.length - 1, Math.floor(ratio * lines.length)));
  });
  audio.addEventListener('ended', open);
  // If the recording cannot load or play, never lock the visitor out of the site.
  audio.addEventListener('error', open);
  button.addEventListener('click', start);

  function mount() {
    document.body.appendChild(overlay);
    start();
  }
  if (document.body) mount();
  else document.addEventListener('DOMContentLoaded', mount);
})();
