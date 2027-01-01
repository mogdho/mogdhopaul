/* The Photos page: tapping a photo opens it whole, over the page. Swipe, use the arrows or the arrow keys for
   the next one; tap beside it or press Escape to close. Without JavaScript the photo file opens. */
(function () {
  var box = document.querySelector('.photo-view'), tiles = [].slice.call(document.querySelectorAll('.photo-grid a'));
  if (!box || !box.showModal || !tiles.length) return;
  var img = box.querySelector('img'), at = 0, down = null;

  function show(i) {
    at = (i + tiles.length) % tiles.length;
    var t = tiles[at], small = t.querySelector('img');
    img.src = t.href; img.alt = small.alt;
    img.width = small.getAttribute('width'); img.height = small.getAttribute('height');
    img.style.backgroundImage = 'url("' + (small.currentSrc || small.src) + '")';  // until the big one is here
    new Image().src = tiles[(at + 1) % tiles.length].href;
  }
  function open(i) { show(i); box.showModal(); box.focus(); document.documentElement.classList.add('is-viewing'); }

  tiles.forEach(function (t, i) {
    t.addEventListener('click', function (e) {
      if (e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault(); open(i);
    });
  });
  box.addEventListener('close', function () {
    document.documentElement.classList.remove('is-viewing');
    tiles[at].focus({ preventScroll: true }); tiles[at].scrollIntoView({ block: 'nearest' });
  });
  box.addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (b && b.hasAttribute('data-by')) show(at + +b.getAttribute('data-by'));
    else if (b || e.target !== img) box.close();
  });
  box.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') show(at - 1);
    if (e.key === 'ArrowRight') show(at + 1);
  });
  img.addEventListener('pointerdown', function (e) { down = e.clientX; });
  img.addEventListener('pointerup', function (e) {
    var x = down === null ? 0 : e.clientX - down; down = null;
    if (Math.abs(x) > 40) show(at + (x < 0 ? 1 : -1));
  });
  img.addEventListener('dragstart', function (e) { e.preventDefault(); });

  // from a photo on the home page: the same one opens here
  var from = location.hash && tiles.map(function (t) { return '#' + t.id; }).indexOf(location.hash);
  if (from > -1 && from !== '') open(from);
})();
