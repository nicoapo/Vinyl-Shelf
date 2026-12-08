# Vinyl Shelf 🎵

**A tiny, dependency-free website for streaming the music you own.**

Drop your audio files in a folder, describe them in one data file, and you get a clean album browser with a persistent audio player — hosted free on GitHub Pages. No build step, no frameworks, no accounts.

[**Live demo →**](#) *(add your Pages URL here after first deploy)*

## Features

- 🏠 Album grid home page with instant search
- 💿 Per-album pages with track listings and "Play all"
- ▶️ Sticky player bar (play/pause, next/prev, seek, volume) that keeps playing while you browse
- 🎨 Auto-generated gradient covers for albums without artwork
- 📱 Responsive, dark-themed, zero dependencies

## Quick start

1. **Fork** this repo (or click *Use this template*).
2. **Upload your music** to `music/<album-folder>/` — GitHub web UI: *Add file → Upload files*.
3. **Edit `data/albums.js`** — copy a placeholder album block and fill in your title, artist, year, description, and track paths. This is the only file you normally touch.
4. **Enable GitHub Pages**: *Settings → Pages → Source: Deploy from a branch → main / root*.
5. Your site goes live at `https://<your-username>.github.io/<repo-name>/`.

## How it's organized

| Path | Purpose |
|---|---|
| `data/albums.js` | **Your library** — albums, tracks, covers. Edit this. |
| `music/` | Your audio files, one subfolder per album |
| `covers/` | Optional album artwork (auto-generates if missing) |
| `js/site.js` | Player + rendering logic |
| `css/style.css` | Styling (theme colors are CSS variables at the top) |
| `index.html` / `album.html` | The two pages |

## Tips

- Browser streaming works best with **MP3 (~192 kbps)** or **AAC/M4A**.
- GitHub repos are comfortable up to ~1 GB. For larger libraries, use free object storage (Cloudflare R2, Backblaze B2) and put full `https://` URLs in the `src` fields of `data/albums.js` — everything keeps working.
- Want a different name/brand? Search for "My Music" in the HTML files and CSS variables in `css/style.css`.

## Contributing

PRs welcome — bug fixes, styling, new player features. If you fork it to run your own shelf, I'd love to see it.

## License

MIT — use it, fork it, make it yours.