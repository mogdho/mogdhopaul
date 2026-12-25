// mogdhopaul.com: marks that JS is running, then lets photos and their stamps land once as they scroll in.
// Loaded in <head> (not deferred) so the js class is set before first paint.
document.documentElement.classList.add('js');

// Theme: light unless the reader chose dark with the toggle in the menu. Set here, before the page
// paints, so a dark page never flashes light.
var THEME_KEY = 'mp-theme';
// the switch goes light -> dark -> sage (a soft green, from the Sage Garden theme) -> light
var NEXT_THEME = { light: 'dark', dark: 'sage', sage: 'light' };
function currentTheme() { return document.documentElement.getAttribute('data-theme') || 'light'; }
function applyTheme(theme) {
  var root = document.documentElement;
  if (theme === 'dark' || theme === 'sage') root.setAttribute('data-theme', theme); else root.removeAttribute('data-theme');
  // the browser's address bar takes the cover colour, read from style.css so it's defined in one place
  var bar = document.querySelector('meta[name="theme-color"]');
  var cover = getComputedStyle(root).getPropertyValue('--cover').trim();
  if (bar && cover) bar.setAttribute('content', cover);
}
(function () {
  var saved = null;
  try { saved = localStorage.getItem(THEME_KEY); } catch (e) { /* private mode: stay light */ }
  if (saved === 'dark' || saved === 'sage') applyTheme(saved);
})();

document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.querySelector('[data-theme-toggle]');
  if (!toggle) return;
  function show() {
    var label = 'Switch to ' + NEXT_THEME[currentTheme()] + ' mode';
    toggle.setAttribute('aria-label', label);
    toggle.title = label;
  }
  show();
  toggle.addEventListener('click', function () {
    var next = NEXT_THEME[currentTheme()];
    applyTheme(next);
    try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* not remembered, still switched */ }
    show();
  });
});

document.addEventListener('DOMContentLoaded', function () {
  var items = document.querySelectorAll('.fade');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (reduce || !('IntersectionObserver' in window)) {
    items.forEach(function (el) { el.classList.add('is-visible'); });
    return;
  }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.15 });

  items.forEach(function (el) { observer.observe(el); });
});

// The "More" menu opens on its own (it's a <details>); this closes it on an outside click or Escape.
document.addEventListener('DOMContentLoaded', function () {
  var menu = document.querySelector('.site-nav__more details');
  if (!menu) return;
  document.addEventListener('click', function (e) {
    if (menu.open && !menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
});

// Newsletter: remembers on this device that the popup was shown or the reader subscribed.
var NEWSLETTER_KEY = 'mp-newsletter-popup';
function newsletterSeen() {
  try { return localStorage.getItem(NEWSLETTER_KEY); } catch (e) { return 'storage-blocked'; }
}
function rememberNewsletter(value) {
  try { localStorage.setItem(NEWSLETTER_KEY, value); } catch (e) { /* private mode: nothing to keep */ }
}

// Newsletter forms (footer and popup): send the email to MailerLite in the background and show the
// result in place. Without JavaScript the forms still post straight to MailerLite.
document.addEventListener('DOMContentLoaded', function () {
  if (!window.fetch) return;
  document.querySelectorAll('[data-newsletter]').forEach(function (form) {
    var status = form.querySelector('[data-newsletter-status]');
    var button = form.querySelector('button');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      button.disabled = true;
      status.textContent = 'Sending…';
      fetch(form.action, { method: 'POST', body: new FormData(form) })
        .then(function (res) { return res.json(); })
        .then(function (data) {
          if (!data.success) throw new Error('rejected');
          form.reset();
          rememberNewsletter('subscribed');
          status.textContent = 'Almost done: check your inbox and confirm your email.';
        })
        .catch(function () {
          status.textContent = 'That did not go through. Check the address and try again.';
        })
        .then(function () { button.disabled = false; });
    });
  });
});

// Free SEO audit form on the Services page: send the request to Web3Forms in the background and show the
// result in place. If it fails, the visitor keeps what they typed. Without JavaScript it posts normally.
document.addEventListener('DOMContentLoaded', function () {
  if (!window.fetch) return;
  document.querySelectorAll('[data-audit-form]').forEach(function (form) {
    var status = form.querySelector('[data-audit-status]');
    var button = form.querySelector('button[type="submit"]');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      button.disabled = true;
      status.textContent = 'Sending…';
      var data = new FormData(form), wanted = data.getAll('services');
      data.delete('services');
      if (wanted.length) data.set('services', wanted.join(', '));
      var bar = form.querySelector('[data-audit-progress]');
      if (bar) { bar.hidden = false; bar.classList.remove('is-done', 'is-failed'); }
      fetch(form.action, { method: 'POST', body: data, headers: { Accept: 'application/json' } })
        .then(function (res) { return res.json(); })
        .then(function (data) {
          if (!data.success) throw new Error('rejected');
          form.reset();
          form.dispatchEvent(new Event('mp-reset'));
          if (bar) bar.classList.add('is-done');
          status.textContent = 'Thanks! Your request is on its way, and I\'ll reply by email.';
        })
        .catch(function () {
          status.textContent = 'That did not go through. Please try again, or message me on WhatsApp.';
          if (bar) bar.classList.add('is-failed');
        })
        .then(function () { button.disabled = false; });
    });
  });
});

// Newsletter popup on articles and project pages: opens once per device, when the reader is halfway
// down the page. A centred dialog on wide screens; a small bar at the bottom on phones, so it never
// covers the article (Google penalises full-screen popups on mobile).
document.addEventListener('DOMContentLoaded', function () {
  var popup = document.querySelector('[data-newsletter-popup]');
  if (!popup || typeof popup.showModal !== 'function' || newsletterSeen()) return;
  // phones, upright or sideways (keep in step with the matching @media rule in style.css)
  var phone = window.matchMedia('(max-width: 40rem), (max-height: 30rem)');

  function open() {
    if (phone.matches) {
      // the bar must not take focus: that would draw a focus ring and could pop up the keyboard
      popup.show();
      if (popup.contains(document.activeElement)) document.activeElement.blur();
    } else {
      popup.showModal();
      popup.querySelector('input[type="email"]').focus();
    }
  }

  function onScroll() {
    var room = document.documentElement.scrollHeight - window.innerHeight;
    if (room <= 0 || window.scrollY / room < 0.5) return;
    window.removeEventListener('scroll', onScroll);
    if (newsletterSeen()) return;  // subscribed in the footer meanwhile
    rememberNewsletter('shown');
    open();
  }
  window.addEventListener('scroll', onScroll, { passive: true });

  // rotating the device (or resizing the window) while it's open: reopen it in the right form
  phone.addEventListener('change', function () {
    if (!popup.open) return;
    popup.close();
    open();
  });

  popup.querySelector('[data-popup-close]').addEventListener('click', function () { popup.close(); });
  // a click on the dimmed area outside the card closes it too
  popup.addEventListener('click', function (e) { if (e.target === popup) popup.close(); });
});

// Blog: a search box, topic chips you can combine (each gets a check), and pages of five articles.
// Without JavaScript the controls stay hidden and every article is listed.
document.addEventListener('DOMContentLoaded', function () {
  var filter = document.querySelector('[data-topic-filter]');
  var list = document.querySelector('.posts');
  if (!filter || !list) return;
  var PER_PAGE = 5, page = 1, picked = [];
  var posts = [].slice.call(list.querySelectorAll('.post[data-topic]'));
  var all = filter.querySelector('[data-topic=""]');
  filter.hidden = false;
  filter.querySelectorAll('button').forEach(function (b) {
    b.insertAdjacentHTML('afterbegin', '<span class="chip__check" aria-hidden="true">&#10003;</span>');
  });
  var search = document.createElement('div');
  search.className = 'post-search';
  search.innerHTML = '<label class="visually-hidden" for="post-q">Search articles</label>' +
    '<input id="post-q" type="search" placeholder="Search articles" autocomplete="off">' +
    '<span class="post-search__count" aria-live="polite"></span>';
  filter.before(search);
  var input = search.querySelector('input'), count = search.querySelector('.post-search__count');
  var empty = document.createElement('p');
  empty.className = 'post-empty'; empty.hidden = true;
  empty.textContent = 'No articles match. Try another word, or clear the topics.';
  list.after(empty);
  var pager = document.createElement('ul');
  pager.className = 'pager'; pager.setAttribute('aria-label', 'Pages');
  empty.after(pager);

  function pages(current, total) {   // 1 … 4 5 6 … 9, like usePagination
    if (total <= 7) return Array.from({ length: total }, function (_, i) { return i + 1; });
    var out = [1], from = Math.max(2, current - 1), to = Math.min(total - 1, current + 1);
    if (from > 2) out.push('gap');
    for (var i = from; i <= to; i++) out.push(i);
    if (to < total - 1) out.push('gap');
    out.push(total);
    return out;
  }
  function render(animate) {
    var q = input.value.trim().toLowerCase();
    var matches = posts.filter(function (post) {
      var okTopic = !picked.length || picked.indexOf(post.getAttribute('data-topic')) >= 0;
      return okTopic && (!q || post.textContent.toLowerCase().indexOf(q) >= 0);
    });
    var total = Math.max(1, Math.ceil(matches.length / PER_PAGE));
    page = Math.min(page, total);
    var shown = matches.slice((page - 1) * PER_PAGE, page * PER_PAGE);
    posts.forEach(function (post) {
      var i = shown.indexOf(post);
      post.hidden = i < 0;
      post.classList.remove('is-entering');
      if (i >= 0 && animate) { void post.offsetWidth; post.style.setProperty('--i', i); post.classList.add('is-entering'); }
    });
    count.textContent = matches.length === posts.length ? posts.length + ' articles' : matches.length + ' of ' + posts.length + ' articles';
    empty.hidden = matches.length > 0;
    pager.innerHTML = '';
    if (total < 2) return;
    function add(label, target, opts) {
      var li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.innerHTML = label;
      if (opts && opts.aria) b.setAttribute('aria-label', opts.aria);
      if (target === page && !(opts && opts.aria)) b.setAttribute('aria-current', 'page');
      if (opts && opts.disabled) b.disabled = true;
      b.addEventListener('click', function () { page = target; render(true); list.scrollIntoView({ block: 'start' }); });
      li.appendChild(b); pager.appendChild(li);
    }
    add('&larr;', page - 1, { aria: 'Previous page', disabled: page === 1 });
    pages(page, total).forEach(function (n) {
      if (n === 'gap') { var li = document.createElement('li'); li.className = 'pager__gap'; li.textContent = '…'; pager.appendChild(li); }
      else add(String(n), n);
    });
    add('&rarr;', page + 1, { aria: 'Next page', disabled: page === total });
  }
  filter.querySelectorAll('button').forEach(function (b) {
    b.addEventListener('click', function () {
      var topic = b.getAttribute('data-topic');
      if (topic === '') picked = [];
      else if (picked.indexOf(topic) >= 0) picked.splice(picked.indexOf(topic), 1);
      else picked.push(topic);
      filter.querySelectorAll('button').forEach(function (x) {
        var t2 = x.getAttribute('data-topic');
        x.setAttribute('aria-pressed', String(t2 === '' ? !picked.length : picked.indexOf(t2) >= 0));
      });
      page = 1; render(true);
    });
  });
  input.addEventListener('input', function () { page = 1; render(true); });
  render(false);
});

// "Ask your AI" on tool pages: two tabs (chat or agent) and a Copy button for each prompt.
// Without JavaScript both prompts are shown, one under the other, and can be selected by hand.
document.addEventListener('DOMContentLoaded', function () {
  var box = document.querySelector('[data-ask-ai]');
  if (!box) return;
  var tablist = box.querySelector('[role="tablist"]');
  var tabs = Array.prototype.slice.call(box.querySelectorAll('[role="tab"]'));
  var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute('aria-controls')); });

  function select(i, focus) {
    tabs.forEach(function (t, n) {
      var on = n === i;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      panels[n].hidden = !on;
    });
    if (focus) tabs[i].focus();
  }
  if (tablist) {  // browser tools have one prompt and no tabs
    tablist.hidden = false;
    select(0, false);
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { select(i, false); });
    t.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        select((i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length, true);
      }
    });
  });

  box.querySelectorAll('[data-copy-prompt]').forEach(function (button) {
    var panel = button.closest('[role="tabpanel"]');
    var prompt = panel.querySelector('.ask-ai__prompt');
    var status = panel.querySelector('.ask-ai__status');
    function done(ok) {
      status.textContent = ok ? 'Copied. Now paste it into your AI chat.' : 'Select the text above and copy it with Ctrl + C.';
    }
    button.addEventListener('click', function () {
      var text = prompt.textContent;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(fallback()); });
      } else {
        done(fallback());
      }
      function fallback() {
        panel.querySelector('details').open = true;  // the text must be visible to be selected
        var range = document.createRange();
        range.selectNodeContents(prompt);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        try { return document.execCommand('copy'); } catch (err) { return false; }
      }
    });
  });
});

// Motion: the name rises word by word, sections slide in as they scroll into view, the Morse line types
// itself, and switching the theme spreads out from the button. Nothing here runs for people who turn off
// animations, and the page is fully readable before any of it starts.
document.addEventListener('DOMContentLoaded', function () {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  // the page name, one word at a time (screen readers still read the plain heading)
  document.querySelectorAll('.cover__name').forEach(function (h) {
    if (h.querySelector('a, br')) return;
    var words = h.textContent.trim().split(/\s+/);
    h.setAttribute('aria-label', h.textContent.trim());
    h.innerHTML = words.map(function (w, i) {
      var safe = w.replace(/&/g, '&amp;').replace(/</g, '&lt;');
      return '<span class="mp-word" aria-hidden="true"><span style="--i:' + i + '">' + safe + '</span></span>';
    }).join(' ');
  });

  // everything worth noticing slides in as it scrolls into view; neighbours follow one after another
  var targets = document.querySelectorAll([
    'main h2', '.section-head', '.project', '.skill', '.home-post', '.post', '.service', '.pane',
    '.service-steps li', '.steps > li', '.checks li', '.case-study', '.audit', '.faq__item', '.options > div',
    '.plain-steps li', '.ledger li', '.ask-ai', '.tray', '.get-it', '.related li', '.prose > p', '.answer',
    '.newsletter', '.review'
  ].join(','));
  var io = 'IntersectionObserver' in window && new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-in');
      io.unobserve(e.target);
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.1 });
  if (io) {
    targets.forEach(function (el) {
      // the blog list animates on its own when it is filtered or paged
      if (el.closest('.cover, .visually-hidden, .posts') || el.getBoundingClientRect().top < window.innerHeight * 0.9) return;
      var siblings = [].filter.call(el.parentNode.children, function (s) { return s.matches(el.tagName); });
      el.style.setProperty('--i', Math.min(siblings.indexOf(el), 6));
      el.classList.add('mp-reveal');
      io.observe(el);
    });
  }

  // the Morse line types itself, dot by dash, when it comes into view
  var morse = document.querySelector('.morse');
  if (morse && io) {
    var full = morse.textContent;
    morse.classList.add('mp-typing');
    new IntersectionObserver(function (entries, obs) {
      if (!entries[0].isIntersecting) return;
      obs.disconnect();
      morse.textContent = '';
      morse.classList.remove('mp-typing');
      var n = 0;
      (function type() {
        morse.textContent = full.slice(0, ++n);
        if (n < full.length) setTimeout(type, full[n - 1] === ' ' ? 90 : 35);
      })();
    }, { threshold: 0.6 }).observe(morse);
  }

  // a reading line along the top of blog posts
  if (document.querySelector('.byline')) {
    var bar = document.createElement('div');
    bar.className = 'mp-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
  }

  // a little pop when something is copied or sent
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-copy-prompt], button[type="submit"]');
    if (!b) return;
    b.classList.remove('mp-pop'); void b.offsetWidth; b.classList.add('mp-pop');
  });

  // switching light/dark spreads out in a circle from the switch (where the browser can do it)
  var toggle = document.querySelector('[data-theme-toggle]');
  if (toggle && document.startViewTransition) {
    toggle.addEventListener('click', function (e) {
      if (!e.isTrusted || toggle.dataset.mpBusy) return;
      e.stopImmediatePropagation();
      toggle.dataset.mpBusy = 1;
      document.documentElement.classList.add('mp-theming');
      var r = toggle.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      var radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      var t = document.startViewTransition(function () { toggle.click(); });
      t.ready.then(function () {
        document.documentElement.animate(
          { clipPath: ['circle(0 at ' + x + 'px ' + y + 'px)', 'circle(' + radius + 'px at ' + x + 'px ' + y + 'px)'] },
          { duration: 450, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', pseudoElement: '::view-transition-new(root)' });
      });
      t.finished.then(function () { delete toggle.dataset.mpBusy; document.documentElement.classList.remove('mp-theming'); });
    }, true);
  }
});


// Components from the 21st.dev bookmarks: the gliding menu pill, the photo stack and the service picker.
document.addEventListener('DOMContentLoaded', function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Tubelight menu: a pill sits behind the current page and glides to whichever link you point at
  var nav = document.querySelector('.site-nav');
  var ul = nav && nav.querySelector(':scope > ul');
  // pages built with Astro have the React Tubelight Navbar instead
  if (ul && !document.querySelector('[data-react-nav]') && window.matchMedia('(min-width: 48rem)').matches) {
    var pill = document.createElement('span');
    pill.className = 'tubelight'; pill.setAttribute('aria-hidden', 'true');
    ul.prepend(pill);
    nav.classList.add('has-tubelight');
    var links = [].slice.call(ul.querySelectorAll(':scope > li > a, :scope > li > details > summary'));
    var home = ul.querySelector(':scope > li > a[aria-current]') ||
               (ul.querySelector('.site-nav__more.is-current summary'));
    function moveTo(el) {
      if (!el) { pill.classList.remove('is-on'); return; }
      var r = el.getBoundingClientRect(), base = ul.getBoundingClientRect();
      pill.style.left = (r.left - base.left - 6) + 'px';
      pill.style.width = (r.width + 12) + 'px';
      pill.classList.add('is-on');
    }
    if (reduce) pill.style.transition = 'none';
    moveTo(home);
    links.forEach(function (a) {
      a.addEventListener('mouseenter', function () { moveTo(a); });
      a.addEventListener('focus', function () { moveTo(a); });
    });
    ul.addEventListener('mouseleave', function () { moveTo(home); });
    window.addEventListener('resize', function () { moveTo(home); });
  }

  // Home: the latest travel photos become a stack you flip through, with the place and date beside it
  var strip = document.querySelector('.photo-strip');
  var cards = strip ? [].slice.call(strip.querySelectorAll('.photo')) : [];
  if (cards.length > 1) {
    var stack = document.createElement('div');
    stack.className = 'photo-stack';
    stack.innerHTML = '<div class="photo-stack__deck"></div><div class="photo-stack__text">' +
      '<p class="photo-stack__place" aria-live="polite"></p><p class="photo-stack__date"></p>' +
      '<div class="photo-stack__nav"><button type="button" aria-label="Previous photo"><span style="--turn:-12deg">&larr;</span></button>' +
      '<button type="button" aria-label="Next photo"><span>&rarr;</span></button></div></div>';
    var deck = stack.querySelector('.photo-stack__deck');
    var tilts = cards.map(function (_, i) { return [-6, 4, -3, 7, -5, 3][i % 6]; });
    cards.forEach(function (c) { c.classList.remove('fade'); c.classList.add('photo-stack__card'); deck.appendChild(c); });
    strip.replaceWith(stack);
    var placeEl = stack.querySelector('.photo-stack__place'), dateEl = stack.querySelector('.photo-stack__date');
    var at = 0;
    function show(n) {
      at = (n + cards.length) % cards.length;
      cards.forEach(function (c, i) {
        var d = (i - at + cards.length) % cards.length;   // 0 is the front card
        c.style.zIndex = String(cards.length - d);
        c.style.transform = d === 0 ? 'rotate(0deg) translateZ(0)'
          : 'translateY(' + (-d * 10) + 'px) scale(' + (1 - d * 0.06) + ') rotate(' + tilts[i] + 'deg)';
        c.style.opacity = d > 2 ? '0' : '1';
        c.setAttribute('aria-hidden', String(d !== 0));
        var link = c.querySelector('a'); if (link) link.tabIndex = d === 0 ? 0 : -1;
      });
      var front = cards[at];
      var place = (front.querySelector('.photo__place') || {}).textContent || 'On the road';
      placeEl.innerHTML = place.split(/\s+/).map(function (w, i) {
        return '<span style="--i:' + i + '">' + w.replace(/</g, '&lt;') + '</span>';
      }).join(' ');
      dateEl.textContent = (front.querySelector('time') || {}).textContent || '';
    }
    stack.querySelectorAll('.photo-stack__nav button')[0].addEventListener('click', function () { show(at - 1); });
    stack.querySelectorAll('.photo-stack__nav button')[1].addEventListener('click', function () { show(at + 1); });
    show(0);
  }

  // Audit form: the services you pick move up into a "picked" row; click one there to put it back
  var picker = document.querySelector('[data-tag-picker]');
  if (picker) {
    var picked = document.createElement('div'), options = document.createElement('div');
    picked.className = 'tag-picker__picked'; options.className = 'tag-picker__options';
    picked.innerHTML = '<span class="tag-picker__empty">Nothing picked yet</span>';
    var tags = [].slice.call(picker.querySelectorAll('.tag'));
    tags.forEach(function (t2) { options.appendChild(t2); });
    picker.appendChild(picked); picker.appendChild(options);
    var emptyNote = picked.querySelector('.tag-picker__empty');
    function place(tag, animate) {
      var on = tag.querySelector('input').checked;
      var home2 = on ? picked : options;
      if (tag.parentNode !== home2) {
        if (on) home2.appendChild(tag);
        else options.insertBefore(tag, tags.slice(tags.indexOf(tag) + 1).find(function (x) { return x.parentNode === options; }) || null);
        if (animate && !reduce) { tag.classList.remove('is-moving'); void tag.offsetWidth; tag.classList.add('is-moving'); }
      }
      emptyNote.hidden = !!picked.querySelector('.tag');
    }
    tags.forEach(function (tag) {
      var box = tag.querySelector('input');
      box.addEventListener('change', function () { place(tag, true); box.focus(); });
    });
    var form = picker.closest('form');
    if (form) form.addEventListener('mp-reset', function () { tags.forEach(function (t2) { place(t2, false); }); });
  }
});
