// ============================================================
// YOUR MUSIC LIBRARY — EDIT THIS FILE
// Add/edit/remove albums and tracks here. No other file needs
// to change. Each track's "src" is the path to your audio file
// (put your files in the "music/" folder of this repository).
// "cover" is optional — put an image in covers/ and set its path.
// ============================================================

window.ALBUMS = [
  {
    id: "example-one",
    title: "Example Album",
    artist: "Your Name",
    year: 2024,
    genre: "Pop",
    cover: "covers/example-one.jpg", // optional; delete this line for a generated cover
    description: "Replace this description with your own. Click an album on the home page to open it.",
    tracks: [
      { title: "Track One", src: "music/example-one/01.mp3", duration: "3:24" },
      { title: "Track Two", src: "music/example-one/02.mp3", duration: "2:58" },
      { title: "Track Three", src: "music/example-one/03.mp3", duration: "4:11" }
    ]
  },
  {
    id: "example-two",
    title: "Second Album",
    artist: "Your Name",
    year: 2023,
    genre: "Rock",
    cover: "",
    description: "Another placeholder album. Delete the placeholder albums once you add your own.",
    tracks: [
      { title: "Song A", src: "music/example-two/a.mp3", duration: "3:05" },
      { title: "Song B", src: "music/example-two/b.mp3", duration: "3:47" }
    ]
  }
];