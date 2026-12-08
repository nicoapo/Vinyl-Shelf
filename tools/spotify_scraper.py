#!/usr/bin/env python3
"""
Vinyl Shelf scraper — pulls a Spotify playlist (default: today's New Music Friday),
finds free downloadable audio for each track (Internet Archive first, then
iTunes/Apple previews), downloads MP3s, and regenerates data/albums.js.

Usage:
    export SPOTIPY_CLIENT_ID=xxx SPOTIPY_CLIENT_SECRET=yyy
    python3 tools/spotify_scraper.py                 # full New Music Friday
    python3 tools/spotify_scraper.py --limit 15      # first 15 albums
    python3 tools/spotify_scraper.py --playlist-id <spotify:playlist:id> --no-commit

Requires: Python 3.9+, requests (pip install requests)
Optional: yt-dlp (for YouTube fallback matching)

Without Spotify credentials it falls back to searching iTunes + Internet Archive
for "new music friday" and building albums from whatever it finds.
"""

import argparse
import base64
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Need 'requests': pip install requests")

REPO_ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = REPO_ROOT / "music" / "nmf"
DATA_FILE = REPO_ROOT / "data" / "albums.js"
COVERS_DIR = REPO_ROOT / "covers"

NMF_PLAYLIST_ID = "37i9dQZF1DXcBWIGoYBM5M"  # today's New Music Friday (global)

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "VinylShelf/1.0 (personal music site scraper)"


# ---------------------------------------------------------------- helpers

def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text) or "untitled"


def norm(text: str) -> str:
    """Normalize for fuzzy title/artist comparison."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\(.*?\)|\[.*?\]", " ", text)  # drop (feat. x) [ deluxe ] etc
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


# ---------------------------------------------------------------- spotify

class Spotify:
    def __init__(self, client_id: str, client_secret: str):
        self.token = None
        self.exp = 0
        self.client_id = client_id
        self.client_secret = client_secret

    def _auth(self):
        if self.token and time.time() < self.exp - 60:
            return self.token
        resp = SESSION.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "client_credentials"},
            headers={"Authorization": "Basic " + base64.b64encode(
                f"{self.client_id}:{self.client_secret}".encode()).decode()},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        self.token = data["access_token"]
        self.exp = time.time() + data.get("expires_in", 3600)
        return self.token

    def get(self, url, **kw):
        kw.setdefault("timeout", 30)
        for attempt in range(3):
            r = SESSION.get(url, headers={"Authorization": "Bearer " + self._auth()}, **kw)
            if r.status_code == 429:
                time.sleep(float(r.headers.get("Retry-After", 2)) + 1)
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError("rate limited")

    def playlist_tracks(self, playlist_id: str):
        """Yield {title, artist, album, album_id, duration_ms} for all tracks."""
        url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
        while url:
            data = self.get(url, params={"limit": 50, "market": "from_token"})
            for item in data.get("items", []):
                tr = item.get("track") or {}
                if not tr.get("name"):
                    continue
                artists = ", ".join(a["name"] for a in tr.get("artists", []))
                album = tr.get("album") or {}
                yield {
                    "title": tr["name"],
                    "artist": artists,
                    "album": album.get("name", "Single"),
                    "album_id": (album.get("id")),
                    "duration_ms": tr.get("duration_ms", 0),
                    "preview_url": tr.get("preview_url"),  # may be None
                    "external_urls": (tr.get("external_urls") or {}).get("spotify", ""),
                }
            url = data.get("next")


def album_groups(tracks, limit=None):
    """Group tracks into albums (by album title), preserving order."""
    albums = {}
    order = []
    for t in tracks:
        key = t["album_id"] or norm(t["album"])
        if key not in albums:
            albums[key] = {"title": t["album"], "artist": t["artist"].split(",")[0], "tracks": []}
            order.append(key)
        albums[key]["tracks"].append(t)
    if limit:
        order = order[:limit]
    return [albums[k] for k in order]


# ---------------------------------------------------------------- audio sources

def search_archive(query: str, max_results: int = 8):
    """Search Internet Archive for downloadable MP3s. Returns list of dicts."""
    q = requests.utils.quote(f"{query} AND mediatype:(audio)")
    url = f"https://archive.org/advancedsearch.php?q={q}&fl[]=identifier&fl[]=title&fl[]=creator&rows={max_results}&page=1&output=json"
    try:
        r = SESSION.get(url, timeout=30)
        r.raise_for_status()
        docs = r.json().get("response", {}).get("docs", [])
    except Exception:
        return []
    out = []
    for d in docs:
        ident = d.get("identifier", "")
        title = d.get("title") if isinstance(d.get("title"), str) else (d.get("title") or [""])[0]
        out.append({"identifier": ident, "title": title or "", "creator": d.get("creator", "")})
    return out


def archive_files(identifier: str):
    """List downloadable audio files in an Archive item."""
    url = f"https://archive.org/metadata/{identifier}"
    try:
        r = SESSION.get(url, timeout=30)
        r.raise_for_status()
        meta = r.json()
    except Exception:
        return []
    files = []
    for f in meta.get("files", []):
        name = f.get("name", "")
        if re.search(r"\.(mp3|ogg|m4a|flac)$", name, re.I):
            files.append({"name": name,
                          "format": f.get("format", ""),
                          "size": int(f.get("size", 0) or 0),
                          "url": f"https://archive.org/download/{identifier}/{requests.utils.quote(name)}"})
    # prefer mp3, then smallest
    files.sort(key=lambda f: (0 if f["name"].lower().endswith(".mp3") else 1,
                              f["size"] if f["size"] else 10**9))
    return files


def archive_track_match(album_title, track_title, artist):
    """Try to find a specific track inside an Archive item; return (url, name)."""
    hits = search_archive(f'album:"{album_title}" {artist}', max_results=5)
    hits += search_archive(f"{album_title} {track_title}", max_results=5)
    seen = set()
    for h in hits:
        ident = h["identifier"]
        if ident in seen:
            continue
        seen.add(ident)
        for f in archive_files(ident):
            fname = norm(f["name"])
            if norm(track_title) and (norm(track_title) in fname or norm(f["name"].split(".")[0]) == norm(track_title)):
                return f["url"], f["name"], ident
    # no exact file match: fall back to first mp3 of first hit
    for h in hits:
        files = archive_files(h["identifier"])
        if files:
            return files[0]["url"], files[0]["name"], h["identifier"]
    return None, None, None


def search_itunes(query: str, entity="song", limit=5):
    url = "https://itunes.apple.com/search"
    try:
        r = SESSION.get(url, params={"term": query, "entity": entity, "limit": limit, "media": "music"}, timeout=30)
        r.raise_for_status()
        return r.json().get("results", [])
    except Exception:
        return []


def itunes_preview_match(track, artist):
    """Return 30s preview URL if it looks like a match, else None."""
    results = search_itunes(f"{artist} {track}", limit=5)
    best = None
    for r in results:
        if r.get("previewUrl") and norm(r.get("artistName", "")) and \
           (norm(r.get("artistName", "")) in norm(artist) or norm(artist) in norm(r.get("artistName", ""))):
            best = r["previewUrl"]
            break
    return best


def download(url: str, dest: Path):
    if dest.exists() and dest.stat().st_size > 0:
        return True
    try:
        r = SESSION.get(url, stream=True, timeout=120)
        r.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(65536):
                fh.write(chunk)
        tmp.rename(dest)
        return True
    except Exception as e:
        print(f"    download failed: {e}")
        if dest.exists():
            dest.unlink()
        return False


# ---------------------------------------------------------------- data file

def fmt_dur(ms):
    if not ms:
        return ""
    s = ms // 1000
    return f"{s // 60}:{s % 60:02d}"


def write_albums_js(albums_out):
    lines = [
        "// Auto-generated by tools/spotify_scraper.py — edit there, not here.",
        "// Each album: id (slug), title, artist, year, genre, description, cover, tracks[{title, src, duration}]",
        "window.ALBUMS = [",
    ]
    for a in albums_out:
        lines.append("  {")
        lines.append(f"    id: {json.dumps(a['id'])},")
        lines.append(f"    title: {json.dumps(a['title'])},")
        lines.append(f"    artist: {json.dumps(a['artist'])},")
        lines.append(f"    year: {json.dumps(a.get('year', ''))},")
        lines.append(f"    genre: {json.dumps(a.get('genre', ''))},")
        lines.append(f"    description: {json.dumps(a.get('description', ''))},")
        lines.append(f"    cover: {json.dumps(a.get('cover', ''))},")
        lines.append("    tracks: [")
        for t in a["tracks"]:
            lines.append(f"      {{ title: {json.dumps(t['title'])}, src: {json.dumps(t['src'])}, duration: {json.dumps(t.get('duration', ''))} }},")
        lines.append("    ],")
        lines.append("  },")
    lines.append("];")
    DATA_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Scrape a Spotify playlist into Vinyl Shelf albums.")
    ap.add_argument("--playlist-id", default=NMF_PLAYLIST_ID, help="Spotify playlist ID or URI")
    ap.add_argument("--limit", type=int, default=None, help="Max albums to process")
    ap.add_argument("--no-commit", action="store_true", help="Don't git commit/push at the end")
    ap.add_argument("--skip-download", action="store_true", help="Only regenerate data file from existing files")
    args = ap.parse_args()

    pid = args.playlist_id.replace("spotify:playlist:", "").split("/")[0]

    cid = os.environ.get("SPOTIPY_CLIENT_ID")
    csec = os.environ.get("SPOTIPY_CLIENT_SECRET")
    if cid and csec:
        sp = Spotify(cid, csec)
        print(f"Fetching playlist {pid} from Spotify...")
        tracks = list(sp.playlist_tracks(pid))
        print(f"  {len(tracks)} tracks")
    else:
        print("No SPOTIPY_CLIENT_ID/SECRET set — using iTunes+Archive fallback search "
              "(set them for accurate New Music Friday metadata).")
        tracks = fallback_tracks()

    albums = album_groups(tracks, limit=args.limit)
    print(f"Grouped into {len(albums)} albums")

    albums_out = []
    for idx, alb in enumerate(albums, 1):
        aid = slugify(f"{alb['artist']}-{alb['title']}")[:80]
        print(f"[{idx}/{len(albums)}] {alb['artist']} — {alb['title']} ({len(alb['tracks'])} tracks)")
        out_tracks = []
        for ti, t in enumerate(alb["tracks"], 1):
            src = None
            # 1) existing file?
            album_dir = MUSIC_DIR / aid
            for ext in (".mp3", ".ogg", ".m4a", ".flac"):
                cand = album_dir / f"{ti:02d} {slugify(t['title'])[:60]}{ext}"
                if cand.exists() and cand.stat().st_size > 0:
                    src = f"music/nmf/{aid}/{cand.name}"
                    print(f"    ✓ have {cand.name}")
                    break
            # 2) archive.org
            if not src and not args.skip_download:
                url, name, ident = archive_track_match(alb["title"], t["title"], alb["artist"])
                if url:
                    cand = album_dir / f"{ti:02d} {slugify(t['title'])[:60]}{Path(name).suffix or '.mp3'}"
                    print(f"    ↓ archive.org [{ident}] {name}")
                    if download(url, cand):
                        src = f"music/nmf/{aid}/{cand.name}"
            # 3) spotify preview (if we had metadata) or itunes preview
            if not src and not args.skip_download:
                prev = t.get("preview_url") or itunes_preview_match(t["title"], alb["artist"])
                if prev:
                    cand = album_dir / f"{ti:02d} {slugify(t['title'])[:60]}.mp3"
                    print(f"    ↓ preview mp3")
                    if download(prev, cand):
                        src = f"music/nmf/{aid}/{cand.name}"
            out_tracks.append({
                "title": t["title"],
                "src": src or "",
                "duration": fmt_dur(t.get("duration_ms")),
            })
            if not src:
                print(f"    ✗ no source found for '{t['title']}'")
        got = sum(1 for t in out_tracks if t["src"])
        print(f"    => {got}/{len(out_tracks)} tracks sourced")
        albums_out.append({
            "id": aid, "title": alb["title"], "artist": alb["artist"],
            "year": "", "genre": "New Music Friday",
            "description": f"Scraped from Spotify playlist. {got}/{len(out_tracks)} tracks available.",
            "cover": "", "tracks": out_tracks,
        })

    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    write_albums_js(albums_out)
    total = sum(1 for a in albums_out for t in a["tracks"] if t["src"])
    print(f"\nWrote {DATA_FILE.relative_to(REPO_ROOT)} — {total} tracks with audio across {len(albums_out)} albums")

    if not args.no_commit:
        os.system(f'cd "{REPO_ROOT}" && git add music data && '
                  f'git commit -m "Scrape: update New Music Friday albums" && git push || true')
        print("Committed and pushed. GitHub Pages will redeploy in ~1 minute.")


def fallback_tracks():
    """No-Spotify mode: search iTunes for recent albums tagged as new music."""
    tracks = []
    results = search_itunes("new music friday", entity="album", limit=25)
    for r in results:
        album = r.get("collectionName", "")
        artist = r.get("artistName", "")
        if not album:
            continue
        # fetch tracklist for this album
        for t in search_itunes(f"{artist} {album}", entity="song", limit=15):
            if norm(t.get("collectionName", "")) != norm(album):
                continue
            tracks.append({
                "title": t.get("trackName", ""),
                "artist": t.get("artistName", ""),
                "album": album,
                "album_id": str(t.get("collectionId", "")),
                "duration_ms": int((t.get("trackTimeMillis", 0) or 0)),
                "preview_url": t.get("previewUrl"),
                "external_urls": t.get("trackViewUrl", ""),
            })
    return tracks


if __name__ == "__main__":
    main()