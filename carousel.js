/* The photo carousel on the home page: one big photo in the middle, smaller and softer ones beside it, round
   and round. Swipe or drag, use the arrows, or click a photo at the side. Without JavaScript it is a plain
   row that scrolls sideways (style.css). */
(function () {
  var box = document.querySelector('.carousel'), stage = box && box.querySelector('.carousel__stage');
  var items = stage ? [].slice.call(stage.children) : [], n = items.length;
  if (n < 2) return;
  var calm = matchMedia('(prefers-reduced-motion: reduce)');
  // by steps from the middle: how far out (in photo widths), how big, how soft; style.css has the same start
  var OUT = [0, 0.9, 1.35, 1.5], SIZE = [1, 0.82, 0.64, 0.5], SOFT = [0, 1.5, 3, 3];
  var pos = 0, goal = 0, due = 0, last = 0, drag = null, dragged = false, awake = false;

  function at(list, d) { var i = Math.min(2, Math.floor(d)); return list[i] + (list[i + 1] - list[i]) * Math.min(1, d - i); }
  function away(i) { return ((i - pos) % n + n * 1.5) % n - n / 2; }  // steps from the middle, the short way round

  function place() {
    var w = items[0].offsetWidth;
    items.forEach(function (el, i) {
      var d = away(i), a = Math.abs(d), s = el.style;
      s.transform = 'translateX(' + (Math.sign(d) * at(OUT, a) * w).toFixed(1) + 'px) scale(' + at(SIZE, a).toFixed(3) + ')';
      s.zIndex = 100 - Math.round(a * 10);
      s.opacity = Math.max(0, Math.min(1, (2.9 - a) / 0.6, (n / 2 - a) / 0.3 + 0.01));
      s.visibility = a < 2.9 ? 'visible' : 'hidden';
      s.filter = a < 0.25 ? 'none' : 'blur(' + (Math.round(at(SOFT, a) * 2) / 2) + 'px)';
      // photos that are out of sight are not downloaded until someone reaches for the carousel
      s.display = awake || a < 2.9 ? 'block' : 'none';
      if (awake) el.firstElementChild.loading = 'eager';
      el.tabIndex = a < 0.5 ? 0 : -1;
    });
  }
  function tick(now) {
    due = 0;
    var gone = Math.min(50, now - last); last = now;
    if (!drag) pos += (goal - pos) * (calm.matches ? 1 : 1 - Math.exp(-gone / 110));
    if (!drag && Math.abs(goal - pos) < 0.002) pos = goal = ((goal % n) + n) % n;
    place();
    if (!drag && pos !== goal) go();
  }
  function go() { if (!due) { last = performance.now(); due = requestAnimationFrame(tick); } }
  function wake() { if (!awake) { awake = true; place(); } }
  function step(by) { wake(); box.classList.add('is-used'); goal = Math.round(goal) + by; go(); }

  box.querySelector('.carousel__back').addEventListener('click', function () { step(-1); });
  box.querySelector('.carousel__next').addEventListener('click', function () { step(1); });
  box.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault(); step(e.key === 'ArrowLeft' ? -1 : 1);
  });

  ['pointerenter', 'pointerdown', 'focusin'].forEach(function (k) { box.addEventListener(k, wake); });
  stage.addEventListener('pointerdown', function (e) {
    dragged = false;
    if (e.button) return;
    drag = { id: e.pointerId, x: e.clientX, from: pos, moved: false, px: e.clientX, t: e.timeStamp, v: 0 };
  });
  stage.addEventListener('pointermove', function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    var x = e.clientX - drag.x;
    if (!drag.moved) {
      if (Math.abs(x) < 6) return;
      drag.moved = dragged = true; stage.setPointerCapture(e.pointerId); stage.classList.add('is-dragged'); box.classList.add('is-used');
    }
    var dt = Math.max(1, e.timeStamp - drag.t);
    drag.v = drag.v * 0.6 + (e.clientX - drag.px) / dt * 0.4; drag.px = e.clientX; drag.t = e.timeStamp;
    pos = drag.from - x / (items[0].offsetWidth * 0.9); go();
  });
  function drop(e) {
    if (!drag || e.pointerId !== drag.id) return;
    var d = drag; drag = null; stage.classList.remove('is-dragged');
    if (!d.moved) return;
    var still = e.timeStamp - d.t > 120, to = Math.round(pos);
    // a quick flick moves on by one photo even when it was short
    if (!still && Math.abs(d.v) > 0.25 && to === Math.round(d.from)) to += d.v < 0 ? 1 : -1;
    goal = to; go();
  }
  stage.addEventListener('pointerup', drop); stage.addEventListener('pointercancel', drop);
  stage.addEventListener('dragstart', function (e) { e.preventDefault(); });
  stage.addEventListener('click', function (e) {
    var i = items.indexOf(e.target.closest('.carousel__item'));
    if (dragged) { e.preventDefault(); dragged = false; return; }
    if (i < 0) return;
    var d = Math.round(away(i));
    if (d) { e.preventDefault(); step(d); }  // a photo at the side comes to the middle; the middle one opens
  });
  var turned = 0;
  stage.addEventListener('wheel', function (e) {  // sideways on a trackpad
    if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
    e.preventDefault();
    if (Math.abs(e.deltaX) < 8 || e.timeStamp - turned < 350) return;
    turned = e.timeStamp; step(e.deltaX > 0 ? 1 : -1);
  }, { passive: false });
  new ResizeObserver(place).observe(stage);
  place();
})();

/* The row of project tickets: it scrolls and snaps by itself (style.css); this adds the arrows and pulling
   it with the mouse. */
(function () {
  var box = document.querySelector('.tickets'), row = box && box.querySelector('.tickets__row');
  if (!row) return;
  var arrows = [].slice.call(box.querySelectorAll('.tickets__arrow')), drag = null, dragged = false;
  var calm = matchMedia('(prefers-reduced-motion: reduce)');

  function step() { return row.children.length > 1 ? row.children[1].offsetLeft - row.children[0].offsetLeft : row.clientWidth; }
  function move(by) { row.scrollBy({ left: by, behavior: calm.matches ? 'auto' : 'smooth' }); }
  function ends() {
    var left = row.scrollLeft, most = row.scrollWidth - row.clientWidth;
    arrows[0].disabled = left < 4; arrows[1].disabled = left > most - 4;
    arrows[0].parentNode.hidden = most < 4;
  }
  arrows.forEach(function (a) {
    a.addEventListener('click', function () {
      var w = step(); move(+a.getAttribute('data-by') * w * Math.max(1, Math.floor(row.clientWidth / w) - 1));
    });
  });

  row.addEventListener('pointerdown', function (e) {
    dragged = false;
    if (e.pointerType === 'mouse' && !e.button) drag = { x: e.clientX, from: row.scrollLeft };
  });
  addEventListener('pointermove', function (e) {
    if (!drag) return;
    var x = e.clientX - drag.x;
    if (!dragged && Math.abs(x) < 6) return;
    dragged = true; row.classList.add('is-dragged'); row.scrollLeft = drag.from - x;
  });
  function drop() {
    if (!drag) return;
    var from = drag.from; drag = null;
    if (!dragged) return;
    // on to the next ticket in the direction of the pull, then snapping takes over again
    var w = step(), at = row.scrollLeft / w, to = row.scrollLeft > from ? Math.ceil(at - 0.15) : Math.floor(at + 0.15);
    move(to * w - row.scrollLeft);
    setTimeout(function () { if (!drag) row.classList.remove('is-dragged'); }, 450);
  }
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
  row.addEventListener('click', function (e) { if (dragged) { e.preventDefault(); dragged = false; } });
  row.addEventListener('dragstart', function (e) { e.preventDefault(); });
  row.addEventListener('scroll', ends, { passive: true });
  new ResizeObserver(ends).observe(row);
})();

/* Fiverr gigs and YouTubing on phones: the row scrolls and snaps by itself (style.css); this makes the cards
   beside the front one small and soft, and brings one forward when it, or the arrow on it, is tapped. */
document.querySelectorAll('.pair').forEach(function (box) {
  var row = box.querySelector('.gigs'), cards = [].slice.call(row.children), n = cards.length, due = 0;
  if (n < 2) return;
  var phone = matchMedia('(max-width: 47.99rem)'), calm = matchMedia('(prefers-reduced-motion: reduce)');
  var arrows = [-1, 1].map(function (by) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'pair__arrow'; b.setAttribute('data-by', by);
    b.setAttribute('aria-label', by < 0 ? 'Previous card' : 'Next card');
    b.innerHTML = '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + (by < 0 ? 'M15 5l-7 7 7 7' : 'M9 5l7 7-7 7') + '"/></svg>';
    b.addEventListener('click', function () { show(Math.round(at()) + by); });
    box.appendChild(b);
    return b;
  });
  function most() { return row.scrollWidth - row.clientWidth; }
  function at() { return most() > 0 ? row.scrollLeft / most() * (n - 1) : 0; }  // which card is in front, in steps
  function show(i) { row.scrollTo({ left: most() * Math.max(0, Math.min(n - 1, i)) / (n - 1), behavior: calm.matches ? 'auto' : 'smooth' }); }
  function place() {
    due = 0;
    var p = at();
    cards.forEach(function (c, i) { c.style.setProperty('--d', Math.min(1, Math.abs(p - i)).toFixed(3)); });
    arrows[0].hidden = p < 0.5; arrows[1].hidden = p > n - 1.5;
  }
  row.addEventListener('scroll', function () { if (!due) due = requestAnimationFrame(place); }, { passive: true });
  row.addEventListener('click', function (e) {
    var i = cards.indexOf(e.target.closest('li'));
    if (phone.matches && i >= 0 && Math.abs(at() - i) > 0.5) { e.preventDefault(); show(i); }
  });
  new ResizeObserver(place).observe(row);
  place();
});
