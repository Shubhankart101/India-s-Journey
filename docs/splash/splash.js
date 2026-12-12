// Opening screen shared by the React/static site and the Django pages: a waving national flag while the
// national anthem plays. The page opens only after the anthem has ended (shown once per browser session).
(function () {
  'use strict';
  var KEY = 'ij-anthem-played';
  var script = document.currentScript;
  var audioUrl = script && script.src ? new URL('anthem.oga', script.src).href : '/splash/anthem.oga';

  // Automated browsers (e2e tests) cannot sit through the anthem.
  if (navigator.webdriver) return;
  try { if (sessionStorage.getItem(KEY)) return; } catch (e) { /* storage blocked: still show it */ }

  var spokes = '';
  for (var i = 0; i < 24; i++) {
    spokes += '<line x1="0" y1="-11" x2="0" y2="-1.8" transform="rotate(' + (i * 15) + ')"/>';
  }
  var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var wave = reduced ? '' :
    '<animate attributeName="baseFrequency" dur="6s" values="0.008 0.03;0.012 0.045;0.008 0.03" repeatCount="indefinite"/>';

  var css = '' +
    '#ij-anthem{position:fixed;inset:0;z-index:2147483000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:24px;text-align:center;color:#1d1d1f;' +
    'background:radial-gradient(circle at 50% 30%,#fff 0,#fdf6ec 55%,#f1e4cf 100%);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;transition:opacity .8s ease}' +
    '#ij-anthem.done{opacity:0;pointer-events:none}' +
    '#ij-anthem .ij-flagwrap{display:flex;align-items:flex-start;filter:drop-shadow(0 14px 18px rgba(0,0,0,.22))}' +
    '#ij-anthem .ij-pole{width:10px;height:min(48vh,360px);border-radius:6px;background:linear-gradient(90deg,#8a6b3b,#e7c98c 45%,#7a5a2c);position:relative}' +
    '#ij-anthem .ij-pole:before{content:"";position:absolute;left:-2px;top:-8px;width:14px;height:14px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff2c2,#c9972d)}' +
    '#ij-anthem svg{display:block;width:min(70vw,480px);height:auto;margin-top:6px}' +
    '#ij-anthem h1{margin:0;font-size:clamp(1.5rem,4vw,2.3rem);letter-spacing:.02em}' +
    '#ij-anthem p{margin:0;max-width:34em;color:#555;font-size:1rem}' +
    '#ij-anthem .ij-title{font-size:1.1rem;color:#8a4b00;font-weight:600}' +
    '#ij-anthem button{font:inherit;font-weight:600;padding:12px 26px;border-radius:999px;border:0;cursor:pointer;color:#fff;background:linear-gradient(90deg,#ff9933,#e4571b);box-shadow:0 6px 16px rgba(228,87,27,.35)}' +
    '#ij-anthem button[hidden]{display:none}' +
    '#ij-anthem button:focus-visible{outline:3px solid #138808;outline-offset:3px}' +
    '#ij-anthem .ij-bar{width:min(70vw,360px);height:5px;border-radius:5px;background:rgba(0,0,0,.12);overflow:hidden}' +
    '#ij-anthem .ij-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff9933,#fff 50%,#138808);box-shadow:0 0 0 1px rgba(0,0,0,.08)}' +
    'html.ij-anthem-lock,html.ij-anthem-lock body{overflow:hidden!important}';

  var markup = '' +
    '<div class="ij-flagwrap" aria-hidden="true"><div class="ij-pole"></div>' +
    '<svg viewBox="0 0 300 200" role="img" aria-label="National flag of India">' +
    '<defs><filter id="ij-wave" x="-5%" y="-10%" width="110%" height="120%">' +
    '<feTurbulence type="fractalNoise" baseFrequency="0.01 0.035" numOctaves="1" seed="3" result="n">' + wave + '</feTurbulence>' +
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="' + (reduced ? 0 : 16) + '" xChannelSelector="R" yChannelSelector="G"/></filter></defs>' +
    '<g filter="url(#ij-wave)"><rect width="300" height="67" fill="#FF9933"/><rect y="67" width="300" height="66" fill="#fff"/><rect y="133" width="300" height="67" fill="#138808"/>' +
    '<g transform="translate(150 100)" fill="none" stroke="#000080" stroke-width="1.4"><circle r="12.5" stroke-width="1.8"/>' + spokes + '</g></g></svg></div>' +
    '<h1>Jana Gana Mana</h1>' +
    '<p class="ij-title">India\'s Journey</p>' +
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

  function open() {
    if (finished) return;
    finished = true;
    try { sessionStorage.setItem(KEY, '1'); } catch (e) { /* ignore */ }
    overlay.classList.add('done');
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
    if (audio.duration) bar.style.width = Math.min(100, (audio.currentTime / audio.duration) * 100) + '%';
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
