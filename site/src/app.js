/* image-to-editable-pptx project page — theme toggle, motion pause, copy buttons,
   segmented usage / OS pickers, reveal on scroll, scroll progress, nav spy. */
(function () {
  'use strict';
  var root = document.documentElement;

  /* ---------- theme: auto -> light -> dark ---------- */
  var THEME_KEY = 'i2e-theme';
  var themeBtn = document.getElementById('themeBtn');
  var THEME_LABEL = { auto: '主题：自动', light: '主题：浅色', dark: '主题：深色' };
  var THEME_ORDER = ['auto', 'light', 'dark'];
  var theme = 'auto';
  try { theme = localStorage.getItem(THEME_KEY) || 'auto'; } catch (e) { theme = 'auto'; }
  if (THEME_ORDER.indexOf(theme) < 0) theme = 'auto';

  function applyTheme(next) {
    theme = next;
    if (theme === 'auto') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', theme);
    document.querySelectorAll('picture[data-art] source').forEach(function (source) {
      source.media = theme === 'auto' ? '(prefers-color-scheme: dark)' : (theme === 'dark' ? 'all' : 'not all');
    });
    if (themeBtn) {
      themeBtn.textContent = THEME_LABEL[theme];
      themeBtn.setAttribute('aria-label', THEME_LABEL[theme] + '，点击切换');
    }
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* storage blocked */ }
  }
  applyTheme(theme);
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      applyTheme(THEME_ORDER[(THEME_ORDER.indexOf(theme) + 1) % THEME_ORDER.length]);
    });
  }

  /* ---------- motion pause ---------- */
  var motionBtn = document.getElementById('motionBtn');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function setMotion(paused) {
    root.classList.toggle('motion-paused', paused);
    if (motionBtn) {
      motionBtn.textContent = paused ? '动效：关' : '动效：开';
      motionBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
    }
  }
  setMotion(!!reduce);
  if (motionBtn) {
    motionBtn.addEventListener('click', function () {
      setMotion(!root.classList.contains('motion-paused'));
    });
  }

  /* ---------- copy buttons ---------- */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); resolve(); } catch (err) { reject(err); }
      document.body.removeChild(ta);
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll('.copy[data-copy]'), function (btn) {
    var idle = btn.textContent;
    btn.addEventListener('click', function () {
      copyText(btn.getAttribute('data-copy')).then(function () {
        btn.textContent = '已复制';
      }).catch(function () {
        btn.textContent = '请手动复制';
      }).then(function () {
        setTimeout(function () { btn.textContent = idle; }, 1600);
      });
    });
  });

  /* ---------- segmented pickers: usage modes (all visible without JS) and OS tabs ---------- */
  ['usage', 'os'].forEach(function (group) {
    var btns = document.querySelectorAll('.seg-btn[data-seg="' + group + '"]');
    var rootPanel = document.querySelector('[data-panel="' + group + '"]');
    if (!btns.length || !rootPanel) return;
    var items = Array.prototype.slice.call(rootPanel.children);
    function select(value) {
      Array.prototype.forEach.call(btns, function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-value') === value ? 'true' : 'false');
      });
      items.forEach(function (p) {
        var v = p.getAttribute('data-usage') || p.getAttribute('data-os');
        if (v === value) p.removeAttribute('hidden');
        else p.setAttribute('hidden', '');
      });
    }
    Array.prototype.forEach.call(btns, function (b) {
      b.addEventListener('click', function () { select(b.getAttribute('data-value')); });
    });
    select(btns[0].getAttribute('data-value'));
  });

  /* ---------- reveal on scroll ---------- */
  var reveal = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.classList.add('in');
          io.unobserve(en.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
    Array.prototype.forEach.call(reveal, function (el) { io.observe(el); });
  } else {
    Array.prototype.forEach.call(reveal, function (el) { el.classList.add('in'); });
  }

  /* ---------- scroll progress + nav spy ---------- */
  var progress = document.getElementById('progress');
  var navLinks = document.querySelectorAll('.nav a');
  var sections = [];
  Array.prototype.forEach.call(navLinks, function (a) {
    var id = a.getAttribute('href').slice(1);
    var sec = document.getElementById(id);
    if (sec) sections.push({ id: id, el: sec, link: a });
  });
  function onScroll() {
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    var y = window.scrollY || doc.scrollTop || 0;
    if (progress) progress.style.width = (max > 0 ? Math.min(100, (y / max) * 100) : 0) + '%';
    var current = null;
    var mark = y + 120;
    for (var i = 0; i < sections.length; i++) {
      if (sections[i].el.offsetTop <= mark) current = sections[i].id;
    }
    for (var j = 0; j < sections.length; j++) {
      if (sections[j].id === current) sections[j].link.classList.add('active');
      else sections[j].link.classList.remove('active');
    }
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  onScroll();
})();
