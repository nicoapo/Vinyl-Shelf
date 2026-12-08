Put your audio files here, one subfolder per album, e.g.:

  music/
    example-one/
      01.mp3
      02.mp3
    my-real-album/
      01-track-name.mp3

Then edit data/albums.js to list your albums and tracks.
Tip: use MP3 (~192 kbps) or M4A/AAC for browser streaming.
GitHub keeps repos under 1 GB comfortably — for a big library,
consider a free Cloudflare R2 / Backblaze B2 bucket and put
full URLs in the "src" fields of data/albums.js.