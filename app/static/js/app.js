/* 鸟哥的无限游戏 · 全局交互（原生 JS，无依赖） */
(function () {
  'use strict';

  // ---------- 明暗主题切换（像素风） ----------
  var themeBtns = [document.getElementById('theme-toggle'), document.getElementById('theme-toggle-mobile')].filter(Boolean);
  function applyTheme(t, flashBtn) {
    document.documentElement.setAttribute('data-theme', t);
    try { localStorage.setItem('birdgame:v1:theme', t); } catch (e) {}
    if (flashBtn) {
      flashBtn.classList.remove('flash');
      void flashBtn.offsetWidth; // 触发重排以重放动画
      flashBtn.classList.add('flash');
      setTimeout(function () { flashBtn.classList.remove('flash'); }, 340);
    }
    var label = t === 'dark' ? '已切换到深色夜空主题' : '已切换到浅色纸上主题';
    if (window.toast) toast(label, 'success');
  }
  themeBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var cur = document.documentElement.getAttribute('data-theme') || 'light';
      applyTheme(cur === 'light' ? 'dark' : 'light', btn);
    });
  });
  // 首屏标记：让主题切换带过渡，但首屏渲染不闪烁
  requestAnimationFrame(function () { document.documentElement.classList.add('theme-ready'); });

  // ---------- Toast ----------
  window.toast = function (message, type) {
    var wrap = document.getElementById('toast-wrap');
    if (!wrap) return;
    var el = document.createElement('div');
    el.className = 'toast ' + (type || 'success');
    var icon = type === 'error'
      ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg>'
      : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6L9 17l-5-5"/></svg>';
    var span = document.createElement('span');
    span.textContent = message;
    el.innerHTML = icon;
    el.appendChild(span);
    wrap.appendChild(el);
    while (wrap.children.length > 3) wrap.removeChild(wrap.firstChild);
    setTimeout(function () {
      el.style.opacity = '0';
      el.style.transform = 'translateY(8px)';
      setTimeout(function () { el.remove(); }, 200);
    }, 3000);
  };

  // ---------- Header 滚动增强 ----------
  var header = document.getElementById('header');
  function onScroll() { if (header) header.classList.toggle('scrolled', window.scrollY > 8); }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // ---------- 用户下拉 ----------
  var trigger = document.getElementById('user-trigger');
  var dropdown = document.getElementById('user-dropdown');
  if (trigger && dropdown) {
    function closeDrop() { dropdown.classList.remove('open'); trigger.setAttribute('aria-expanded', 'false'); }
    trigger.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = dropdown.classList.toggle('open');
      trigger.setAttribute('aria-expanded', String(open));
      if (open) document.addEventListener('keydown', dropEsc);
    });
    function dropEsc(e) { if (e.key === 'Escape') { closeDrop(); document.removeEventListener('keydown', dropEsc); } }
    document.addEventListener('click', function (e) {
      if (!dropdown.contains(e.target) && e.target !== trigger) closeDrop();
    });
  }

  // ---------- 移动抽屉（焦点管理 + ESC） ----------
  var menuToggle = document.getElementById('menu-toggle');
  var drawer = document.getElementById('drawer');
  var overlay = document.getElementById('drawer-overlay');
  var drawerClose = document.getElementById('drawer-close');
  var lastFocus = null;
  function openDrawer() {
    if (!drawer) return;
    lastFocus = document.activeElement;
    drawer.classList.add('open'); overlay.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    menuToggle.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
    setTimeout(function () { if (drawerClose) drawerClose.focus(); }, 60);
    document.addEventListener('keydown', drawerKey);
  }
  function closeDrawer() {
    if (!drawer) return;
    drawer.classList.remove('open'); overlay.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    menuToggle.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
    document.removeEventListener('keydown', drawerKey);
    if (lastFocus) lastFocus.focus();
  }
  function drawerKey(e) {
    if (e.key === 'Escape') { closeDrawer(); return; }
    if (e.key === 'Tab' && drawer) {
      var f = drawer.querySelectorAll('a,button,[tabindex]:not([tabindex="-1"])');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }
  if (menuToggle) menuToggle.addEventListener('click', openDrawer);
  if (overlay) overlay.addEventListener('click', closeDrawer);
  if (drawerClose) drawerClose.addEventListener('click', closeDrawer);
  document.querySelectorAll('#drawer nav a').forEach(function (a) { a.addEventListener('click', closeDrawer); });

  // ---------- 登录弹层（含动作补完） ----------
  var authModal = document.getElementById('auth-modal');
  var authForm = document.getElementById('auth-modal-form');
  var authError = document.getElementById('auth-modal-error') || document.getElementById('am-error');
  var pendingAction = null;

  window.openAuth = function (action) {
    pendingAction = action || null;
    if (authModal) {
      authModal.classList.add('open');
      document.body.style.overflow = 'hidden';
      setTimeout(function () { var i = document.getElementById('am-email'); if (i) i.focus(); }, 60);
      document.addEventListener('keydown', authKey);
    } else {
      window.location.href = '/login';
    }
  };
  function closeAuth() {
    if (!authModal) return;
    authModal.classList.remove('open');
    document.body.style.overflow = '';
    document.removeEventListener('keydown', authKey);
    pendingAction = null;
  }
  function authKey(e) { if (e.key === 'Escape') closeAuth(); }
  var authCancel = document.getElementById('auth-modal-cancel');
  if (authCancel) authCancel.addEventListener('click', closeAuth);
  if (authModal) authModal.addEventListener('click', function (e) { if (e.target === authModal) closeAuth(); });

  if (authForm) {
    authForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var email = document.getElementById('am-email').value.trim();
      var code = document.getElementById('am-code').value.trim();
      if (authError) authError.hidden = true;
      var btn = authForm.querySelector('button[type=submit]');
      btn.disabled = true; btn.textContent = '登录中…';
      fetch('/login', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email, code: code })
      }).then(function (r) { return r.json().then(function (d) { return { status: r.status, data: d }; }); })
        .then(function (res) {
          if (!res.data.ok) {
            var msg = res.data.errors ? (res.data.errors.email || res.data.errors.code) : '登录失败';
            if (authError) { authError.textContent = msg; authError.hidden = false; }
            btn.disabled = false; btn.textContent = '登录 / 注册';
            return;
          }
          toast(res.data.isNew ? '账号已创建，欢迎加入' : '欢迎回来，' + res.data.nickname, 'success');
          var action = pendingAction;
          closeAuth();
          if (action) {
            action();
          } else {
            setTimeout(function () { window.location.reload(); }, 400);
          }
        })
        .catch(function () {
          if (authError) { authError.textContent = '网络异常，请稍后重试'; authError.hidden = false; }
          btn.disabled = false; btn.textContent = '登录 / 注册';
        });
    });
  }

  // ---------- 需要登录的动作封装 ----------
  window.requireLogin = function (action, redirectPath) {
    if (window.IS_LOGIN) { if (action) action(); return; }
    if (action) openAuth(action);
    else window.location.href = '/login?redirect=' + encodeURIComponent(redirectPath || location.pathname + location.search);
  };

  // ---------- 收藏按钮 ----------
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-favorite]');
    if (!btn) return;
    e.preventDefault();
    var type = btn.getAttribute('data-favorite');
    var id = btn.getAttribute('data-id');
    function doFav() {
      fetch('/api/favorite', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: type, id: id })
      }).then(function (r) { return r.json(); }).then(function (d) {
        if (d.ok) {
          var saved = d.saved;
          btn.setAttribute('aria-pressed', String(saved));
          btn.classList.toggle('active', saved);
          toast(saved ? '已加入收藏' : '已取消收藏', 'success');
        }
      });
    }
    window.requireLogin(doFav, location.pathname + location.search);
  });

  // ---------- 复制按钮 ----------
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { var ok = document.execCommand('copy'); document.body.removeChild(ta); ok ? resolve() : reject(); }
      catch (err) { document.body.removeChild(ta); reject(err); }
    });
  }
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-copy]');
    if (!btn) return;
    var text = btn.getAttribute('data-copy');
    if (!text) {
      var target = document.getElementById(btn.getAttribute('data-copy-target'));
      text = target ? (target.value !== undefined ? target.value : target.textContent) : '';
    }
    copyText(text || '').then(function () {
      var old = btn.innerHTML;
      btn.classList.add('done');
      btn.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6L9 17l-5-5"/></svg> 已复制';
      toast('已复制', 'success');
      setTimeout(function () { btn.innerHTML = old; btn.classList.remove('done'); }, 1800);
    }).catch(function () { toast('复制失败，请手动选择', 'error'); });
  });

  // ---------- Tabs 键盘左右键 ----------
  document.querySelectorAll('[role=tablist]').forEach(function (list) {
    var tabs = Array.prototype.slice.call(list.querySelectorAll('[role=tab]'));
    tabs.forEach(function (tab, i) {
      tab.addEventListener('keydown', function (e) {
        var idx = -1;
        if (e.key === 'ArrowRight') idx = (i + 1) % tabs.length;
        if (e.key === 'ArrowLeft') { e.preventDefault(); idx = (i - 1 + tabs.length) % tabs.length; }
        if (idx >= 0) { e.preventDefault(); tabs[idx].focus(); tabs[idx].click(); }
      });
    });
  });
})();
