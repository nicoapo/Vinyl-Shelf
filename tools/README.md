# New Music Friday scraper

`tools/spotify_scraper.py` pulls a Spotify playlist (default: today's **New Music Friday**),
finds free downloadable audio for each track, downloads MP3s into `music/nmf/`, and
regenerates `data/albums.js` so the site updates automatically.

## Audio sources (in order of preference)

1. **Internet Archive** — full-length legal MP3 uploads, matched by album/track/artist. No key needed.
2. **Preview MP3s** — Spotify's own 30s previews when available, otherwise iTunes/Apple
   30-second previews (matched by artist+title, no key needed).
3. *(Optional)* **YouTube** — if you have `yt-dlp` + ffmpeg installed, the script's
   archive/iTunes misses are the best candidates for a YouTube fallback (see TODO below).

> Note: full-length tracks from major artists are mostly *not* freely licensed, so expect a
> mix of full tracks (indie labels on Archive.org) and 30s previews (major labels).
> That's the honest trade-off of a $0 music shelf.

## Setup (one-time, ~2 minutes)

1. Go to https://developer.spotify.com/dashboard → log in → **Create app**
   - Name: anything (e.g. "vinyl-shelf"), redirect URI: `http://localhost/` , check "Web API"
2. Copy the **Client ID** and **Client Secret** from the app page.
3. Install Python 3.9+ and `requests`:
   ```
   pip install requests
   ```
4. Clone the repo and set credentials (they never enter the repo):
   ```
   git clone https://github.com/nicoapo/vinyl-shelf.git && cd vinyl-shelf
   export SPOTIPY_CLIENT_ID="your-id"
   export SPOTIPY_CLIENT_SECRET="your-secret"
   ```

## Running it

```
python3 tools/spotify_scraper.py               # full New Music Friday
python3 tools/spotify_scraper.py --limit 10    # just the first 10 albums (safe first test)
python3 tools/spotify_scraper.py --no-commit   # test without pushing
python3 tools/spotify_scraper.py --playlist-id 37i9dQZF1DXcBWIGoYBM5M   # any playlist
```

It commits and pushes automatically; GitHub Pages redeploys within ~1 minute.
Re-running is safe — already-downloaded files are skipped.

## Without Spotify credentials

The script falls back to searching iTunes + Internet Archive for "new music friday"
albums directly. You get less accurate metadata, but it works with zero setup.

## TODO / possible extensions

- [ ] YouTube fallback via `yt-dlp` for tracks missing everywhere else
- [ ] Cover art download from Spotify/iTunes into `covers/`
- [ ] Weekly GitHub Action to refresh the playlist automatically
- [ ] Cloudflare R2 / Backblaze sync if the library outgrows GitHub's size comfort zone