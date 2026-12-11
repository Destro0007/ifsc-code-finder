/* IFSC Code Finder: search, filters, copy, WhatsApp share and share-card image. No libraries. */
(function () {
  var BASE = (document.currentScript && document.currentScript.src || '').replace(/assets\/s\.js.*$/, '') || '/';
  var HOME = BASE.replace(/\/$/, '');
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  var toastEl;
  function toast(msg) {
    if (!toastEl) { toastEl = document.createElement('div'); toastEl.className = 'toast'; document.body.appendChild(toastEl); }
    toastEl.textContent = msg; toastEl.classList.add('on');
    clearTimeout(toast.t); toast.t = setTimeout(function () { toastEl.classList.remove('on'); }, 1800);
  }
  function copy(text, done) {
    function fallback() {
      var t = document.createElement('textarea'); t.value = text; t.style.position = 'fixed'; t.style.opacity = '0';
      document.body.appendChild(t); t.select(); try { document.execCommand('copy'); } catch (e) {} t.remove(); done();
    }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
  }
  function wa(text) { window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener'); }

  /* Site-wide share buttons */
  var SITE_MSG = 'Need a bank IFSC code? This free site has every Indian bank branch with IFSC, MICR and address. No app, no login 👉 ' + HOME + '/';
  $$('[data-share-site]').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.preventDefault();
      if (b.getAttribute('data-share-site') === 'native' && navigator.share) navigator.share({ title: 'IFSC Code Finder', text: SITE_MSG }).catch(function () {});
      else if (b.getAttribute('data-share-site') === 'copy') copy(HOME + '/', function () { toast('Link copied ✓'); });
      else wa(SITE_MSG);
    });
  });

  /* Search by IFSC (home and 404) */
  var form = $('#q');
  if (form) form.addEventListener('submit', function (e) {
    e.preventDefault();
    var c = $('#c').value.replace(/\s+/g, '').toUpperCase(), m = $('#m');
    if (!/^[A-Z]{4}0[A-Z0-9]{6}$/.test(c)) { m.textContent = 'IFSC has 11 characters, like SBIN0000691 (5th is always 0)'; return; }
    m.textContent = 'Searching…';
    fetch(BASE + 'idx/' + c.slice(0, 4) + '.json').then(function (r) { return r.json(); }).then(function (j) {
      if (j[c]) location.href = BASE + j[c] + '#' + c; else m.textContent = 'No branch found for ' + c;
    }).catch(function () { m.textContent = 'No bank found with code ' + c.slice(0, 4); });
  });

  /* Live filter boxes: <input class="find" data-for="#list"> filters <li> or .br items */
  $$('input.find').forEach(function (inp) {
    var box = $(inp.getAttribute('data-for')); if (!box) return;
    var items = $$('li, .br', box), heads = $$('.state', box);
    inp.addEventListener('input', function () {
      var q = inp.value.trim().toLowerCase();
      items.forEach(function (it) { it.classList.toggle('hide', q && it.textContent.toLowerCase().indexOf(q) < 0); });
      heads.forEach(function (h) {
        var ul = h.nextElementSibling; if (!ul) return;
        var none = !$$('li:not(.hide)', ul).length, fold = h.parentElement.tagName === 'DETAILS' ? h.parentElement : null;
        if (fold) { fold.classList.toggle('hide', none); fold.open = !!q && !none; }
        else { h.classList.toggle('hide', none); ul.classList.toggle('hide', none); }
      });
    });
  });

  /* Branch cards: copy, WhatsApp, share card */
  var h1 = $('h1[data-bank]'), BANK = h1 ? h1.getAttribute('data-bank') : '';
  function info(card) {
    var g = function (s) { var e = $(s, card); return e ? e.textContent.trim() : ''; };
    return { bank: BANK, branch: g('h3'), ifsc: card.id, micr: g('.micr-v'), addr: g('.addr'), place: g('.place'),
             url: location.href.split('#')[0] + '#' + card.id };
  }
  function msg(d) {
    return '🏦 *' + d.bank + '*\n📍 ' + d.branch + (d.place ? ', ' + d.place : '') + '\n\n*IFSC:* ' + d.ifsc +
      (d.micr && d.micr !== '-' ? '\n*MICR:* ' + d.micr : '') + '\n*Address:* ' + d.addr +
      '\n\nFind any bank IFSC free 👉 ' + d.url;
  }
  var ACT = '<div class="act"><button class="c" type="button">📋 Copy IFSC</button>' +
    '<button class="w" type="button">WhatsApp</button><button class="k" type="button">🖼️ Share card</button></div>';
  $$('.br').forEach(function (card) { card.insertAdjacentHTML('beforeend', ACT); });
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.act button'); if (!b) return;
    var d = info(b.closest('.br'));
    if (b.classList.contains('c')) copy(d.ifsc, function () { toast('Copied ' + d.ifsc + ' ✓'); });
    else if (b.classList.contains('w')) wa(msg(d));
    else shareCard(d);
  });

  /* Share card: a cheque-style image drawn on canvas, shared as a file where supported */
  function wrap(ctx, text, x, y, max, lh, lines) {
    var words = text.split(/\s+/), line = '', n = 0;
    for (var i = 0; i < words.length; i++) {
      var test = line ? line + ' ' + words[i] : words[i];
      if (ctx.measureText(test).width > max && line) {
        if (++n === lines) { ctx.fillText(line + '…', x, y); return; }
        ctx.fillText(line, x, y); y += lh; line = words[i];
      } else line = test;
    }
    ctx.fillText(line, x, y);
  }
  function fit(ctx, text, size, weight, family, max) {
    do { ctx.font = weight + ' ' + size + 'px ' + family; size -= 2; } while (ctx.measureText(text).width > max && size > 18);
  }
  function shareCard(d) {
    var W = 1200, H = 675, cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    var x = cv.getContext('2d'), serif = 'Georgia, "Noto Serif", serif', mono = '"Roboto Mono", "Droid Sans Mono", monospace', sans = 'system-ui, Roboto, sans-serif';
    x.fillStyle = '#fffdf7'; x.fillRect(0, 0, W, H);
    // guilloche security pattern
    x.lineWidth = 1;
    for (var k = 0; k < 18; k++) {
      x.strokeStyle = 'rgba(15,42,74,' + (k % 2 ? .05 : .08) + ')'; x.beginPath();
      for (var px = 0; px <= W; px += 6) { var py = 140 + k * 26 + Math.sin(px / 60 + k) * 14 + Math.sin(px / 23) * 4; px ? x.lineTo(px, py) : x.moveTo(px, py); }
      x.stroke();
    }
    x.save(); x.translate(1010, 470); x.strokeStyle = 'rgba(200,150,46,.35)';
    for (var r = 0; r < 24; r++) { x.rotate(Math.PI / 24); x.beginPath(); x.ellipse(0, 0, 170, 64, 0, 0, Math.PI * 2); x.stroke(); }
    x.restore();
    x.fillStyle = '#0f2a4a'; x.fillRect(0, 0, W, 110); x.fillStyle = '#c8962e'; x.fillRect(0, 110, W, 8); x.fillRect(0, H - 14, W, 14);
    x.fillStyle = '#c8962e'; x.font = 'bold 24px ' + sans; x.textAlign = 'right'; x.fillText('IFSC FINDER', W - 60, 68); x.textAlign = 'left';
    x.fillStyle = '#fff'; fit(x, d.bank, 46, 'bold', serif, W - 330); x.fillText(d.bank, 60, 72);
    x.fillStyle = '#5d6b7c'; x.font = 'bold 22px ' + sans; x.fillText('BRANCH', 60, 175);
    x.fillStyle = '#0f2a4a'; fit(x, d.branch, 40, 'bold', serif, W - 120); x.fillText(d.branch, 60, 222);
    x.fillStyle = '#5d6b7c'; x.font = 'bold 22px ' + sans; x.fillText('IFSC CODE', 60, 290);
    x.font = 'bold 84px ' + mono; x.fillStyle = '#f3e3b8'; x.fillRect(56, 345, x.measureText(d.ifsc).width + 10, 22);
    x.fillStyle = '#0f2a4a'; x.fillText(d.ifsc, 60, 365);
    if (d.micr && d.micr !== '-') { x.fillStyle = '#5d6b7c'; x.font = 'bold 22px ' + sans; x.fillText('MICR', 60, 425); x.fillStyle = '#0f2a4a'; x.font = 'bold 34px ' + mono; x.fillText(d.micr, 140, 427); }
    x.fillStyle = '#33475e'; x.font = '26px ' + sans; wrap(x, d.addr, 60, 480, 820, 36, 3);
    x.fillStyle = '#1f7a4d'; x.font = 'bold 26px ' + sans; x.fillText('Free IFSC lookup for every Indian bank  ·  ' + HOME.replace(/^https?:\/\//, ''), 60, H - 40);
    cv.toBlob(function (blob) {
      var name = d.ifsc + '-ifsc.png', file;
      try { file = new File([blob], name, { type: 'image/png' }); } catch (e) {}
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file], text: msg(d) }).catch(function () {});
      } else {
        var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
        document.body.appendChild(a); a.click(); a.remove(); toast('Card saved. Share it from your gallery');
      }
    }, 'image/png');
  }
})();
