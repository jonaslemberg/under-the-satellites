# Under the Satellites: band website

The website of Under the Satellites, an indie rock band from Finland: [underthesatellites.com](https://underthesatellites.com)

It is plain HTML, CSS and JavaScript in English, Finnish and Swedish. Nothing runs on the server.
All pages are generated from one data file by one Python script, with no extra packages.

## What it does

- **One data file.** Bio, members, gigs, videos, gallery and press facts live in `tools/site.json`.
  The menu, footer and facts stay the same on every page.
- **Three languages.** English is the source. Finnish and Swedish translations are in `tools/i18n.json`,
  keyed by the English text. The build lists anything that is missing a translation.
- **Gigs sort themselves.** On the next build after its date, a gig moves from upcoming to past and
  the front page shows the next one.
- **Press kit.** The build prints a one-sheet and a tech rider as PDF in all three languages.
- **Fast and private.** Self-hosted fonts, WebP images with JPG fallback, a Content-Security-Policy,
  and YouTube loads only when a visitor presses play (on iPhone and iPad a little earlier, when a video
  scrolls into view, because Safari there needs that to start a video on the first tap).
- **Works without JavaScript.** The script adds the mobile menu, the photo lightbox and the video player.

## Folders

| Folder | What's in it |
|---|---|
| `website/` | The finished site, as it is served |
| `tools/` | The build script and the site data: see [`tools/README.md`](tools/README.md) |
| `lyrics/` | The lyrics to the 11 songs on *Recollections*, as shown on the lyrics page |
| `tests/` | Tests that open the site as a phone, a tablet and a computer would |
| `firebase.json` | Hosting settings (cache and security headers) |

## Build

```
python3 tools/build.py
```

Needs Python 3 and nothing else. Google Chrome is used to print the PDFs.

## Tests

```
npm install
npx playwright install webkit chromium
npm test
```

The first two lines are needed once. The tests open the site in `website/` on an iPhone, an iPad
(both with Safari's engine) and a desktop browser, and check the menu, the photo viewer, the videos,
every page in all three languages, and that no link or file is missing. Nothing is fetched from the
internet: YouTube and Spotify are replaced by stand-ins. Run them after a build, before publishing.

They need Node.js. The site itself still needs nothing but Python to build.

The tests cannot tell whether a real iPhone starts a video with sound on the first tap. Check that
on a phone after changing the video code in `website/js/site.js`.

## Rights

© Under the Satellites. All rights reserved.

The songs, lyrics, recordings, photos and texts belong to the band and the photographers
(Satu Alhojärvi, Jutta K and others credited on the site). Please ask before using them: booking@underthesatellites.com

The fonts are Inter and Josefin Sans (SIL Open Font License). The brand icons are from Simple Icons (CC0).
