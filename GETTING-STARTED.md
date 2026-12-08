# Vinyl Shelf

A tiny, dependency-free website for streaming the music you own.

**Add your music** in `data/albums.js` and `music/`, then enable GitHub Pages and you're live. Full instructions in the README.

## Add your music (3 steps)

1. **Upload audio files** — GitHub web UI: *Add file → Upload files* → put them
   in `music/<album-folder>/`. (Or use GitHub Desktop / git.)
2. **Edit `data/albums.js`** — copy one of the placeholder album blocks, change
   the `id`, `title`, `artist`, `year`, `description`, and `tracks`. Each track
   needs a `title` and `src` path like `music/my-album/01.mp3`.
3. **Commit** — the site updates automatically.

Covers are optional: drop images in `covers/` and set `cover` in the album, or
leave it out and the site generates a nice gradient letter cover.

## Turn on GitHub Pages (one time)

1. Go to **Settings → Pages** in this repository.
2. Under *Build and deployment → Source*, choose **Deploy from a branch**.
3. Branch: **main**, folder: **/ (root)** → Save.
4. Your site appears at `https://<your-username>.github.io/vinyl-shelf/`
   (may take a minute the first time).

## Tips

- Browser streaming works best with **MP3 (192 kbps)** or **AAC/M4A**.
- GitHub repos are fine up to ~1 GB. If your library grows past that, use a
  free object store (Cloudflare R2, Backblaze B2) and put full `https://` URLs
  in the `src` fields — everything else keeps working.
- To change the site name, edit the "♫ Vinyl Shelf" text in both HTML files.