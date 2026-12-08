{
 const T = __T__;
 let PHONE = '__PHONE__';
 const SVC = __SVC__;
 const $ = id => document.getElementById(id);
 const waLink = text => 'https://wa.me/' + PHONE + '?text=' + encodeURIComponent(text);
 const L = T[document.documentElement.dataset.lang] ? document.documentElement.dataset.lang : 'ru';
 const ROOT = document.documentElement.dataset.root || '';
 const ITEM = document.documentElement.dataset.item || '';
 let SRV = false;
 try { localStorage.setItem('lang', L); } catch (e) {}

 document.querySelectorAll('.yr').forEach(e => { e.textContent = new Date().getFullYear(); });

 const burger = document.querySelector('.burger');
 if (burger) burger.addEventListener('click', () => {
  const open = $('links').classList.toggle('open');
  burger.setAttribute('aria-expanded', open);
  document.body.classList.toggle('menu', open);
 });
 const closeMenu = () => { if (!$('links').classList.contains('open')) return; $('links').classList.remove('open'); burger.setAttribute('aria-expanded', false); document.body.classList.remove('menu'); };
 if (burger) {
  $('links').addEventListener('click', e => { if (e.target.closest('a')) closeMenu(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu(); });
  matchMedia('(min-width: 1261px)').addEventListener('change', e => { if (e.matches) closeMenu(); });
 }

 const filt = document.querySelector('.filt');
 if (filt) filt.addEventListener('click', ev => {
  const b = ev.target.closest('button'); if (!b) return;
  filt.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('.work').forEach(w => { w.hidden = b.dataset.f !== 'all' && w.dataset.k !== b.dataset.f; });
 });

 const NEWS_SAMPLE = __NEWS__;
 let NEWS = null;
 const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const pick = o => (o && (o[L] || o.ru)) || '';
 const fmtDate = d => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d || ''); return m ? m[3] + '.' + m[2] + '.' + m[1] : ''; };
 const imgOk = p => /^uploads\/[a-f0-9]{20}\.(webp|jpg)$/.test(p || '');
 const excerpt = s => { s = String(s).replace(/\s+/g, ' ').trim(); return s.length > 150 ? s.slice(0, 150).replace(/\s\S*$/, '') + '…' : s; };
 const nimg = n => imgOk(n.image) ? '<div class="nimg"><img src="' + ROOT + n.image + '" alt="" loading="lazy" decoding="async"></div>' : '<div class="nimg empty"></div>';
 const card = n => '<a class="ncard" href="' + (SRV ? 'news/' + n.id : 'news.html#n-' + n.id) + '">' + nimg(n) + '<div class="nbody"><time>' + fmtDate(n.date) + '</time><h3>' + esc(pick(n.title)) + '</h3><p>' + esc(excerpt(pick(n.text))) + '</p><span class="go">' + esc(T[L].read) + '</span></div></a>';
 function renderNews() {
  if (!NEWS) return;
  const t = T[L], empty = '<p class="lead">' + esc(t.noNews) + '</p>';
  const latest = $('newsLatest');
  if (latest) latest.innerHTML = NEWS.length ? NEWS.slice(0, 3).map(card).join('') : empty;
  const list = $('newsList'), view = $('newsView');
  if (!list) return;
  const m = /^n-(\d+)$/.exec(location.hash.slice(1));
  const item = m && NEWS.find(n => n.id === Number(m[1]));
  if (item) {
   const paras = pick(item.text).split(/\n\s*\n/).filter(Boolean).map(p => '<p>' + esc(p).replace(/\n/g, '<br>') + '</p>').join('');
   view.innerHTML = '<article class="art"><a class="backl" href="news.html#all">← ' + esc(t.back) + '</a><br><time>' + fmtDate(item.date) + '</time><h2>' + esc(pick(item.title)) + '</h2>' + (imgOk(item.image) ? nimg(item) : '') + paras + '</article>';
   view.hidden = false; list.hidden = true;
  } else {
   list.innerHTML = NEWS.length ? NEWS.map(card).join('') : empty;
   view.hidden = true; list.hidden = false;
  }
 }
 const load = type => fetch(ROOT + 'content.php?type=' + type, {cache: 'no-store'})
  .then(r => { if (!r.ok || !(r.headers.get('content-type') || '').includes('json')) throw 0; return r.json(); })
  .then(d => { if (!Array.isArray(d)) throw 0; return d.filter(n => Number.isInteger(n.id)); });
 const hideEx = el => { const ex = el.closest('.wrap') && el.closest('.wrap').querySelector('.ex'); if (ex) ex.hidden = true; };
 if (!ITEM && ($('newsLatest') || $('newsList'))) {
  load('news').then(d => { NEWS = d; SRV = true; const el = $('newsLatest') || $('newsList'); hideEx(el); }, () => { NEWS = NEWS_SAMPLE; }).then(renderNews);
  addEventListener('hashchange', () => { renderNews(); scrollTo(0, 0); });
 }
 let WORKS = null;
 const svcName = k => T[L]['s_' + k] || '';

 const picOk = imgOk;
 const wPhotos = w => { const a = (w.photos || []).filter(picOk); if (picOk(w.image) && !a.includes(w.image)) a.unshift(w.image); return a; };
 const IC_PH = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-8 8"/></svg>';
 function renderWorks() {
  if (!WORKS) return;
  const has = WORKS.length > 0;
  document.querySelectorAll('.wempty').forEach(x => { x.hidden = has; });
  document.querySelectorAll('.filt').forEach(x => { x.hidden = !has; });
  document.querySelectorAll('[data-dyn=works]').forEach(box => {
   let list = WORKS;
   if (box.dataset.svc) list = list.filter(w => w.svc === box.dataset.svc);
   if (box.dataset.limit) list = list.slice(0, Number(box.dataset.limit));
   const wb = box.closest('.wband'); if (wb) wb.hidden = !list.length;
   if (!list.length) return;
   box.innerHTML = list.map(w => { const ph = wPhotos(w); return '<figure class="work" data-k="' + esc(w.svc) + '"><a class="wlink" href="works/' + w.id + '">' +
    (ph.length ? '<div class="ph img"><img src="' + ROOT + ph[0] + '" alt="" loading="lazy" decoding="async" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"><em>' + fmtDate(w.date).slice(-4) + '</em><span class="wcnt">' + IC_PH + ph.length + '</span></div>' : '<div class="ph"><em>' + fmtDate(w.date).slice(-4) + '</em></div>') +
    '<figcaption><h3>' + esc(pick(w.title)) + '</h3><span>' + esc(svcName(w.svc)) + '</span>' + (pick(w.text) ? '<p class="wtxt">' + esc(excerpt(pick(w.text))) + '</p>' : '') + '</figcaption></a></figure>'; }).join('');
   hideEx(box);
  });
  const on = document.querySelector('.filt .on');
  if (on) on.click();
 }
 if (document.querySelector('[data-dyn=works]')) load('works').then(d => { WORKS = d; }, () => { WORKS = []; }).then(() => { renderWorks(); showAlbum(); });
 function showAlbum() {
  const band = $('albumBand'), box = $('album'); if (!band || !WORKS || ITEM) return;
  const m = /^p-(\d+)$/.exec(location.hash.slice(1)), w = m && WORKS.find(x => x.id === Number(m[1]));
  document.querySelectorAll('.hidealb').forEach(b => { b.hidden = !!w; });
  band.hidden = !w;
  if (!w) return;
  const t = T[L], ph = wPhotos(w);
  const paras = pick(w.text).split(/\n\s*\n/).filter(Boolean).map(p => '<p>' + esc(p).replace(/\n/g, '<br>') + '</p>').join('');
  box.innerHTML = '<a class="backl" href="#all">← ' + esc(t.aBack) + '</a><div class="ahead"><h2>' + esc(pick(w.title)) + '</h2><div class="ameta">' + esc(svcName(w.svc)) + ' · ' + fmtDate(w.date) + (ph.length ? ' · ' + ph.length + ' ' + esc(t.aPh) : '') + '</div>' + paras + '</div>' +
   '<div class="agrid' + (ph.length === 1 ? ' one' : '') + '">' + ph.map((p, i) => '<button class="aph" type="button" data-n="' + i + '"><img src="' + ROOT + p + '" alt="' + esc(pick(w.title)) + ' — ' + (i + 1) + '" loading="lazy" decoding="async"></button>').join('') + '</div>';
  box.querySelectorAll('.aph').forEach(b => b.addEventListener('click', () => viewer(ph.map(p => ROOT + p), Number(b.dataset.n), pick(w.title))));
  scrollTo(0, band.offsetTop - 70);
 }
 addEventListener('hashchange', () => { if ($('albumBand')) showAlbum(); });
 if (ITEM && $('album')) $('album').querySelectorAll('.aph').forEach((b, _, all) => b.addEventListener('click', () => viewer([...all].map(x => x.querySelector('img').src), Number(b.dataset.n), b.querySelector('img').alt.replace(/ — \d+$/, ''))));
 let PB = null;
 function viewer(list, i, alt) {
  if (!PB) {
   const t = T[L], sv = d => '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + d + '"/></svg>';
   PB = document.createElement('dialog'); PB.id = 'pbox';
   PB.innerHTML = '<div class="pimg"><img alt=""></div><div class="pc"></div>' +
    '<button class="pp" type="button" aria-label="' + esc(t.aPrev) + '">' + sv('M15 5l-7 7 7 7') + '</button>' +
    '<button class="pn" type="button" aria-label="' + esc(t.aNext) + '">' + sv('M9 5l7 7-7 7') + '</button>' +
    '<button class="px" type="button" aria-label="' + esc(t.vClose) + '">' + sv('M6 6l12 12M18 6 6 18') + '</button>';
   document.body.appendChild(PB);
   const go = d => { PB._i = (PB._i + d + PB._l.length) % PB._l.length; draw(); };
   PB.querySelector('.pp').onclick = () => go(-1); PB.querySelector('.pn').onclick = () => go(1); PB.querySelector('.px').onclick = () => PB.close();
   PB.addEventListener('click', e => { if (e.target === PB || e.target.classList.contains('pimg')) PB.close(); });
   PB.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') go(-1); if (e.key === 'ArrowRight') go(1); });
   let x0 = null;
   PB.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, {passive: true});
   PB.addEventListener('touchend', e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) go(dx < 0 ? 1 : -1); x0 = null; });
   PB.addEventListener('close', () => { document.body.style.overflow = ''; });
  }
  const draw = () => { const img = PB.querySelector('img'); img.src = PB._l[PB._i]; img.alt = PB._a + ' — ' + (PB._i + 1); PB.querySelector('.pc').textContent = PB._l.length > 1 ? (PB._i + 1) + ' / ' + PB._l.length : '';
   PB.querySelectorAll('.pp,.pn').forEach(b => { b.hidden = PB._l.length < 2; }); };
  PB._l = list; PB._i = i; PB._a = alt; draw();
  document.body.style.overflow = 'hidden'; PB.showModal();
 }
 let REVIEWS = null;
 function renderReviews() {
  const box = $('reviews'); if (!box) return;
  $('rvBtn').href = waLink(T[L].rvHello);
  if (!REVIEWS || !REVIEWS.length) { box.innerHTML = ''; $('rvEmpty').hidden = false; return; }
  $('rvEmpty').hidden = true;
  box.innerHTML = REVIEWS.map(r => '<figure class="rev"><blockquote>' + esc(pick(r.text)).replace(/\n/g, '<br>') + '</blockquote><figcaption>' + esc(r.author) + '<span>' + fmtDate(r.date) + '</span></figcaption></figure>').join('');
 }
 if ($('reviews')) load('reviews').then(d => { REVIEWS = d; }, () => { REVIEWS = []; }).then(renderReviews);

 // настройки сайта из админки: телефоны, адрес, цифры, карта, Метрика, капча
 let YM = 0;
 const goal = g => { try { if (YM && window.ym) ym(YM, 'reachGoal', g); } catch (e) {} };
 document.addEventListener('click', e => {
  const a = e.target.closest('a'); if (!a) return;
  if (a.classList.contains('js-wa') || a.href.startsWith('https://wa.me/')) goal('whatsapp');
  else if (a.href.startsWith('tel:')) goal('call');
 });
 const telLinks = ph => ph.map(p => '<a href="tel:' + esc(String(p.tel).replace(/[^\d+]/g, '')) + '">' + esc(p.view) + '</a>');
 function applySettings(s) {
  (Array.isArray(s.hide) ? s.hide : []).forEach(k => document.querySelectorAll('[data-sec="' + String(k).replace(/[^a-z]/g, '') + '"]').forEach(e => e.classList.add('off')));
  const pk = v => v && typeof v === 'object' ? (v[L] || v.ru || '') : String(v || '');
  if (s.req) {
   document.querySelectorAll('[data-r]').forEach(e => { const v = pk(s.req[e.dataset.r]); e.textContent = v; const dt = e.previousElementSibling; e.hidden = !v; if (dt) dt.hidden = !v; });
   document.querySelectorAll('.reqbox').forEach(b => { b.hidden = ![...b.querySelectorAll('[data-r]')].some(e => e.textContent.trim()); });
  }
  if (s.email) { document.querySelectorAll('.js-email').forEach(e => { e.textContent = s.email; e.href = 'mailto:' + s.email; }); document.querySelectorAll('.js-emrow').forEach(e => { e.hidden = false; }); }
  if (s.texts && typeof s.texts === 'object') Object.keys(s.texts).forEach(k => { const v = s.texts[k] && s.texts[k][L]; if (!v || !/^[\w]+$/.test(k)) return; if (T[L]) T[L][k] = v; document.querySelectorAll('[data-i="' + k + '"]').forEach(e => { e.textContent = v; }); });
  const hr = s.hours && (s.hours[L] || s.hours.ru); if (hr) document.querySelectorAll('[data-i=hours]').forEach(e => { e.textContent = hr; });
  const wa = String(s.wa || '').replace(/\D/g, '');
  if (wa.length >= 10 && wa.length <= 15) {
   PHONE = wa;
   const view = '+' + wa.replace(/^(\d)(\d{3})(\d{3})(\d{2})(\d{2})$/, '$1 $2 $3 $4 $5');
   document.querySelectorAll('.js-phone').forEach(e => { e.textContent = view; });
   document.querySelectorAll('a.js-tel').forEach(e => { e.href = 'tel:+' + wa; });
   render();
  }
  if (Array.isArray(s.phones) && s.phones.length) {
   const links = telLinks(s.phones);
   document.querySelectorAll('.phones, .mphones').forEach(el => { el.innerHTML = links.join(''); });
   document.querySelectorAll('.js-calls').forEach(el => { el.innerHTML = links.join('<br>'); });
  }
  const addr = s.address && (s.address[L] || s.address.ru);
  if (addr) {
   document.querySelectorAll('[data-i="addr"]').forEach(el => { el.textContent = addr; });
   const g = $('gis'); if (g) g.href = 'https://2gis.ru/search/' + encodeURIComponent(s.address.ru || addr);
  }
  if (Array.isArray(s.stats)) document.querySelectorAll('[data-st]').forEach(el => {
   const v = Number(s.stats[Number(el.dataset.st)]); if (!Number.isFinite(v)) return;
   el.dataset.c = v; el.textContent = v + (el.dataset.s || '');
  });
  const m = $('ymap');
  if (m && s.map && String(s.map.lat).trim() !== '' && String(s.map.lon).trim() !== '' && Number.isFinite(+s.map.lat) && Number.isFinite(+s.map.lon)) {
   const w = m.closest('.mapw'); if (w) w.hidden = false;
   const ll = (+s.map.lon) + '%2C' + (+s.map.lat);
   const src = 'https://yandex.ru/map-widget/v1/?ll=' + ll + '&z=16&pt=' + ll + '%2Cpm2blm';
   if (m.getAttribute('src') !== src) m.setAttribute('src', src);
  }
  if (/^\d{5,12}$/.test(s.metrika || '')) {
   YM = Number(s.metrika);
   window.ym = window.ym || function () { (window.ym.a = window.ym.a || []).push(arguments); };
   window.ym.l = Date.now();
   const sc = document.createElement('script'); sc.async = true; sc.src = 'https://mc.yandex.ru/metrika/tag.js'; document.head.appendChild(sc);
   ym(YM, 'init', {clickmap: true, trackLinks: true, accurateTrackBounce: true});
  }
  if (s.turnstile && $('tsBox')) {
   window.onTs = () => { try { turnstile.render('#tsBox', {sitekey: s.turnstile, language: L}); } catch (e) {} };
   const sc = document.createElement('script'); sc.async = true; sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?onload=onTs&render=explicit'; document.head.appendChild(sc);
  }
 }
 fetch(ROOT + 'content.php?type=settings', {cache: 'no-store'})
  .then(r => { if (!r.ok || !(r.headers.get('content-type') || '').includes('json')) throw 0; return r.json(); })
  .then(s => { if (s && typeof s === 'object') applySettings(s); }, () => {});

 // документы
 const docBox = document.querySelector('[data-dyn=docs]');
 if (docBox) load('docs').then(d => {
  if (!d.length) return;
  document.querySelectorAll('.dempty').forEach(x => { x.hidden = true; });
  const ok = p => /^uploads\/[a-f0-9]{20}\.(webp|jpg|pdf)$/.test(p || '');
  docBox.innerHTML = d.filter(x => ok(x.file)).map(x => {
   const pdf = x.file.endsWith('.pdf');
   const pic = pdf ? '<svg viewBox="0 0 24 24"><path d="M6 2h9l5 5v15H6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M15 2v5h5M9 13h8M9 17h6" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>' : '<img src="' + ROOT + x.file + '" alt="" loading="lazy">';
   return '<div class="doc"><div class="dico" aria-hidden="true">' + pic + '</div><h3>' + esc(pick(x.title)) + '</h3><span>' + fmtDate(x.date) + (pdf ? ' · PDF' : '') + '</span><a class="dlink" href="' + ROOT + x.file + '" target="_blank" rel="noopener">' + esc(T[L].docOpen) + '</a></div>';
  }).join('');
  hideEx(docBox);
 }, () => {});


 const cBox = document.querySelector('[data-dyn=clients]');
 if (cBox) load('clients').then(d => {
  d = d.filter(c => imgOk(c.image) || pick(c.title)); if (!d.length) return;
  cBox.innerHTML = d.map(c => '<div class="logo-c">' + (imgOk(c.image) ? '<img src="' + ROOT + c.image + '" alt="' + esc(pick(c.title)) + '" loading="lazy">' : '') + '<span>' + esc(pick(c.title)) + '</span></div>').join('');
  const b = cBox.closest('.wband'); if (b) b.hidden = false;
 }, () => {});
 // форма обратной связи
 const lf = $('leadForm');
 if (lf) {
  const t0 = Date.now(), msg = $('fmsg'), btn = lf.querySelector('button[type=submit]');
  const say = (text, ok) => { msg.textContent = text; msg.className = 'fmsg ' + (ok ? 'ok' : 'err'); };
  lf.addEventListener('submit', e => {
   e.preventDefault();
   const t = T[L], ph = lf.phone.value.replace(/\D/g, '');
   lf.phone.classList.toggle('bad', ph.length < 10 || ph.length > 15);
   const nm = lf.name.value.trim(), em = lf.email.value.trim(), emOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em);
   lf.name.classList.toggle('bad', !nm); lf.email.classList.toggle('bad', !emOk);
   if (!nm) { say(t.fErrName); lf.name.focus(); return; }
   if (ph.length < 10 || ph.length > 15) { say(t.fErrPhone); lf.phone.focus(); return; }
   if (!emOk) { say(t.fErrEmail); lf.email.focus(); return; }
   if (!lf.consent.checked) { say(t.fErrConsent); lf.consent.focus(); return; }
   const fd = new FormData(lf); fd.append('ts', String(t0)); fd.append('lang', L);
   btn.disabled = true; btn.textContent = t.fSending; say('', true);
   fetch(ROOT + 'submit.php', {method: 'POST', body: fd})
    .then(r => r.json().then(j => [r.status, j]))
    .then(([st, j]) => {
     if (j && j.ok) { say(t.fOk, true); lf.reset(); goal('lead'); try { window.turnstile && turnstile.reset(); } catch (e) {} return; }
     const err = j && j.error;
     say(err === 'name' ? t.fErrName : err === 'email' ? t.fErrEmail : err === 'phone' ? t.fErrPhone : err === 'consent' ? t.fErrConsent : err === 'rate' ? t.fErrRate : err === 'captcha' ? t.fErrCaptcha : t.fErrNet);
    })
    .catch(() => say(t.fErrNet))
    .finally(() => { btn.disabled = false; btn.textContent = t.fSend; });
  });
 }

 // кнопка «Наверх»
 const up = $('totop');
 if (up) {
  up.hidden = false;
  const show = () => up.classList.toggle('on', scrollY > innerHeight * 0.8);
  addEventListener('scroll', show, {passive: true}); show();
  up.addEventListener('click', () => { scrollTo({top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); const f = document.querySelector('.logo'); if (f) f.focus({preventScroll: true}); });
 }

 // эффекты
 document.documentElement.classList.add('js');
 const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
 const hdr = document.querySelector('header');
 let lastY = scrollY;
 addEventListener('scroll', () => {
  const y = scrollY;
  hdr.classList.toggle('sc', y > 10);
  const menuOpen = document.body.classList.contains('menu');
  if (!menuOpen && !hdr.contains(document.activeElement) && y > lastY + 4 && y > 120) hdr.classList.add('hide');
  else if (y < lastY - 4 || y <= 120) hdr.classList.remove('hide');
  lastY = y;
 }, {passive: true});
 hdr.addEventListener('focusin', () => hdr.classList.remove('hide'));
 const rv = document.querySelectorAll('main .band:not(.hero):not(.phero) > .wrap');
 rv.forEach(el => el.classList.add('rv'));
 const countUp = el => {
  const end = Number(el.dataset.c), suf = el.dataset.s || '';
  if (calm) { el.textContent = end + suf; return; }
  const t0 = performance.now();
  const step = now => { const k = Math.min(1, (now - t0) / 1200); el.textContent = Math.round(Number(el.dataset.c) * (1 - (1 - k) ** 3)) + suf; if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
 };
 if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver(es => es.forEach(e => {
   if (!e.isIntersecting) return;
   e.target.classList.add('in');
   e.target.querySelectorAll('[data-c]').forEach(countUp);
   io.unobserve(e.target);
  }), {threshold: 0, rootMargin: '0px 0px -6% 0px'});
  rv.forEach(el => { const r = el.getBoundingClientRect(); if (r.top < innerHeight) el.classList.add('in'); else io.observe(el); });
  setTimeout(() => rv.forEach(el => el.classList.add('in')), 2500);
 } else rv.forEach(el => el.classList.add('in'));

 function render() {
  const t = T[L];
  document.querySelectorAll('.js-wa').forEach(a => { a.href = waLink(t.hello); a.target = '_blank'; a.rel = 'noopener'; });
  renderNews();
  renderWorks();
  renderReviews();
 }
 render();
}

(function () {
  const stage = document.querySelector('.vstage'); if (!stage) return;
  const R = document.documentElement.dataset.root || '';
  const box = stage.querySelector('.vplayer'), v = box.querySelector('video'), items = [...stage.querySelectorAll('.vitem')];
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let s = 0, c = 0, seen = false, user = false;
  const clips = n => items[n].dataset.clips.split(',');
  const src = (n, k) => R + 'assets/video/' + clips(n)[k];
  const play = () => { const p = v.play(); if (p) p.catch(() => box.classList.add('paused')); };
  const load = (n, k, go) => {
    s = n; c = k;
    items.forEach((b, x) => { b.classList.toggle('on', x === n); b.setAttribute('aria-current', x === n ? 'true' : 'false'); b.querySelector('.vbar i').style.width = '0'; });
    v.poster = src(n, k) + '.webp'; v.src = src(n, k) + '.mp4';
    if (go) play();
  };
  v.addEventListener('play', () => box.classList.remove('paused'));
  v.addEventListener('pause', () => box.classList.add('paused'));
  v.addEventListener('timeupdate', () => { if (!v.duration) return; const all = clips(s).length; items[s].querySelector('.vbar i').style.width = ((c + v.currentTime / v.duration) / all * 100) + '%'; });
  v.addEventListener('ended', () => { if (c + 1 < clips(s).length) load(s, c + 1, true); else load((s + 1) % items.length, 0, true); });
  items.forEach((b, n) => b.addEventListener('click', () => { user = true; load(n, 0, true); }));
  box.querySelector('.vplay').addEventListener('click', play);
  v.addEventListener('click', () => { v.paused ? play() : v.pause(); });
  load(0, 0, false); box.classList.add('paused');
  if (!still && 'IntersectionObserver' in window) {
    new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { if (!seen || user || !v.ended) play(); seen = true; } else v.pause(); }), { threshold: 0.45 }).observe(box);
  }
  const d = document.getElementById('vbox'); if (!d || !d.showModal) return;
  const dv = d.querySelector('video'), cnt = d.querySelector('.vcnt');
  let list = [], i = 0;
  const set = () => { dv.loop = list.length === 1; dv.poster = R + 'assets/video/' + list[i] + '.webp'; dv.src = R + 'assets/video/' + list[i] + '.mp4'; cnt.textContent = list.length > 1 ? (i + 1) + ' / ' + list.length : ''; const p = dv.play(); if (p) p.catch(() => {}); };
  dv.addEventListener('ended', () => { if (list.length > 1) { i = (i + 1) % list.length; set(); } });
  box.querySelector('.vfull').addEventListener('click', () => {
    v.pause(); list = clips(s); i = c;
    d.querySelector('h3').textContent = items[s].querySelector('.vt b').textContent;
    d.querySelector('p').textContent = items[s].querySelector('.vt span').textContent;
    d.showModal(); set();
  });
  d.querySelector('.vclose').addEventListener('click', () => d.close());
  d.addEventListener('click', e => { if (e.target === d) d.close(); });
  d.addEventListener('close', () => { dv.pause(); dv.removeAttribute('src'); dv.load(); });
})();
(function () {
  const cm = document.getElementById('cm'), btn = document.getElementById('cmb'), menu = document.getElementById('cmenu'); if (!cm) return;
  const set = o => { cm.classList.toggle('open', o); menu.hidden = !o; btn.setAttribute('aria-expanded', o); };
  btn.addEventListener('click', e => { e.stopPropagation(); set(menu.hidden); });
  document.querySelectorAll('.js-cm').forEach(b => b.addEventListener('click', e => { e.stopPropagation(); set(true); }));
  document.addEventListener('click', e => { if (!menu.hidden && !cm.contains(e.target)) set(false); });
  addEventListener('keydown', e => { if (e.key === 'Escape') set(false); });
  menu.addEventListener('click', e => { if (e.target.closest('a')) setTimeout(() => set(false), 50); });
})();
