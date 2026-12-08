// Shared site code: album rendering, persistent player, search.

// ---------- Data helpers ----------
function getAlbums() { return window.ALBUMS || []; }
function findAlbum(id) { return getAlbums().find(a => a.id === id); }

// Deterministic gradient cover when no image is set.
function coverFor(album) {
  if (album.cover) return album.cover;
  let h = 0;
  for (const ch of album.id) h = (h * 31 + ch.charCodeAt(0)) % 360;
  const h2 = (h + 60) % 360;
  const letter = (album.title || "?").trim().charAt(0).toUpperCase();
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='400' height='400'>
    <defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
      <stop offset='0' stop-color='hsl(${h},65%,45%)'/>
      <stop offset='1' stop-color='hsl(${h2},65%,30%)'/>
    </linearGradient></defs>
    <rect width='400' height='400' fill='url(%23g)' rx='24'/>
    <text x='200' y='200' font-family='Arial' font-size='160' font-weight='bold'
      fill='rgba(255,255,255,0.85)' text-anchor='middle' dominant-baseline='central'>${letter}</text>
  </svg>`;
  return "data:image/svg+xml," + encodeURIComponent(svg).replace(/'/g, "%27");
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[c]);
}

// ---------- Player (persists across page loads) ----------
const Player = {
  audio: null,
  queue: [],        // [{title, src, albumTitle, albumId}]
  index: -1,

  init() {
    this.audio = new Audio();
    this.audio.preload = "metadata";
    this.buildBar();
    this.bindAudioEvents();
    // Restore last track
    const saved = sessionStorage.getItem("np");
    if (saved) {
      try {
        const np = JSON.parse(saved);
        if (np.src) {
          this.audio.src = np.src;
          this.updateNowPlaying(np);
          document.getElementById("player").classList.add("visible");
        }
      } catch (e) { /* ignore */ }
    }
  },

  buildBar() {
    if (document.getElementById("player")) return;
    const bar = document.createElement("div");
    bar.id = "player";
    bar.innerHTML = `
      <input type="range" id="seekbar" min="0" max="1000" value="0">
      <div class="row1">
        <div class="controls">
          <button id="btn-prev" title="Previous">&#9198;</button>
          <button id="btn-play" class="big" title="Play/Pause">&#9654;&#65038;</button>
          <button id="btn-next" title="Next">&#9197;</button>
        </div>
        <div class="nowplaying">
          <div class="np-title">Nothing playing</div>
          <div class="np-album"></div>
        </div>
        <div class="times"><span id="t-cur">0:00</span> / <span id="t-dur">0:00</span></div>
        <div class="right">&#128266; <input type="range" id="volume" min="0" max="100" value="80"></div>
      </div>`;
    document.body.appendChild(bar);

    bar.querySelector("#btn-play").addEventListener("click", () => this.togglePlay());
    bar.querySelector("#btn-prev").addEventListener("click", () => this.playOffset(-1));
    bar.querySelector("#btn-next").addEventListener("click", () => this.playOffset(1));
    bar.querySelector("#seekbar").addEventListener("input", e => {
      if (this.audio.duration) this.audio.currentTime = (e.target.value / 1000) * this.audio.duration;
    });
    const vol = bar.querySelector("#volume");
    vol.value = Math.round((this.audio.volume = parseFloat(localStorage.getItem("vol") ?? "0.8")) * 100);
    vol.addEventListener("input", e => {
      this.audio.volume = e.target.value / 100;
      localStorage.setItem("vol", this.audio.volume);
    });
  },

  bindAudioEvents() {
    const a = this.audio;
    a.addEventListener("timeupdate", () => {
      const bar = document.getElementById("seekbar");
      if (bar && a.duration) bar.value = (a.currentTime / a.duration) * 1000;
      const cur = document.getElementById("t-cur");
      if (cur) cur.textContent = fmt(a.currentTime);
      markPlayingRows();
    });
    a.addEventListener("loadedmetadata", () => {
      const dur = document.getElementById("t-dur");
      if (dur) dur.textContent = fmt(a.duration);
    });
    a.addEventListener("play", () => this.setPlayIcon(true));
    a.addEventListener("pause", () => this.setPlayIcon(false));
    a.addEventListener("ended", () => this.playOffset(1));
  },

  setPlayIcon(playing) {
    const b = document.getElementById("btn-play");
    if (b) b.innerHTML = playing ? "&#10074;&#10074;" : "&#9654;&#65038;";
  },

  setQueue(queue, startIndex) {
    this.queue = queue;
    this.play(startIndex);
  },

  play(i) {
    if (i < 0 || i >= this.queue.length) return;
    this.index = i;
    const t = this.queue[i];
    this.audio.src = t.src;
    this.audio.play().catch(() => {});
    this.updateNowPlaying(t);
    sessionStorage.setItem("np", JSON.stringify(t));
    document.getElementById("player").classList.add("visible");
    markPlayingRows();
  },

  playOffset(d) {
    const next = this.index + d;
    if (next >= 0 && next < this.queue.length) this.play(next);
    else if (d === 1 && this.queue.length) this.play(0);
  },

  togglePlay() {
    if (!this.audio.src) return;
    if (this.audio.paused) this.audio.play().catch(() => {});
    else this.audio.pause();
  },

  updateNowPlaying(t) {
    const el = document.querySelector(".np-title");
    const al = document.querySelector(".np-album");
    if (el) el.textContent = t.title;
    if (al) al.textContent = t.albumTitle || "";
    document.title = "\u25B6 " + t.title + " \u2014 " + (document.title.split(" \u2014 ").pop());
  }
};

function fmt(sec) {
  if (!isFinite(sec)) return "0:00";
  const m = Math.floor(sec / 60), s = Math.floor(sec % 60);
  return m + ":" + String(s).padStart(2, "0");
}

function markPlayingRows() {
  const src = Player.audio.currentSrc || Player.audio.src;
  document.querySelectorAll(".tracklist li").forEach(li => {
    const match = src && decodeURIComponent(li.dataset.src) === decodeURIComponent(src.replace(location.href.split("/").slice(0, -1).join("/") + "/", location.origin + "/"));
    li.classList.toggle("playing", !!match || (src && li.dataset.src === Player.audio.getAttribute("src")));
  });
}

// ---------- Home page ----------
function renderHome() {
  const grid = document.getElementById("album-grid");
  const albums = getAlbums();
  if (!albums.length) {
    grid.innerHTML = `<div class="empty-state">No albums yet — edit <code>data/albums.js</code> to add some!</div>`;
    return;
  }
  grid.innerHTML = albums.map(a => `
    <a class="album-card" href="album.html?id=${encodeURIComponent(a.id)}"
       data-search="${esc((a.title + " " + a.artist + " " + (a.genre || "")).toLowerCase())}">
      <img class="art" src="${coverFor(a)}" alt="${esc(a.title)}" loading="lazy">
      <div class="meta">
        <div class="title">${esc(a.title)}</div>
        <div class="artist">${esc(a.artist)}${a.year ? " \u00B7 " + a.year : ""}</div>
      </div>
    </a>`).join("");

  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => {
    const q = search.value.trim().toLowerCase();
    grid.querySelectorAll(".album-card").forEach(c => {
      c.style.display = c.dataset.search.includes(q) ? "" : "none";
    });
  });
}

// ---------- Album page ----------
function renderAlbum() {
  const params = new URLSearchParams(location.search);
  const album = findAlbum(params.get("id"));
  const main = document.getElementById("album-main");
  if (!album) {
    main.innerHTML = `<div class="empty-state">Album not found. <a href="index.html">&larr; Back home</a></div>`;
    return;
  }
  document.title = album.title + " \u2014 Vinyl Shelf";
  main.innerHTML = `
    <a class="back-link" href="index.html">&larr; All albums</a>
    <div class="album-hero">
      <img class="art" src="${coverFor(album)}" alt="${esc(album.title)}">
      <div class="info">
        <div class="sub">${esc(album.artist)}${album.year ? " \u00B7 " + album.year : ""}${album.genre ? " \u00B7 " + esc(album.genre) : ""}</div>
        <h1>${esc(album.title)}</h1>
        <div class="desc">${esc(album.description || "")}</div>
      </div>
    </div>
    <button class="btn" id="play-all">&#9654;&#65038; Play all</button>
    <ul class="tracklist">
      ${album.tracks.map((t, i) => `
        <li data-src="${esc(t.src)}">
          <span class="num">${i + 1}</span>
          <span class="t-title">${esc(t.title)}</span>
          <span class="t-dur">${esc(t.duration || "")}</span>
        </li>`).join("")}
    </ul>`;

  const base = location.href.replace(/\/[^/]*\?.*$/, "/");
  const queue = album.tracks.map(t => ({
    title: t.title,
    src: base + t.src,
    albumTitle: album.title,
    albumId: album.id
  }));

  document.getElementById("play-all").addEventListener("click", () => Player.setQueue(queue, 0));
  main.querySelectorAll(".tracklist li").forEach((li, i) => {
    li.addEventListener("click", () => Player.setQueue(queue, i));
  });
  markPlayingRows();
}

document.addEventListener("DOMContentLoaded", () => {
  Player.init();
  if (document.getElementById("album-grid")) renderHome();
  if (document.getElementById("album-main")) renderAlbum();
});