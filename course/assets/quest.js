/* Robot Quest: progress, XP, badges, animations, loadout + wiring games.
   No dependencies. Progress is kept in localStorage under KEY. */
(function () {
  'use strict';
  var DATA = JSON.parse(document.getElementById('quest-data').textContent);
  var KEY = 'robotquest-v1';
  var PAGE = document.body.dataset.page;
  var REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var RANK_ICON = { 'Rookie': '🔧', 'Tinkerer': '🪛', 'Builder': '🛠️', 'Engineer': '⚙️', 'Roboticist': '🤖', 'ROS Master': '👑' };

  // ------------------------------------------------------------------ store
  var S = (function () {
    var s;
    try { s = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { s = {}; }
    ['m', 'started', 'badges', 'checks', 'games'].forEach(function (k) { s[k] = s[k] || {}; });
    return s;
  })();
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }

  var LEVEL = {}, MISSION = {};
  DATA.levels.forEach(function (l) {
    LEVEL[l.id] = l;
    l.missions.forEach(function (m) { MISSION[m.id] = { xp: m.xp, level: l.id }; });
  });

  function totalXP() {
    var t = 0;
    Object.keys(S.m).forEach(function (k) { if (S.m[k] && MISSION[k]) t += MISSION[k].xp; });
    return t;
  }
  function rankOf(xp) {
    var cur = DATA.ranks[0], next = null;
    DATA.ranks.forEach(function (r, i) { if (xp >= r[0]) { cur = r; next = DATA.ranks[i + 1] || null; } });
    return { at: cur[0], name: cur[1], next: next };
  }
  function levelDone(id) { return LEVEL[id].missions.every(function (m) { return S.m[m.id]; }); }
  function levelCount(id) { return LEVEL[id].missions.filter(function (m) { return S.m[m.id]; }).length; }
  function levelStatus(id) {
    var l = LEVEL[id], n = levelCount(id);
    if (n === l.missions.length) return 'done';
    if (n > 0) return 'prog';
    return l.prereq.every(levelDone) ? 'ready' : 'later';
  }

  // ------------------------------------------------------------------ effects
  var canvas, ctx, parts = [], running = false;
  var COLORS = ['#f97316', '#f59e0b', '#ec4899', '#8b5cf6', '#22c55e', '#0ea5e9', '#facc15', '#ef4444'];
  function confetti(x, y, n, power) {
    if (REDUCE) return;
    if (!canvas) {
      canvas = document.createElement('canvas'); canvas.id = 'fx-canvas'; document.body.appendChild(canvas);
      ctx = canvas.getContext('2d');
    }
    canvas.width = innerWidth; canvas.height = innerHeight;
    power = power || 9;
    for (var i = 0; i < (n || 80); i++) {
      var a = Math.random() * Math.PI * 2, v = power * (0.4 + Math.random());
      parts.push({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - power * 0.6, s: 5 + Math.random() * 6,
        c: COLORS[i % COLORS.length], r: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, life: 90 + Math.random() * 50,
        shape: Math.random() < 0.3 ? 'c' : 'r' });
    }
    if (!running) { running = true; requestAnimationFrame(tick); }
  }
  function tick() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    parts = parts.filter(function (p) { return p.life > 0 && p.y < canvas.height + 40; });
    parts.forEach(function (p) {
      p.vy += 0.28; p.vx *= 0.985; p.vy *= 0.985; p.x += p.vx; p.y += p.vy; p.r += p.vr; p.life--;
      ctx.save(); ctx.globalAlpha = Math.min(1, p.life / 30); ctx.translate(p.x, p.y); ctx.rotate(p.r); ctx.fillStyle = p.c;
      if (p.shape === 'c') { ctx.beginPath(); ctx.arc(0, 0, p.s / 2, 0, 6.28); ctx.fill(); }
      else ctx.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2);
      ctx.restore();
    });
    if (parts.length) requestAnimationFrame(tick); else { running = false; ctx.clearRect(0, 0, canvas.width, canvas.height); }
  }
  function confettiAt(el, n, power) {
    var r = el.getBoundingClientRect();
    confetti(r.left + r.width / 2, r.top + r.height / 2, n, power);
  }
  function bigConfetti() {
    confetti(innerWidth * 0.25, innerHeight * 0.7, 110, 13);
    setTimeout(function () { confetti(innerWidth * 0.75, innerHeight * 0.7, 110, 13); }, 180);
    setTimeout(function () { confetti(innerWidth * 0.5, innerHeight * 0.4, 90, 11); }, 380);
  }
  var toastWrap;
  function toast(msg, ms) {
    if (!toastWrap) { toastWrap = document.createElement('div'); toastWrap.className = 'toast-wrap'; toastWrap.setAttribute('aria-live', 'polite'); document.body.appendChild(toastWrap); }
    var t = document.createElement('div'); t.className = 'toast'; t.innerHTML = msg; toastWrap.appendChild(t);
    setTimeout(function () { t.classList.add('out'); setTimeout(function () { t.remove(); }, 400); }, ms || 2600);
  }
  function floatXP(el, text) {
    if (REDUCE) return;
    var r = el.getBoundingClientRect(), f = document.createElement('div');
    f.className = 'floatxp'; f.textContent = text;
    f.style.left = (r.left + r.width / 2) + 'px'; f.style.top = (r.top - 6) + 'px';
    document.body.appendChild(f); setTimeout(function () { f.remove(); }, 1400);
  }
  function overlay(inner, onClose) {
    var o = document.createElement('div'); o.className = 'overlay'; o.innerHTML = inner;
    document.body.appendChild(o);
    function close() { if (!o.parentNode) return; o.classList.add('out'); setTimeout(function () { o.remove(); if (onClose) onClose(); }, 340); }
    o.addEventListener('click', function (e) { if (e.target === o || e.target.closest('[data-close]')) close(); });
    document.addEventListener('keydown', function esc(e) { if (e.key === 'Escape') { close(); document.removeEventListener('keydown', esc); } });
    return { el: o, close: close };
  }

  // ------------------------------------------------------------------ HUD
  var lastRank = rankOf(totalXP()).name;
  function updateHUD(pulse) {
    var xp = totalXP(), rk = rankOf(xp);
    var pct = rk.next ? 100 * (xp - rk.at) / (rk.next[0] - rk.at) : 100;
    document.querySelectorAll('[data-xp]').forEach(function (e) { e.textContent = xp; });
    document.querySelectorAll('[data-rank]').forEach(function (e) { e.textContent = rk.name; });
    document.querySelectorAll('[data-rankicon]').forEach(function (e) { e.textContent = RANK_ICON[rk.name] || '🔧'; });
    document.querySelectorAll('[data-xpfill]').forEach(function (e) { e.style.width = pct + '%'; });
    document.querySelectorAll('[data-nextrank]').forEach(function (e) { e.textContent = rk.next ? (rk.next[0] - xp) + ' XP to ' + rk.next[1] : 'max rank reached'; });
    var nm = Object.keys(S.m).filter(function (k) { return S.m[k] && MISSION[k]; }).length;
    var nb = DATA.levels.filter(function (l) { return levelDone(l.id); }).length;
    setText('[data-stat-missions]', nm); setText('[data-stat-badges]', nb); setText('[data-stat-levels]', nb);
    if (pulse) { var p = document.querySelector('.player'); if (p) { p.classList.remove('pulse'); void p.offsetWidth; p.classList.add('pulse'); } }
    if (rk.name !== lastRank) {
      if (xp > 0 && DATA.ranks.findIndex(function (r) { return r[1] === rk.name; }) > DATA.ranks.findIndex(function (r) { return r[1] === lastRank; })) {
        toast((RANK_ICON[rk.name] || '') + ' Rank up! You are now a <b>' + rk.name + '</b>', 3500);
        bigConfetti();
      }
      lastRank = rk.name;
    }
  }
  function setText(sel, v) { document.querySelectorAll(sel).forEach(function (e) { e.textContent = v; }); }

  // ------------------------------------------------------------------ missions
  function nextLevelsOf(id) { return DATA.levels.filter(function (l) { return l.prereq.indexOf(id) >= 0; }); }
  function setMission(mid, on, el) {
    var before = levelDone(MISSION[mid].level);
    S.m[mid] = !!on; save();
    var box = document.querySelector('.mission[data-mid="' + mid + '"]');
    if (box) { box.checked = !!on; box.closest('li').classList.toggle('done', !!on); }
    refreshMissionCount();
    if (on) {
      var anchor = el || (box && box.closest('label')) || document.body;
      floatXP(anchor, '+' + MISSION[mid].xp + ' XP');
      confettiAt(anchor, 40, 7);
    }
    updateHUD(on);
    var lid = MISSION[mid].level, after = levelDone(lid);
    if (after && !before && !S.badges[lid]) { S.badges[lid] = true; save(); setTimeout(function () { showBadge(lid); }, 700); }
    if (!after) { S.badges[lid] = false; save(); }
  }
  function refreshMissionCount() {
    document.querySelectorAll('.missions').forEach(function (box) {
      var n = box.querySelectorAll('.mission:checked').length;
      var d = box.querySelector('[data-mdone]'); if (d) d.textContent = n;
    });
  }
  function showBadge(lid) {
    var l = LEVEL[lid], nx = nextLevelsOf(lid);
    var btns = nx.map(function (n) { return '<a class="primary" href="' + n.file + '">' + (n.optional ? 'Optional: ' : 'Next: ') + n.icon + ' ' + n.title + ' →</a>'; }).join('');
    overlay('<div class="modal" role="dialog" aria-label="Badge unlocked"><div class="m-tag">Level cleared · badge unlocked</div>'
      + '<div class="m-medal">' + l.badge[1] + '</div><h3>' + l.badge[0] + '</h3><p>You finished every mission in <b>' + l.title + '</b>. '
      + 'Rank: <b>' + rankOf(totalXP()).name + '</b> · ' + totalXP() + ' XP</p><div class="m-btns">' + btns
      + '<a href="index.html#map">🗺️ Map</a><button type="button" data-close>Keep reading</button></div></div>');
    bigConfetti();
  }
  window.Quest = { completeMission: function (mid, el) { if (!S.m[mid]) setMission(mid, true, el); }, toast: toast, confettiAt: confettiAt, bigConfetti: bigConfetti };

  document.querySelectorAll('.mission').forEach(function (b) {
    var mid = b.dataset.mid;
    b.checked = !!S.m[mid]; b.closest('li').classList.toggle('done', b.checked);
    b.addEventListener('change', function () { setMission(mid, b.checked, b.closest('label')); });
  });
  refreshMissionCount();

  // ------------------------------------------------------------------ level start animation
  var startBtn = document.querySelector('[data-start]');
  function launch() {
    var l = LEVEL[PAGE]; if (!l) return;
    S.started[PAGE] = true; save();
    if (startBtn) { startBtn.textContent = '↻ Replay intro'; startBtn.classList.add('started'); }
    var chip = document.querySelector('.lh-chip');
    if (REDUCE) { toast(l.icon + ' Mission started: <b>' + l.title + '</b>'); return; }
    var ov = overlay('<div class="launch"><span class="l-chip">' + (chip ? chip.textContent : 'Level') + '</span>'
      + '<div class="l-icon">' + l.icon + '</div><h2>' + l.title + '</h2><div class="l-count"><span>3</span></div>'
      + '<small>tap anywhere to skip</small></div>');
    var count = ov.el.querySelector('.l-count'), steps = ['2', '1', 'GO!'], i = 0;
    var timer = setInterval(function () {
      if (i >= steps.length) { clearInterval(timer); confetti(innerWidth / 2, innerHeight / 2, 120, 12); setTimeout(ov.close, 350); return; }
      count.innerHTML = '<span>' + steps[i++] + '</span>';
    }, 620);
    ov.el.addEventListener('click', function () { clearInterval(timer); ov.close(); });
  }
  if (startBtn) {
    if (S.started[PAGE]) { startBtn.textContent = '↻ Replay intro'; startBtn.classList.add('started'); }
    startBtn.addEventListener('click', launch);
    if (!S.started[PAGE]) setTimeout(launch, 450);
  }

  // ------------------------------------------------------------------ plain checklists (5-day plan)
  document.querySelectorAll('.checks input[type=checkbox]').forEach(function (b) {
    b.checked = !!S.checks[b.id];
    b.addEventListener('change', function () {
      S.checks[b.id] = b.checked; save();
      if (b.checked) confettiAt(b, 18, 5);
    });
  });

  // ------------------------------------------------------------------ on-page chips
  var onpage = document.querySelector('.onpage');
  if (onpage) {
    var n = 0;
    document.querySelectorAll('main section[id]').forEach(function (sec) {
      sec.querySelectorAll(':scope > h2, :scope > h3').forEach(function (h) {
        if (!h.id) h.id = (sec.id + '-' + h.textContent.toLowerCase().replace(/[^a-z0-9]+/g, '-')).replace(/-+$/, '');
        var a = document.createElement('a'); a.href = '#' + h.id; a.textContent = h.textContent.replace(/^\s+|\s+$/g, '');
        onpage.appendChild(a); n++;
      });
    });
    if (!n) onpage.remove();
  }

  // ------------------------------------------------------------------ codex filter
  document.querySelectorAll('[data-filter]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var f = btn.dataset.filter;
      document.querySelectorAll('[data-filter]').forEach(function (b) { b.classList.toggle('on', b === btn); });
      document.querySelectorAll('.comp[data-robots]').forEach(function (c) {
        c.classList.toggle('hidden', f !== 'all' && c.dataset.robots.split(' ').indexOf(f) < 0);
      });
    });
  });

  // ------------------------------------------------------------------ home page
  function renderHome() {
    document.querySelectorAll('.node[data-level]').forEach(function (nd) {
      var id = nd.dataset.level, st = levelStatus(id), l = LEVEL[id];
      nd.classList.remove('done', 'prog', 'ready', 'later'); nd.classList.add(st);
      nd.style.setProperty('--p', (100 * levelCount(id) / l.missions.length) + '%');
      nd.querySelector('.st').textContent = st === 'done' ? '★ cleared' : st === 'prog' ? levelCount(id) + '/' + l.missions.length : st === 'ready' ? '▶ ready' : '';
    });
    document.querySelectorAll('.edge[data-to]').forEach(function (e) { e.classList.toggle('lit', levelDone(e.dataset.to)); });
    document.querySelectorAll('.questlog li[data-level]').forEach(function (li) {
      var st = levelStatus(li.dataset.level);
      li.querySelector('.li-st').textContent = { done: '✅', prog: '◐', ready: '▶️', later: '🔒' }[st];
      li.style.opacity = st === 'later' ? 0.65 : 1;
    });
    document.querySelectorAll('.badge[data-badge]').forEach(function (b) { b.classList.toggle('got', levelDone(b.dataset.badge)); });
    var cont = document.querySelector('[data-continue]');
    if (cont && totalXP() > 0) {
      var nx = DATA.levels.filter(function (l) { var s = levelStatus(l.id); return !l.optional && (s === 'prog' || s === 'ready'); })[0];
      if (nx) { cont.href = nx.file; cont.textContent = '▶ Continue: ' + nx.icon + ' ' + nx.title; }
      else { cont.href = '#badges'; cont.textContent = '🏆 Quest complete!'; }
    }
    var rs = document.querySelector('[data-reset]');
    if (rs) rs.onclick = function () {
      if (confirm('Erase all missions, badges and game progress in this browser?')) { localStorage.removeItem(KEY); location.reload(); }
    };
  }
  if (PAGE === 'home') renderHome();

  // ------------------------------------------------------------------ helpers for games
  function h(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function seededOrder(arr, seed) {
    function hash(s) { var x = 0; for (var i = 0; i < s.length; i++) x = (x * 31 + s.charCodeAt(i)) | 0; return x; }
    return arr.slice().sort(function (a, b) { return hash(a.key + seed) - hash(b.key + seed); });
  }
  function fmt(ms) { var s = Math.round(ms / 1000); return Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2); }

  // ------------------------------------------------------------------ LOADOUT GAME
  function Loadout(root) {
    var d = JSON.parse(root.querySelector('script').textContent);
    var st = S.games[d.id] = S.games[d.id] || { loaded: [] };
    var need = d.parts.filter(function (p) { return p.slot; });
    root.innerHTML = '';
    var stage = h('div', 'lo-stage');
    stage.appendChild(h('div', 'lo-plate ' + d.chassis));
    stage.appendChild(h('div', 'lo-wheel top')); stage.appendChild(h('div', 'lo-wheel bot'));
    stage.appendChild(h('div', 'lo-caster'));
    stage.appendChild(h('div', 'lo-front', d.robot + ' · top view · front →'));
    var slots = {};
    d.slots.forEach(function (s) {
      var el = h('div', 'lo-slot', s.label);
      el.style.left = s.x + '%'; el.style.top = s.y + '%'; el.style.width = s.w + '%'; el.style.height = s.h + '%';
      stage.appendChild(el); slots[s.id] = el;
    });
    var bin = h('div', 'lo-bin');
    var head = h('h4', '', '<span>🧰 Parts bin</span><span class="lo-count"></span>');
    var grid = h('div', 'lo-parts'), msg = h('div', 'lo-msg', 'Tap a part to load it onto ' + d.robot + '.');
    var reset = h('button', 'wg-btn', '↺ Empty the chassis'); reset.type = 'button'; reset.style.marginTop = '8px';
    bin.appendChild(head); bin.appendChild(grid); bin.appendChild(msg); bin.appendChild(reset);
    root.appendChild(stage); root.appendChild(bin);
    var btns = {};
    seededOrder(d.parts, d.id).forEach(function (p) {
      var b = h('button', 'lo-part', (p.img ? '<img src="' + p.img + '" alt="">' : '<span class="ico">' + p.icon + '</span>') + '<span>' + p.name + '</span>');
      b.type = 'button'; b.title = p.name; btns[p.key] = b; grid.appendChild(b);
      b.addEventListener('click', function () { pick(p, b); });
    });
    function fill(p, animate) {
      var sl = slots[p.slot]; sl.innerHTML = (p.img ? '<img src="' + p.img + '" alt="">' : '<span class="ico">' + p.icon + '</span>');
      sl.classList.add('filled'); sl.title = p.name; btns[p.key].classList.add('used');
      if (animate) { sl.classList.remove('flash'); void sl.offsetWidth; sl.classList.add('flash'); }
    }
    function count() { head.querySelector('.lo-count').textContent = st.loaded.length + ' / ' + need.length + ' loaded'; }
    st.loaded.forEach(function (k) { var p = need.filter(function (q) { return q.key === k; })[0]; if (p) fill(p, false); });
    count();
    function pick(p, b) {
      if (!p.slot) {
        b.classList.remove('nope'); void b.offsetWidth; b.classList.add('nope');
        msg.className = 'lo-msg bad'; msg.innerHTML = '🔁 <b>Not for ' + d.robot + '.</b> ' + p.why;
        return;
      }
      if (st.loaded.indexOf(p.key) >= 0) return;
      st.loaded.push(p.key); save(); count();
      msg.className = 'lo-msg ok'; msg.innerHTML = '✅ <b>' + p.name + '</b>: ' + p.why;
      var target = slots[p.slot], from = b.getBoundingClientRect(), to = target.getBoundingClientRect();
      if (REDUCE) { fill(p, true); } else {
        var fly = p.img ? h('img', 'lo-fly') : h('div', 'lo-fly', p.icon);
        if (p.img) fly.src = p.img; else { fly.style.display = 'grid'; fly.style.placeItems = 'center'; fly.style.fontSize = '30px'; fly.style.background = '#fff'; }
        fly.style.left = from.left + 'px'; fly.style.top = from.top + 'px'; fly.style.width = from.width + 'px'; fly.style.height = from.height + 'px';
        document.body.appendChild(fly);
        b.classList.add('used');
        requestAnimationFrame(function () { requestAnimationFrame(function () {
          fly.style.left = to.left + 'px'; fly.style.top = to.top + 'px'; fly.style.width = to.width + 'px'; fly.style.height = to.height + 'px';
          fly.style.transform = 'rotate(360deg)';
        }); });
        setTimeout(function () { fly.remove(); fill(p, true); confettiAt(target, 24, 5); }, 720);
      }
      if (st.loaded.length === need.length) {
        setTimeout(function () {
          msg.className = 'lo-msg ok';
          msg.innerHTML = '🎉 <b>All ' + need.length + ' parts loaded!</b> ' + d.robot + ' is ready for wiring. <a href="#wiring">Go to the wiring game ↓</a>';
          Quest.completeMission(d.mission, stage);
          toast('🧩 ' + d.robot + ' loaded! Wiring game unlocked.');
        }, 800);
      }
    }
    reset.addEventListener('click', function () {
      st.loaded = []; save();
      Object.keys(slots).forEach(function (k) {
        var s = d.slots.filter(function (x) { return x.id === k; })[0];
        slots[k].className = 'lo-slot'; slots[k].innerHTML = s.label; slots[k].title = '';
      });
      Object.keys(btns).forEach(function (k) { btns[k].classList.remove('used'); });
      msg.className = 'lo-msg'; msg.textContent = 'Chassis emptied. Load it again!'; count();
    });
  }

  // ------------------------------------------------------------------ WIRING GAME
  var NORMAL = { left: [-1, 0], right: [1, 0], top: [0, -1], bottom: [0, 1] };
  function Wiring(root) {
    var d = JSON.parse(root.querySelector('script').textContent);
    var st = S.games[d.id] = S.games[d.id] || { done: [], mistakes: 0, best: null, mode: 'guided' };
    root._data = d;
    var compById = {}, pinInfo = {}, pinEls = {}, wires = [];
    d.comps.forEach(function (c) { compById[c.id] = c; c.pins.forEach(function (p) { pinInfo[c.id + '.' + p.id] = { comp: c, pin: p }; }); });
    function key(a, b) { return a < b ? a + '|' + b : b + '|' + a; }
    d.stages.forEach(function (s, si) { s.wires.forEach(function (w) { w.si = si; w.key = key(w.a, w.b); wires.push(w); }); });
    st.done = st.done.filter(function (k) { return wires.some(function (w) { return w.key === k; }); });
    function isDone(w) { return st.done.indexOf(w.key) >= 0; }
    function curStage() { for (var i = 0; i < d.stages.length; i++) if (d.stages[i].wires.some(function (w) { return !isDone(w); })) return i; return -1; }
    function nameOf(pid) { var i = pinInfo[pid]; return i.comp.name + ' <b>' + i.pin.label + '</b>'; }

    root.innerHTML = '';
    var bar = h('div', 'wg-bar'), stagesEl = h('div', 'wg-stages');
    var mGuided = h('button', 'wg-btn', '🧒 Guided'), mEng = h('button', 'wg-btn', '🎓 Engineer');
    var hintB = h('button', 'wg-btn', '💡 Hint'), resetB = h('button', 'wg-btn', '↺ Reset');
    [mGuided, mEng, hintB, resetB].forEach(function (b) { b.type = 'button'; });
    var hud = h('div', 'wg-hud');
    bar.appendChild(stagesEl); bar.appendChild(mGuided); bar.appendChild(mEng); bar.appendChild(hintB); bar.appendChild(resetB);
    var main = h('div', 'wg-main'), scroll = h('div', 'wg-scroll'), sizer = h('div', 'wg-sizer'), board = h('div', 'wg-board');
    board.style.width = d.w + 'px'; board.style.height = d.h + 'px'; board.style.transformOrigin = '0 0';
    var K = 1;
    function fit() {
      K = Math.max(0.62, Math.min(1, (scroll.clientWidth - 2) / d.w));
      board.style.transform = K < 1 ? 'scale(' + K + ')' : '';
      sizer.style.width = (d.w * K) + 'px'; sizer.style.height = (d.h * K) + 'px';
    }
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('width', d.w); svg.setAttribute('height', d.h);
    board.appendChild(svg); sizer.appendChild(board); scroll.appendChild(sizer);
    var tasks = h('div', 'wg-tasks'), msg = h('div', 'wg-msg', 'Tap a pin to start a wire.'), win = h('div');
    main.appendChild(tasks); main.appendChild(scroll);
    root.appendChild(bar); root.appendChild(hud); root.appendChild(main);

    d.comps.forEach(function (c) {
      var el = h('div', 'wg-comp'); el.style.left = c.x + 'px'; el.style.top = c.y + 'px'; el.style.width = c.w + 'px';
      var center = h('div', 'c', (c.img ? '<img src="' + c.img + '" alt="">' : '') + '<span>' + c.name + '</span>');
      center.style.background = c.color; el.appendChild(center);
      var boxes = { top: h('div', 'wg-pins t'), left: h('div', 'wg-pins l'), right: h('div', 'wg-pins r'), bottom: h('div', 'wg-pins b') };
      c.pins.forEach(function (p) {
        var pid = c.id + '.' + p.id, b = h('button', 'wg-pin', p.label);
        b.type = 'button'; b.title = c.name + ' · ' + p.label; b.dataset.pin = pid;
        pinEls[pid] = b; boxes[p.side].appendChild(b);
        b.addEventListener('click', function () { tap(pid); });
      });
      Object.keys(boxes).forEach(function (k) { if (boxes[k].children.length) el.appendChild(boxes[k]); });
      board.appendChild(el);
    });

    function anchor(pid) {
      var el = pinEls[pid], side = pinInfo[pid].pin.side, r = el.getBoundingClientRect(), br = board.getBoundingClientRect();
      var x = r.left - br.left + r.width / 2, y = r.top - br.top + r.height / 2;
      if (side === 'left') x = r.left - br.left; if (side === 'right') x = r.right - br.left;
      if (side === 'top') y = r.top - br.top; if (side === 'bottom') y = r.bottom - br.top;
      return { x: x / K, y: y / K, n: NORMAL[side] };
    }
    function pathD(a, b) {
      var p = anchor(a), q = anchor(b), dist = Math.hypot(q.x - p.x, q.y - p.y), c = Math.max(40, Math.min(170, dist * 0.42));
      return 'M' + p.x + ' ' + p.y + ' C' + (p.x + p.n[0] * c) + ' ' + (p.y + p.n[1] * c) + ' ' + (q.x + q.n[0] * c) + ' ' + (q.y + q.n[1] * c) + ' ' + q.x + ' ' + q.y;
    }
    function addPath(w, animate) {
      var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', pathD(w.a, w.b)); path.setAttribute('class', 'wg-wire'); path.setAttribute('stroke', w.color);
      svg.appendChild(path);
      if (animate && !REDUCE) { var len = path.getTotalLength(); path.style.setProperty('--len', len); path.classList.add('new'); }
    }
    function redraw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      wires.forEach(function (w) { if (isDone(w)) addPath(w, false); });
    }
    function spark(pid) {
      var a = anchor(pid), s = h('div', 'wg-spark'); s.style.left = a.x + 'px'; s.style.top = a.y + 'px';
      board.appendChild(s); setTimeout(function () { s.remove(); }, 650);
    }
    var t0 = null, timerId = null;
    function startTimer() { if (t0 === null && curStage() >= 0) { t0 = Date.now(); timerId = setInterval(renderHud, 1000); } }
    function renderHud() {
      var n = st.done.length, el = t0 ? Date.now() - t0 : 0;
      hud.innerHTML = '<span>🔌 <b>' + n + '</b> / ' + wires.length + ' wires</span><span>⚡ <b>' + st.mistakes + '</b> sparks</span>'
        + '<span>⏱ <b>' + fmt(el) + '</b></span>' + (st.best ? '<span>🏆 best <b>' + fmt(st.best) + '</b></span>' : '');
    }
    function render() {
      var cur = curStage();
      stagesEl.innerHTML = '';
      d.stages.forEach(function (s, i) {
        var done = s.wires.every(isDone);
        stagesEl.appendChild(h('span', 'wg-stage' + (done ? ' ok' : i === cur ? ' cur' : ''), (done ? '✓ ' : s.icon + ' ') + s.name));
      });
      mGuided.classList.toggle('on', st.mode === 'guided'); mEng.classList.toggle('on', st.mode === 'engineer');
      Object.keys(pinEls).forEach(function (pid) {
        pinEls[pid].classList.toggle('wired', wires.some(function (w) { return isDone(w) && (w.a === pid || w.b === pid); }));
      });
      tasks.innerHTML = '';
      if (cur >= 0) {
        var s = d.stages[cur];
        tasks.appendChild(h('h4', '', 'Stage ' + (cur + 1) + ' of ' + d.stages.length + ': ' + s.icon + ' ' + s.name));
        var ol = h('ol');
        s.wires.forEach(function (w) {
          var txt = st.mode === 'guided' ? nameOf(w.a) + ' → ' + nameOf(w.b) + '<br><small>' + w.desc + '</small>' : w.desc;
          ol.appendChild(h('li', isDone(w) ? 'ok' : '', '<i style="background:' + w.color + '"></i>' + txt));
        });
        tasks.appendChild(ol);
      } else {
        tasks.appendChild(h('h4', '', '✅ All stages wired'));
      }
      tasks.appendChild(msg); tasks.appendChild(win);
      renderHud();
    }
    var sel = null;
    function clearSel() { if (sel) pinEls[sel].classList.remove('sel'); sel = null; }
    function flashBad(pids) { pids.forEach(function (p) { var e = pinEls[p]; e.classList.remove('bad'); void e.offsetWidth; e.classList.add('bad'); setTimeout(function () { e.classList.remove('bad'); }, 500); }); }
    function tap(pid) {
      if (curStage() < 0) { msg.className = 'wg-msg ok'; msg.innerHTML = 'Everything is wired. Press Reset to play again.'; return; }
      startTimer();
      if (!sel) { sel = pid; pinEls[pid].classList.add('sel'); msg.className = 'wg-msg'; msg.innerHTML = 'Wire starts at ' + nameOf(pid) + '. Now tap where it goes.'; return; }
      if (sel === pid) { clearSel(); msg.className = 'wg-msg'; msg.textContent = 'Wire cancelled.'; return; }
      var a = sel; clearSel(); attempt(a, pid);
    }
    function attempt(a, b) {
      var k = key(a, b), cur = curStage();
      var w = wires.filter(function (x) { return x.key === k; })[0];
      if (w && isDone(w)) { msg.className = 'wg-msg'; msg.textContent = 'That wire is already connected.'; return; }
      if (w && w.si !== cur) {
        msg.className = 'wg-msg'; msg.innerHTML = '👍 Right pins, but that wire belongs to stage <b>' + d.stages[w.si].name + '</b>. Finish <b>' + d.stages[cur].name + '</b> first. Professionals wire power first, too.';
        return;
      }
      if (w) {
        st.done.push(k); save(); addPath(w, true); spark(a); spark(b);
        msg.className = 'wg-msg ok'; msg.innerHTML = '✅ ' + w.desc;
        render();
        var stageNow = curStage();
        if (stageNow !== cur) {
          confettiAt(board, 70, 10);
          if (stageNow >= 0) toast(d.stages[cur].icon + ' Stage complete: <b>' + d.stages[cur].name + '</b>. Next: ' + d.stages[stageNow].icon + ' ' + d.stages[stageNow].name);
          else finish();
        }
        return;
      }
      st.mistakes++; save(); flashBad([a, b]); spark(a); spark(b);
      var rel = d.stages[cur].wires.filter(function (x) { return !isDone(x) && (x.a === a || x.b === a || x.a === b || x.b === b); })[0];
      var hint = '';
      if (rel) {
        var mine = (rel.a === a || rel.a === b) ? rel.a : rel.b;
        hint = st.mode === 'guided' ? ' Hint: ' + nameOf(mine) + ' goes to ' + nameOf(mine === rel.a ? rel.b : rel.a) + '.' : ' Think about: <i>' + rel.desc + '</i>';
      }
      msg.className = 'wg-msg bad'; msg.innerHTML = '⚡ Spark! ' + nameOf(a) + ' does not connect to ' + nameOf(b) + '.' + hint;
      renderHud();
    }
    function finish() {
      clearInterval(timerId);
      var elapsed = t0 ? Date.now() - t0 : null;
      if (elapsed && (!st.best || elapsed < st.best)) st.best = elapsed;
      save();
      var stars = st.mistakes <= 2 ? '★★★' : st.mistakes <= 6 ? '★★☆' : '★☆☆';
      win.className = 'wg-win';
      win.innerHTML = '🎉 ' + d.robot + ' is fully wired!<div class="stars">' + stars + '</div><small>' + (elapsed ? 'Time ' + fmt(elapsed) + ' · ' : '') + st.mistakes + ' sparks'
        + (st.best ? ' · best ' + fmt(st.best) : '') + '</small><br><small>Now copy these wires onto the real robot, one stage at a time.</small>';
      Quest.completeMission(d.mission, board);
      bigConfetti(); renderHud();
    }
    mGuided.onclick = function () { st.mode = 'guided'; save(); render(); };
    mEng.onclick = function () { st.mode = 'engineer'; save(); render(); };
    hintB.onclick = function () {
      var cur = curStage(); if (cur < 0) return;
      var w = d.stages[cur].wires.filter(function (x) { return !isDone(x); })[0];
      [w.a, w.b].forEach(function (p) { var e = pinEls[p]; e.classList.remove('hint'); void e.offsetWidth; e.classList.add('hint'); setTimeout(function () { e.classList.remove('hint'); }, 3300); });
      msg.className = 'wg-msg'; msg.innerHTML = '💡 Connect the two glowing pins: <i>' + w.desc + '</i>';
      var e0 = pinEls[w.a]; e0.scrollIntoView({ block: 'nearest', inline: 'center', behavior: REDUCE ? 'auto' : 'smooth' });
    };
    resetB.onclick = function () {
      if (st.done.length && !confirm('Remove all wires and start again?')) return;
      st.done = []; st.mistakes = 0; save(); clearInterval(timerId); t0 = null; win.className = ''; win.innerHTML = '';
      clearSel(); redraw(); render(); msg.className = 'wg-msg'; msg.textContent = 'Board cleared. Tap a pin to start.';
    };
    render();
    function relayout() { fit(); redraw(); }
    requestAnimationFrame(relayout);
    window.addEventListener('load', relayout);
    window.addEventListener('resize', relayout);
    board.querySelectorAll('img').forEach(function (im) { im.addEventListener('load', relayout); });
    if (curStage() < 0) { win.className = 'wg-win'; win.innerHTML = '✅ Already wired. ' + (st.best ? 'Best time ' + fmt(st.best) + '.' : '') + ' Press Reset to try for a faster time.'; }
  }

  document.querySelectorAll('[data-game="loadout"]').forEach(Loadout);
  document.querySelectorAll('[data-game="wiring"]').forEach(Wiring);
  updateHUD(false);
  lastRank = rankOf(totalXP()).name;

  // ------------------------------------------------------------------ code: highlight + copy
  var KW = {
    cpp: 'void|int|long|float|double|bool|char|const|unsigned|uint8_t|uint16_t|uint32_t|int16_t|int32_t|int64_t|size_t|volatile|static|struct|typedef|enum|return|if|else|for|while|switch|case|break|default|true|false|HIGH|LOW|INPUT|OUTPUT|INPUT_PULLUP|NULL|sizeof|auto|IRAM_ATTR',
    python: 'import|from|as|def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|try|except|finally|with|lambda|pass|self|super',
    bash: 'sudo|cd|mkdir|cp|echo|export|source|ros2|colcon|docker|apt|curl|python3'
  };
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function highlight(el, lang) {
    var src = el.textContent, re;
    if (lang === 'cpp') re = new RegExp('(\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/)|("(?:[^"\\\\\\n]|\\\\.)*"|\'(?:[^\'\\\\\\n]|\\\\.)\')|(#\\s*[a-z]+)|\\b(' + KW.cpp + ')\\b|\\b(\\d+(?:\\.\\d+)?(?:UL|L|f)?)\\b|\\b([A-Za-z_]\\w*)(?=\\s*\\()', 'g');
    else if (lang === 'python') re = new RegExp('(#[^\\n]*)|("""[\\s\\S]*?"""|f?"(?:[^"\\\\\\n]|\\\\.)*"|f?\'(?:[^\'\\\\\\n]|\\\\.)*\')|(@\\w+)|\\b(' + KW.python + ')\\b|\\b(\\d+(?:\\.\\d+)?)\\b|\\b([A-Za-z_]\\w*)(?=\\s*\\()', 'g');
    else if (lang === 'bash') re = new RegExp('((?:^|\\s)#[^\\n]*)|("(?:[^"\\\\]|\\\\.)*"|\'[^\']*\')|(\\$\\{?\\w+\\}?)|\\b(' + KW.bash + ')\\b', 'gm');
    else return;
    var out = '', last = 0, m;
    while ((m = re.exec(src)) !== null) {
      if (m[0] === '') { re.lastIndex++; continue; }
      out += esc(src.slice(last, m.index));
      var cls = m[1] ? 'tok-c' : m[2] ? 'tok-s' : m[3] ? 'tok-p' : m[4] ? 'tok-k' : m[5] ? 'tok-n' : 'tok-f';
      out += '<span class="' + cls + '">' + esc(m[0]) + '</span>';
      last = re.lastIndex;
    }
    el.innerHTML = out + esc(src.slice(last));
  }
  document.querySelectorAll('.codeblock').forEach(function (b) { highlight(b.querySelector('code'), b.dataset.lang); });
  document.querySelectorAll('pre[data-lang] > code').forEach(function (c) { highlight(c, c.parentElement.dataset.lang); });
  document.querySelectorAll('button.copy').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var text = btn.closest('.codeblock').querySelector('code').textContent;
      var done = function () { btn.textContent = 'Copied!'; setTimeout(function () { btn.textContent = 'Copy'; }, 1400); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done);
      else { var t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); done(); }
    });
  });
})();
