# Under the Satellites website: how it works

The website in `../website/` is plain HTML, CSS and JavaScript. Upload **the contents of `website/`** to any
web host (an ordinary web hotel, Netlify, GitHub Pages ...). Nothing needs to run on the server.

The pages are generated from one data file, so the menu, footer and facts stay the same on every page.

## Update the site

1. Edit **`tools/site.json`** (all the English text: bio, members, album, gigs, videos, gallery, press facts, links).
   - **New gig:** add a line to `"gigs"`, for example
     `{"date": "2027-06-12", "venue": "Saltfest", "city": "Ekenäs", "with": "with ...", "tickets": "https://..."}`.
     On the next build after its date, a gig moves from *Upcoming* to *Past*, and the hero shows the next one.
     So rebuild and upload after each gig.
   - **Lyrics:** edit the files in `lyrics/arrangements/` (the band's working copies, kept
     on the band's computer and not in this repository). The clean
     `lyrics/NN-title.md` files and the lyrics page are regenerated from them.
   - **Finnish and Swedish:** translations live in `tools/i18n.json`, keyed by the English text. If you change or add
     English text, the build lists what is missing a translation (those show in English until translated).
2. Run: `python3 tools/build.py` (no extra packages needed).
   It writes `index.html`, `lyrics.html`, `press.html` and `rider.html` in English, Finnish (`fi/`) and Swedish (`sv/`),
   plus `404.html`, `robots.txt`, `llms.txt` (and `sitemap.xml` once `site_url` is set). It also re-prints the one-sheet
   and tech rider PDFs in `press/` (needs Google Chrome on a Mac; the build says so if they were not updated).
3. New or replaced photos in `website/images/`? Run `python3 tools/make_webp.py` (needs Pillow) so the
   faster WebP versions are made; the pages fall back to the JPGs otherwise.
4. Run the tests: `npm test` (see the main [`README.md`](../README.md)).
5. Upload `website/`.

Hand edits to the generated `.html` files are overwritten by the next build, so change `site.json` instead.

## When the site gets a domain

Set `"site_url": "https://your-domain"` in `site.json` and rebuild. That adds canonical URLs, absolute share
images (so links show a picture on Facebook/WhatsApp), and a `sitemap.xml`. Then:
- add the site to **Google Search Console** and submit `sitemap.xml`;
- put the link in the Instagram bio, Facebook page, YouTube channel "Links", and the Spotify artist profile;
- add the band to MusicBrainz and Discogs (search engines and music services use them).

## What's where

| Path | What |
|---|---|
| `website/css/style.css` | All styling, one file, sections numbered in the header comment |
| `website/js/site.js` | Mobile menu, photo lightbox, click-to-load YouTube (site works without JS) |
| `website/audio/` | The songs that play in the photo viewer when the visitor turns the sound on |
| `website/fonts/` | Self-hosted fonts (no Google requests, GDPR-friendly) |
| `website/press/` | Press photo zip and one-sheet PDF for bookers |
| `website/images/` | Web-sized images; originals live in `../photos/` |

Privacy/security: the pages set a Content-Security-Policy; Spotify and YouTube are the only third parties, and
YouTube only loads (via youtube-nocookie.com) when a visitor presses play. The exception is iPhone and iPad:
there a video's player loads when it scrolls into view, because Safari needs that to start it on the first tap.
