"use strict";
const root = new URL(document.body.dataset.root, location.href);
const onHome = document.body.dataset.home === "yes";
const imagesrc = new URL("assets/goarena/go-stones.png", root).href;
const sections = Object.keys(window.goChapters);
const chapters = Object.values(window.goChapters);
const pages = chapters.map(g => g.map(p => [p.title, p.image, p.summary]));
const pageURL = (s, i) => new URL(chapters[s][i].url, root).href;
const esc = v => String(v).replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const $ = x => document.getElementById(x),
  pad = x => String(x).padStart(2, '0');
let section = 0,
  current = 3,
  mode = 'deck',
  pointerStart = null,
  handledPointer = false;
const track = $('track'),
  narrow = matchMedia('(max-width:830px)'),
  code = (s, i) => 'GRT' [s] + '.' + pad(i + 1);

function art(n) {
  return '<span class="frame"><span class="photo" style="--x:' + ([-.65, -102, -203.35][n % 3]) + '%;--y:' + ([-.6, -102, -203.4][Math.floor(n / 3)]) + '%"><img alt="" draggable="false"></span></span>'
}

function entry(s, i) {
  return '<a class="entry" href="' + esc(pageURL(s, i)) + '"><span class="tag">' + code(s, i) + '</span>' + pages[s][i][0] + '</a>'
}
$('sections').innerHTML = sections.map((v, s) => '<button onclick="browse(' + s + ')"><span>' + pad(s + 1) + '</span>' + v + '</button>').join('');

function activeNav() {
  [...$('sections').children].forEach((btn, i) => btn.setAttribute('aria-pressed', i === section && mode !== 'list'))
}

function fillPhotos() {
  document.querySelectorAll('.photo img:not([src])').forEach(img => img.src = imagesrc)
}

function render() {
  const group = pages[section];
  track.innerHTML = group.map(([title, n], i) => '<a class="panel" draggable="false" href="' + esc(pageURL(section, i)) + '"><span class="face">' + art(n) + '<span class="cap"><span class="tag">' + code(section, i) + '</span><span class="caption">' + title + '</span></span></span></a>').join('');
  $('steps').innerHTML = group.map(([title], i) => '<button aria-label="Preview ' + title + '" onclick="selectPage(' + i + ')"></button>').join('');
  [...track.children].forEach((el, i) => {
    el.onfocus = () => {
      if (el.matches(':focus-visible')) selectPage(i)
    };
    el.addEventListener('click', e => {
      if (handledPointer && e.detail !== 0) {
        e.preventDefault();
        handledPointer = false;
        return
      }
      if (narrow.matches && i !== current) {
        e.preventDefault();
        selectPage(i)
      }
    })
  });
  track.classList.toggle('few', group.length < 6);
  fillPhotos();
  selectPage(current);
  activeNav()
}

function selectPage(i) {
  const group = pages[section];
  current = (i + group.length) % group.length;
  let p = group[current];
  $('sectionName').textContent = p[0];
  $('blurb').textContent = p[2];
  $('pageCode').textContent = code(section, current);
  $('number').innerHTML = '<b class="red">' + pad(current + 1) + '</b> / ' + pad(group.length);
  [...track.children].forEach((el, j) => {
    let d = j - current;
    if (d > group.length / 2) d -= group.length;
    if (d < -group.length / 2) d += group.length;
    el.style.setProperty('--rot', (Math.sign(current - j) * Math.min(19, Math.abs(current - j) * 6)) + 'deg');
    el.style.setProperty('--distance', d);
    el.classList.toggle('hot', j === current);
    $('steps').children[j].classList.toggle('chosen', j === current);
    el.style.zIndex = 10 - Math.abs(d);
  })
}

function step(dir) {
  selectPage(current + dir)
}
track.addEventListener('pointermove', e => {
  if (narrow.matches || e.pointerType === 'touch' || e.buttons) return;
  const hit = e.target.closest('.panel');
  if (!hit) return;
  const i = [...track.children].indexOf(hit);
  if (i === current) return;
  const box = hit.getBoundingClientRect();
  if (e.clientX >= box.left && e.clientX <= box.right) selectPage(i)
});
track.addEventListener('pointerdown', e => {
  handledPointer = false;
  pointerStart = { x: e.clientX, y: e.clientY };
  if (e.pointerType === 'touch') e.target.setPointerCapture(e.pointerId)
});
track.addEventListener('pointerup', e => {
  if (!pointerStart) return;
  const dx = e.clientX - pointerStart.x;
  const dy = e.clientY - pointerStart.y;
  pointerStart = null;
  if (Math.abs(dx) > 34) {
    handledPointer = true;
    step(dx < 0 ? 1 : -1);
  } else if (narrow.matches && e.pointerType === 'touch' && Math.hypot(dx, dy) < 10) {
    // A touch tap immediately after swiping may arrive without a click event.
    const panel = e.target.closest('.panel');
    if (!panel) return;
    const index = [...track.children].indexOf(panel);
    handledPointer = true;
    if (index === current) location.assign(panel.href);
    else selectPage(index);
  }
});
track.addEventListener('pointercancel', () => {
  pointerStart = null;
});

function display(v) {
  mode = v;
  document.body.dataset.view = v;
  $('home').hidden = v !== 'deck';
  $('list').hidden = v !== 'list';
  $('article').hidden = v !== 'article';
  activeNav();
  window.scrollTo(0, 0)
}


function browse(s, i = 0) {
  const hash = '#group-' + s + '-' + i;
  if (!onHome) {
    location.assign(root.href + hash);
    return
  }
  if (location.hash === hash) route();
  else location.hash = hash;
}

function showList() {
  if (onHome) location.hash = 'all';
  else location.assign(root.href + '#all')
}

function openCurrent() {
  location.assign(pageURL(section, current))
}

function route() {
  if ($('search').open) $('search').close()
  if (!onHome) return;
  if (location.hash === '#all') {
    display('list');
    $('list').innerHTML = '<div class="row"><h1 class="large">All pages</h1><button class="mono" onclick="browse(section,current)">Close ×</button></div><div class="cols">' + sections.map((name, s) => '<div><h2>' + name + '</h2>' + pages[s].map((p, i) => entry(s, i)).join('') + '</div>').join('') + '</div>';
    return
  }
  const match = location.hash.match(/^#group-([0-2])-([0-6])$/);
  if (match && pages[+match[1]][+match[2]]) {
    section = +match[1];
    current = +match[2]
  } else {
    section = 0;
    current = 3
  }
  display('deck');
  render()
}

function reader() {
  mode = 'article';
  document.body.dataset.view = mode;
  $('article').hidden = false;
  const here = location.pathname.replace(/index[.]html$/, '');
  const matches = p => new URL(p.url, root).pathname.replace(/index[.]html$/, '') === here;
  section = chapters.findIndex(group => group.some(matches));
  const navLink = '<a href="' + esc(root.href) + '#all">All pages</a>';
  $('articleNav').innerHTML = navLink;
  if (section >= 0) {
    current = chapters[section].findIndex(matches);
    const part = chapters[section][current],
      key = code(section, current);
    $('backLink').href = root.href + '#group-' + section + '-' + current;
    $('others').innerHTML = '<h3>' + sections[section] + '</h3>' + pages[section].map((p, j) => entry(section, j)).join('');
    const link = $('others').querySelectorAll('.entry')[current];
    link.classList.add('red');
    link.setAttribute('aria-current', 'page');
    $('crumb').textContent = key + ' / ' + sections[section];
    $('rail').innerHTML = art(part.image) + '<span class="mono">' + key + ' / ' + part.title + '</span>';
    const next = chapters[section][current + 1] || chapters[(section + 1) % chapters.length][0];
    $('articleNav').innerHTML = navLink + '<a href="' + esc(new URL(next.url, root).href) + '">Next / ' + next.title + '</a>';
    fillPhotos()
  } else {
    section = 2;
    current = 0
  }
  activeNav();
  document.querySelectorAll('#bodyText .highlight pre').forEach(pre => {
    const copy = document.createElement('button');
    copy.className = 'copy';
    copy.textContent = 'Copy';
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText.trimEnd());
        copy.textContent = 'Copied'
      } catch {
        const range = document.createRange();
        range.selectNodeContents(pre);
        window.getSelection().removeAllRanges();
        window.getSelection().addRange(range);
        copy.textContent = 'Selected'
      }
      setTimeout(() => copy.textContent = 'Copy', 1550)
    };
    pre.parentNode.append(copy)
  });
  if (location.hash) requestAnimationFrame(() => document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView());
}

function toggleGrid() {
  const off = document.body.classList.toggle('plain');
  $('grid').setAttribute('aria-pressed', !off);
  $('display').textContent = off ? 'Grid off' : 'Grid on';
  try {
    sessionStorage.setItem('go-grid', off ? 'off' : 'on')
  } catch {}
}
try {
  if (sessionStorage.getItem('go-grid') === 'off') toggleGrid()
} catch {}
let searchIndex = [];

function results() {
  const q = $('query').value.trim().toLowerCase();
  const hits = pages.map((group, s) => group.map((p, i) => {
    const url = chapters[s][i].url;
    const inPage = searchIndex.some(r => r.location.split('#')[0] === url && r.content.includes(q));
    return inPage || [p[0], p[2], sections[s]].join(' ').toLowerCase().includes(q) ? entry(s, i) : ''
  }).join('')).join('');
  $('results').innerHTML = hits || '<p>No pages found.</p>'
}

function searchPages() {
  $('query').value = '';
  results();
  $('search').showModal();
  $('query').focus();
  if (!searchIndex.length) fetch(new URL('search.json', root)).then(r => r.json()).then(data => {
    searchIndex = (data.items || []).map(r => ({
      location: r.location || '',
      content: (r.title + ' ' + r.text).toLowerCase()
    }));
    results()
  }).catch(() => {})
}
$('query').oninput = results;
$('query').onkeydown = e => {
  if (e.key === 'Enter') $('results').querySelector('a')?.click()
};
$('results').onclick = e => {
  if (e.target.closest('a')) $('search').close()
};
window.onhashchange = route;
document.addEventListener('keydown', e => {
  if ($('search').open) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    searchPages();
    return
  }
  if (e.key === 'Escape' && mode !== 'deck') {
    browse(section, current);
    return
  }
  if (mode !== 'deck' || e.altKey || e.ctrlKey || e.metaKey) return;
  if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
    e.preventDefault();
    step(e.key === 'ArrowRight' ? 1 : -1);
    if (document.activeElement !== document.body) document.activeElement.blur()
  }
  if (e.key === 'Enter' && document.activeElement === document.body) {
    e.preventDefault();
    openCurrent()
  }
});
if (onHome) route();
else reader()
