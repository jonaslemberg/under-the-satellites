#!/usr/bin/env python3
"""Build the Under the Satellites website in English (root), Finnish (/fi/) and Swedish (/sv/).

Reads   tools/site.json             all site content, in English
        tools/i18n.json             Finnish and Swedish translations, keyed by the English text
        lyrics/arrangements/*.md    the band's working lyric files (lyrics are never translated)
Writes  website/{,fi/,sv/}index.html, lyrics.html, press.html, rider.html
        website/404.html, robots.txt, sitemap.xml (when site_url is set)
        website/press/*-one-sheet*.pdf and *-tech-rider*.pdf (one per language, needs Google Chrome)
        lyrics/NN-title.md          clean, publishable lyrics

Usage:  python3 tools/build.py
No third-party packages needed. Upload the contents of website/ to any web server.
If a text has no translation yet, the build prints it and falls back to English.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "website"
LYRICS = ROOT / "lyrics"
DATA = json.loads((ROOT / "tools" / "site.json").read_text(encoding="utf-8"))
I18N = json.loads((ROOT / "tools" / "i18n.json").read_text(encoding="utf-8"))
ICONS = json.loads((ROOT / "tools" / "icons.json").read_text(encoding="utf-8"))   # brand glyphs from Simple Icons (CC0)
TODAY = dt.date.today()
LANGS = ["en", "fi", "sv"]
LANG_NAMES = {"en": "English", "fi": "Suomi", "sv": "Svenska"}
LOCALES = {"en": "en_GB", "fi": "fi_FI", "sv": "sv_FI"}
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "sv": "jan. feb. mars apr. maj juni juli aug. sep. okt. nov. dec.".split()}

esc = html.escape
LANG = "en"                       # the language currently being built
MISSING: dict[str, list[str]] = {}


def _(text: str) -> str:
    """Translate an English text into the current language (falls back to English)."""
    if LANG == "en" or not text:
        return text
    found = I18N.get(LANG, {}).get(text)
    if found is None:
        MISSING.setdefault(LANG, [])
        if text not in MISSING[LANG]:
            MISSING[LANG].append(text)
        return text
    return found


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "").replace("’", "")).strip("-")


def ext(url: str, label: str, cls: str = "") -> str:
    """An external link that opens in a new tab."""
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{esc(url)}" target="_blank" rel="noopener">{label}</a>'


def nice_date(iso: str) -> str:
    y, m, d = (iso.split("-") + [None, None])[:3]
    if LANG == "fi":
        return f"{int(d)}.{int(m)}.{y}" if d else (f"{int(m)}/{y}" if m else y)
    months = MONTHS.get(LANG, MONTHS["en"])
    if d:
        return f"{int(d)} {months[int(m) - 1]} {y}"
    return f"{months[int(m) - 1]} {y}" if m else y


def asset_version(path: str) -> str:
    """Short content hash, so browsers fetch a changed stylesheet or script instead of a cached one."""
    return hashlib.md5((SITE / path).read_bytes(), usedforsecurity=False).hexdigest()[:8]


def lang_dir(lang: str) -> str:
    return "" if lang == "en" else f"{lang}/"


def page_href(page: str, lang: str) -> str:
    """Relative link from the current language folder to `page` in `lang`."""
    up = "" if LANG == "en" else "../"
    return f"{up}{lang_dir(lang)}{page}"


def absolute(page: str, lang: str) -> str:
    base = DATA["site_url"].rstrip("/")
    return f"{base}/{lang_dir(lang)}{'' if page == 'index.html' else page}"


def pdf(kind: str) -> str:
    suffix = "" if LANG == "en" else f"-{LANG}"
    return f"press/under-the-satellites-{kind}{suffix}.pdf"


# ---------------------------------------------------------------- page shell

CSP = ("default-src 'self'; img-src 'self' data: https://i.ytimg.com; style-src 'self'; script-src 'self'; font-src 'self'; "
       "frame-src https://open.spotify.com https://www.youtube-nocookie.com; base-uri 'self'; form-action 'self'")

NAV = [("Bio", "#bio"), ("Gigs", "#gigs"), ("Band", "#members"), ("Photos", "#gallery"), ("Videos", "#videos"),
       ("Music", "#music"), ("Lyrics", "lyrics.html"), ("Press", "press.html"), ("Booking", "#booking")]


def head(title: str, description: str, page: str, image: str, extra: str = "") -> str:
    base = DATA["site_url"].rstrip("/")
    seo = ""
    if page == "404.html":
        seo = '\n  <meta name="robots" content="noindex">'
    elif base:
        seo = f'\n  <link rel="canonical" href="{esc(absolute(page, LANG))}">\n  <meta property="og:url" content="{esc(absolute(page, LANG))}">'
        seo += "".join(f'\n  <link rel="alternate" hreflang="{l}" href="{esc(absolute(page, l))}">' for l in LANGS)
        seo += f'\n  <link rel="alternate" hreflang="x-default" href="{esc(absolute(page, "en"))}">'
    image_url = f"{base}/{image}" if base else image
    return f"""<!DOCTYPE html>
<html lang="{LANG}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">{seo}
  <meta property="og:type" content="website">
  <meta property="og:locale" content="{LOCALES[LANG]}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="{esc(image_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#050b0c">
  <link rel="icon" href="images/favicon-32.png" sizes="32x32">
  <link rel="apple-touch-icon" href="images/apple-touch-icon.png">
  <link rel="preload" href="fonts/josefin-sans-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="css/style.css?v={asset_version('css/style.css')}">{extra}
  <script src="js/site.js?v={asset_version('js/site.js')}" defer></script>
</head>"""


def header(page: str, current: str = "") -> str:
    on_home = page == "index.html"
    links = []
    for label, href in NAV:
        url = href if href.endswith(".html") else ("" if on_home else "index.html") + href
        cur = ' aria-current="page"' if label == current else ""
        links.append(f'        <a href="{url}"{cur}>{_(label)}</a>')
    target = "index.html" if page == "404.html" else page
    switch = " ".join(
        f'<a href="{page_href(target, l)}" hreflang="{l}" lang="{l}"'
        + (' aria-current="true"' if l == LANG else "") + f' title="{LANG_NAMES[l]}">{l.upper()}</a>'
        for l in LANGS)
    return f"""<body>
  <a class="skip-link" href="#main">{_("Skip to content")}</a>

  <header class="site-header">
    <div class="wrap">
      <a class="brand" href="{'#main' if on_home else 'index.html'}">{esc(DATA['band'])}</a>
      <nav class="lang-switch" aria-label="{esc(_('Language'))}">{switch}</nav>
      <button class="nav-toggle" type="button" aria-controls="site-nav" aria-expanded="false" aria-label="{esc(_('Open menu'))}"
              data-label-open="{esc(_('Open menu'))}" data-label-close="{esc(_('Close menu'))}">☰</button>
      <nav class="nav" id="site-nav" aria-label="{esc(_('Main'))}">
{chr(10).join(links)}
        <span class="lang-switch lang-switch--menu">{switch}</span>
      </nav>
    </div>
  </header>
"""


def footer(home_link: bool = False, social_links: bool = True) -> str:
    """social_links=False on the front page, where the Follow block with the same links sits right above the footer."""
    L = DATA["links"]
    social = " · ".join([ext(L["instagram"], "Instagram"), ext(L["facebook"], "Facebook"),
                         ext(L["youtube"], "YouTube"), ext(L["spotify_artist"], "Spotify")])
    home = f' · <a href="index.html">{_("Home")}</a>' if home_link else ""
    return f"""
  <footer class="site-footer">
    <div class="wrap">
      <p>© {TODAY.year} {esc(DATA['band'])}</p>
      {f'<p>{social}{home}</p>' if social_links else ''}
    </div>
  </footer>
"""


# ---------------------------------------------------------------- shared snippets

def booking_contact() -> str:
    """Booking line: name, email and phone when set, otherwise social DMs."""
    L, P = DATA["links"], DATA["press"]
    if not P.get("email"):
        return _("Message the band on {instagram} or {facebook}").format(
            instagram=ext(L["instagram"], "Instagram"), facebook=ext(L["facebook"], "Facebook"))
    parts = [esc(P["contact_name"])] if P.get("contact_name") else []
    parts.append(f'<a href="mailto:{esc(P["email"])}">{esc(P["email"])}</a>')
    if P.get("phone"):
        parts.append(f'<a href="tel:{esc(P["phone"])}">{esc(P.get("phone_display", P["phone"]))}</a>')
    return "".join(f'<span class="contact-item">{part}</span>' for part in parts)


def facts_list(indent: str) -> str:
    return "\n".join(f"{indent}<div><dt>{esc(_(k))}</dt><dd>{esc(_(v))}</dd></div>" for k, v in DATA["press"]["facts"])


def cd_mailto() -> str:
    subject = quote(_("{title} CD order").format(title=DATA["album"]["title"]))
    body = quote(_("Hi! I'd like to order the Recollections CD (20 € incl. postage).") + "\n\n"
                 + _("Name:") + "\n" + _("Address:") + "\n" + _("Number of CDs:") + "\n")
    return f"mailto:{DATA['press']['email']}?subject={subject}&amp;body={body}"


# ---------------------------------------------------------------- home page sections

def section_hero() -> str:
    gigs = sorted(DATA["gigs"], key=lambda g: g["date"])
    nxt = [g for g in gigs if g["date"] >= TODAY.isoformat()]
    g, label = (nxt[0], _("Next show")) if nxt else (gigs[-1], _("Latest show"))
    return f"""
    <div class="hero">
      <picture>
        <source type="image/webp" srcset="images/hero-1200.webp 1200w, images/hero.webp 2048w" sizes="100vw">
        <img class="hero-bg" srcset="images/hero-1200.jpg 1200w, images/hero.jpg 2048w" sizes="100vw" src="images/hero.jpg" alt="" width="2048" height="1365" fetchpriority="high">
      </picture>
      <div class="hero-content">
        <h1 class="wordmark"><span>Under</span> <span class="the">the</span> <span>Satellites</span></h1>
        <p class="tagline">{esc(_(DATA['tagline']))}</p>
        <div class="actions">
          <a class="btn btn--solid" href="#booking">{_('Book us')}</a>
          {ext(DATA['links']['spotify_artist'], _('Listen on Spotify'), 'btn')}
          <a class="btn" href="#videos">{_('Watch live videos')}</a>
        </div>
        <p class="latest"><a href="#gigs">{label}: {nice_date(g['date'])} · {esc(g['venue'])}, {esc(_(g['city']))}</a></p>
      </div>
    </div>
"""


def section_bio() -> str:
    b = DATA["bio"]
    paras = "\n".join(f"          <p>{_(p)}</p>" for p in b["paragraphs"])
    quote_block = ""
    if b.get("quote"):  # an outside quote about the band; leave "quote" empty in site.json to drop it
        quote_block = f"""          <blockquote class="press">
            <p>{_('“{quote}”').format(quote=esc(_(b['quote'])))}</p>
            <cite>{esc(_(b['quote_source']))}</cite>
          </blockquote>"""
    return f"""
    <section class="section" id="bio" aria-labelledby="bio-title">
      <div class="wrap split">
        <div>
          <p class="kicker">{_('Bio')}</p>
          <h2 id="bio-title">{esc(_(b['heading']))}</h2>
          <p class="lead">{_(b['lead'])}</p>
{paras}
{quote_block}
          <p class="note"><span class="label">{_('Inspired by')}</span>{esc(b['influences'])}</p>
        </div>
        <figure>
          <a class="shot" href="{b['photo']}" data-group="band" data-credit="{esc(_(b['photo_caption']))}"><img src="{b['photo']}" alt="{esc(_(b['photo_alt']))}" width="1600" height="1036" decoding="async"></a>
          <figcaption>{esc(_(b['photo_caption']))}</figcaption>
        </figure>
      </div>
    </section>
"""


def section_videos() -> str:
    v = DATA["videos"]
    cards = "\n".join(f"""          <a class="video" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener" data-id="{vid}" aria-label="{esc(_('Play {title} (live) on YouTube').format(title=t))}">
            <img src="images/videos/{vid}.jpg" alt="" width="960" height="540" loading="lazy" decoding="async">
            <span class="play" aria-hidden="true"></span>
            <span class="title">{esc(t)}</span>
          </a>""" for vid, t in v["items"])
    return f"""
    <section class="section" id="videos" aria-labelledby="videos-title">
      <div class="wrap">
        <p class="kicker">{_('Video')}</p>
        <h2 id="videos-title">{esc(_(v['heading']))}</h2>
        <p>{esc(_(v['intro']))}</p>
        <div class="videos">
{cards}
        </div>
        <p class="credits">{ext(DATA['links']['youtube'], _('More on YouTube'))}</p>
      </div>
    </section>
"""


def producer_link(text: str) -> str:
    """Link the producer's name (first mention in `text`) to his own music, when a URL is set."""
    a = DATA["album"]
    if not a.get("producer_url"):
        return text
    return text.replace(esc(a["producer"]), ext(a["producer_url"], esc(a["producer"])), 1)


def album_credits() -> str:
    a = DATA["album"]
    people = "\n".join(f"              <div><dt>{esc(_(k))}</dt><dd>{producer_link(esc(v))}</dd></div>" for k, v in a["personnel"])
    rows = []
    for t, _len in a["tracks"]:
        c = a["track_credits"][t]
        extra = "; " + _("synthesizer: {name}").format(name=esc(c["synth"])) if c.get("synth") else ""
        rows.append(f"              <li><strong>{esc(t)}</strong> ({esc(c['writers'])}). "
                    f"{_('Guitar: {names}').format(names=esc(c['guitar']))}{extra}</li>")
    return f"""<details class="credits-box">
            <summary>{_('Album credits')}</summary>
            <dl class="facts-list">
{people}
            </dl>
            <ol class="credit-list">
{chr(10).join(rows)}
            </ol>
            <p class="small">{esc(_(a['thanks']))} {_('Catalogue number {number}.').format(number=esc(a['catalog']))}</p>
          </details>"""


def section_music() -> str:
    a = DATA["album"]
    total = sum(int(length.split(":")[0]) * 60 + int(length.split(":")[1]) for _title, length in a["tracks"])
    rows = "\n".join(f'            <li><a href="lyrics.html#{slug(t)}">{esc(t)}</a><span class="time">{d}</span></li>'
                     for t, d in a["tracks"])
    radio_note = f'          <p class="note">{_(a["radio_note"])}</p>' if a.get("radio_note") else ""
    cd = a.get("cd") and DATA["press"].get("email")
    cd_button = f'<a class="btn" href="{cd_mailto()}">{_("Order the CD")}</a>' if cd else ""
    email_link = f'<a href="{cd_mailto()}">{esc(DATA["press"]["email"])}</a>' if cd else ""
    cd_note = (f'<p class="small cd-note">{esc(_(a["cd"]["text"]))} {_("Order by email: {email}.").format(email=email_link)}</p>'
               if cd else "")
    return f"""
    <section class="section" id="music" aria-labelledby="music-title">
      <div class="wrap split split--reverse">
        <figure>
          <img src="{a['cover']}" alt="{esc(_('Cover of {title} by {band}: an underwater forest in teal light').format(title=a['title'], band=DATA['band']))}" width="1000" height="1000" loading="lazy" decoding="async">
        </figure>
        <div>
          <p class="kicker">{_('Music')}</p>
          <h2 id="music-title">{esc(a['title'])}</h2>
          <p>{producer_link(esc(_(a['blurb'])))}</p>
{radio_note}
          <p class="facts">{_('{n} tracks').format(n=len(a['tracks']))} · {total // 60}:{total % 60:02d} · {a['released'][:4]}</p>
          <ol class="tracklist">
{rows}
          </ol>
          <div class="actions">
            {ext(DATA['links']['spotify_album'], _('Stream {title}').format(title=esc(a['title'])), 'btn')}
            {cd_button}
          </div>
          {cd_note}
          {album_credits()}
        </div>
      </div>
      <div class="wrap">
        <a class="embed-facade" href="{esc(DATA['links']['spotify_artist'])}" target="_blank" rel="noopener" data-embed="{esc(DATA['links']['spotify_embed'])}" data-title="{esc(DATA['band'])} – Spotify" data-height="352">
          <img src="{a['cover']}" alt="" width="1000" height="1000" loading="lazy" decoding="async">
          <span><strong>{_('Play on Spotify')}</strong><span class="small">{_('Loads the Spotify player (Spotify may set cookies)')}</span></span>
        </a>
      </div>
    </section>
"""


def gig_item(g: dict) -> str:
    links = " · ".join(ext(u, _(l)) if u.startswith("http") else f'<a href="{esc(u)}">{_(l)}</a>'
                       for l, u in g.get("links", []))
    tickets = ext(g["tickets"], _("Tickets"), "btn") if g.get("tickets") else ""
    meta = f' <span class="meta">· {esc(_(g["city"]))}</span>'
    if g.get("with"):
        meta += f' <span class="meta">· {esc(_(g["with"]))}</span>'
    url = DATA.get("venues", {}).get(g["venue"])
    if isinstance(url, dict):  # a venue site with language versions
        url = url.get(LANG) or url["en"]
    venue = ext(url, esc(g["venue"])) if url else esc(g["venue"])
    return f"""          <li class="gig">
            <time datetime="{g['date']}">{nice_date(g['date'])}</time>
            <div><span class="venue">{venue}</span>{meta}</div>
            <span class="links">{tickets or links}</span>
          </li>"""


def section_gigs() -> str:
    gigs = sorted(DATA["gigs"], key=lambda g: g["date"], reverse=True)
    upcoming = [g for g in gigs if g["date"] >= TODAY.isoformat()][::-1]   # soonest first
    past = [g for g in gigs if g["date"] < TODAY.isoformat()]
    recent, earlier = past[:5], past[5:]      # the five latest are shown; the rest open with a click
    earlier_html = (f'''
        <details class="more-gigs">
          <summary>{_('Earlier gigs ({n})').format(n=len(earlier))}</summary>
          <ul class="gigs">
{chr(10).join(gig_item(g) for g in earlier)}
          </ul>
        </details>''' if earlier else "")
    up_html = (f'<ul class="gigs">\n{chr(10).join(gig_item(g) for g in upcoming)}\n        </ul>' if upcoming else
               '<div class="empty"><p>' + "".join(f'<span class="line">{x}</span> ' for x in re.split(r"(?<=[.!?]) ", _(DATA["booking_note"]))) + "</p><p>"
               + _('<a href="#booking">Get in touch</a> or see the <a href="press.html">press kit</a>.') + "</p></div>")
    return f"""
    <section class="section" id="gigs" aria-labelledby="gigs-title">
      <div class="wrap">
        <p class="kicker">{_('Live')}</p>
        <h2 id="gigs-title">{_('Gigs')}</h2>

        <h3>{_('Upcoming')}</h3>
        {up_html}

        <h3>{_('Past')}</h3>
        <ul class="gigs">
{chr(10).join(gig_item(g) for g in recent)}
        </ul>{earlier_html}
      </div>
    </section>
"""


def music_attrs(m) -> str:
    """The song a group of photos plays in the viewer, carried on each of its photo links."""
    return f' data-music="{esc(m["file"])}" data-music-title="{esc(m["title"])}"' if m else ""


def section_members() -> str:
    cards = []
    mp = DATA["members_photos"]   # where and when the member photos were taken, shown in the lightbox
    taken = f"{mp['venue']}, {_(mp['city'])}, {nice_date(mp['date'])}"
    for m in DATA["members"]:
        note = ""
        if m.get("note"):
            text = esc(_(m["note"]))
            if m.get("note_link"):
                text = text.replace(esc(m["note_link"][0]), ext(m["note_link"][1], esc(m["note_link"][0])), 1)
            note = f'\n            <p class="small">{text}</p>'
        cards.append(f"""          <article class="member">
            <a class="shot" href="{m['photo']}" data-group="members"{music_attrs(mp.get('music'))} data-credit="{esc(m['name'])} · {esc(_(m['role']))} · {esc(taken)}">
              <img src="{m['photo']}" alt="{esc(_(m['alt']))}" width="800" height="1000" loading="lazy" decoding="async">
            </a>
            <h3>{esc(m['name'])}</h3>
            <p class="role">{esc(_(m['role']))}</p>{note}
          </article>""")
    bp = DATA.get("band_photo")
    band_photo = (f'''        <figure class="band-photo">
          <img src="{bp['src']}" alt="{esc(_(bp['alt']))}" width="{bp['w']}" height="{bp['h']}" loading="lazy" decoding="async">
          <figcaption>{esc(_(bp['caption']))}</figcaption>
        </figure>
''' if bp else "")
    return f"""
    <section class="section" id="members" aria-labelledby="members-title">
      <div class="wrap">
        <p class="kicker">{_('The band')}</p>
        <h2 id="members-title">{_('Members')}</h2>
{band_photo}        <div class="members">
{chr(10).join(cards)}
        </div>
      </div>
    </section>
"""


# Alt-text pattern per venue; a gallery item may name its venue as a sixth value (default: Bar Loose).
ALT_AT = {"Bar Loose": "{subject}, live at Bar Loose, Helsinki", "Käpygrilli": "{subject}, live at Käpygrilli, Helsinki"}


def section_gallery() -> str:
    g = DATA["gallery"]

    def caption(venue: str, by: str) -> str:
        """Lightbox caption: where and when the photo was taken, then who took it."""
        v = g["venues"][venue]
        return f"{venue}, {_(v['city'])}, {nice_date(v['date'])} · {_('Photo: {name}').format(name=by)}"

    shots = "\n".join(
        f'          <a class="shot" href="images/gallery/{n}.jpg"{music_attrs(g.get("music"))} data-credit="{esc(caption(venue, by))}">'
        f'<img src="images/gallery/{n}-thumb.jpg" alt="{esc(_(ALT_AT[venue]).format(subject=_(alt)))}" '
        f'width="{w}" height="{h}" loading="lazy" decoding="async"></a>'
        for n, by, alt, w, h, venue in ((*i, "Bar Loose")[:6] for i in g["items"]))
    return f"""
    <section class="section" id="gallery" aria-labelledby="gallery-title">
      <div class="wrap">
        <p class="kicker">{_('Gallery')}</p>
        <h2 id="gallery-title">{esc(_(g['heading']))}</h2>
        <div class="gallery">
{shots}
        </div>
        <button class="btn gallery-more" type="button" hidden>{_('Show all {n} photos').format(n=len(g['items']))}</button>
        <p class="credits">{esc(_(g['credits']))}</p>
      </div>
    </section>
"""


STAIRS_CAPTION = "Photo: Under the Satellites."


def section_booking() -> str:
    L, P = DATA["links"], DATA["press"]
    buttons = "\n".join(
        f'          <a class="icon-link" href="{esc(u)}" target="_blank" rel="noopener" aria-label="{l}" title="{l}">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[l.lower()]}"/></svg></a>'
        for l, u in [("Instagram", L["instagram"]), ("Facebook", L["facebook"]), ("YouTube", L["youtube"]), ("Spotify", L["spotify_artist"])])
    return f"""
    <section class="section" id="booking" aria-labelledby="booking-title">
      <div class="wrap">
        <p class="kicker">{_('Booking & press')}</p>
        <h2 id="booking-title">{_('Booking')}</h2>
        <div class="press-kit">
          <div>
            <p class="lead"><span class="label">{_('Contact')}</span>{booking_contact()}</p>
            <h3>{_('Short bio')}</h3>
            <p class="short-bio">{esc(_(P['short_bio']))}</p>
            <h3>{_('Downloads')}</h3>
            <ul class="downloads">
              <li><a href="press.html">{_('Full press kit (EPK)')}</a> · <a href="{pdf('one-sheet')}" download>{_('one-sheet (PDF)')}</a></li>
              <li><a href="rider.html">{_('Tech rider & stage plot')}</a> · <a href="{pdf('tech-rider')}" download>PDF</a></li>
              <li><a href="{P['photos_zip']}" download>{_('Press photos, hi-res (zip, {size})').format(size=P['photos_zip_size'])}</a></li>
              <li><a href="{DATA['bio']['photo']}" download>{_('Band photo 2026, photo: Satu Alhojärvi (jpg)')}</a></li>
              <li><a href="{DATA['album']['cover']}" download>{_('Recollections cover (jpg)')}</a></li>
            </ul>
          </div>
          <figure class="booking-photo">
            <a class="shot" href="images/band-stairs.jpg" data-group="stairs" data-credit="{esc(_(STAIRS_CAPTION))}"><img src="images/band-stairs-crop.jpg" alt="{esc(_('The four band members on an outdoor concrete staircase'))}" width="840" height="1050" loading="lazy" decoding="async"></a>
            <figcaption>{esc(_(STAIRS_CAPTION))}</figcaption>
          </figure>
          <dl class="facts-list">
{facts_list('            ')}
          </dl>
        </div>
      </div>
      <div class="wrap follow" id="follow">
        <h3>{_('Follow')}</h3>
        <p>{_('Gig dates, videos and photos are posted here.')}</p>
        <div class="follow-links">
{buttons}
        </div>
      </div>
    </section>
"""


def sound_button() -> str:
    """The viewer's sound button: the song plays along with the photos once the visitor turns it on."""
    songs = [DATA["gallery"].get("music"), DATA.get("members_photos", {}).get("music")]
    m = next((x for x in songs if x), None)
    if not m:
        return ""
    return (f'    <button class="sound" type="button" aria-pressed="false" aria-label="{esc(_("Turn sound on"))}" '
            f'data-label-on="{esc(_("Turn sound on"))}" data-label-off="{esc(_("Turn sound off"))}">'
            '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M4 9v6h4l5 4V5L8 9H4z"/>'
            '<path class="waves" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>'
            '<path class="cross" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M16.5 9.5l5 5M21.5 9.5l-5 5"/></svg>'
            f'<span>{esc(m["title"])}</span></button>\n')


def lightbox() -> str:
    return f"""
  <dialog class="lightbox" tabindex="-1" aria-label="{esc(_('Photo viewer'))}">
    <figure class="stage">
      <div class="track">
        <img class="is-cur" alt="" draggable="false">
        <img class="is-prev" alt="" draggable="false" aria-hidden="true" hidden>
        <img class="is-next" alt="" draggable="false" aria-hidden="true" hidden>
      </div>
      <figcaption></figcaption>
    </figure>
    <div class="bars" aria-hidden="true"></div>
{sound_button()}    <button class="pause" type="button" aria-label="{esc(_('Pause'))}" data-label-pause="{esc(_('Pause'))}" data-label-play="{esc(_('Play'))}"></button>
    <button class="close" type="button" aria-label="{esc(_('Close'))}">×</button>
    <button class="prev" type="button" aria-label="{esc(_('Previous photo'))}">‹</button>
    <button class="next" type="button" aria-label="{esc(_('Next photo'))}">›</button>
  </dialog>
"""


def json_ld() -> str:
    L, a = DATA["links"], DATA["album"]
    data = {
        "@context": "https://schema.org", "@type": "MusicGroup", "name": DATA["band"],
        "description": _(DATA["description"]), "genre": ["Indie rock", "Grunge", "Psychedelic rock"],
        "foundingLocation": {"@type": "Place", "name": "Finland"},
        "sameAs": [L["instagram"], L["facebook"], L["spotify_artist"], L["youtube"]],
        "member": [{"@type": "OrganizationRole", "roleName": m["role"],
                    "member": {"@type": "Person", "name": m["name"]}} for m in DATA["members"]],
        "album": {"@type": "MusicAlbum", "name": a["title"], "datePublished": a["released"], "url": L["spotify_album"],
                  **({"offers": {"@type": "Offer", "price": a["cd"]["price_eur"], "priceCurrency": "EUR",
                                 "description": "CD, postage included, ordered by email"}} if a.get("cd") else {}),
                  "producer": {"@type": "Person", "name": a["producer"]}, "numTracks": len(a["tracks"]),
                  "track": [{"@type": "MusicRecording", "name": t, "position": i + 1,
                             "duration": f"PT{d.split(':')[0]}M{d.split(':')[1]}S",
                             "isrcCode": a["track_credits"][t]["isrc"],
                             "recordingOf": {"@type": "MusicComposition", "name": t,
                                             "composer": [{"@type": "Person", "name": n.strip()}
                                                          for n in a["track_credits"][t]["writers"].split(",")]}}
                            for i, (t, d) in enumerate(a["tracks"])]},
        "event": [{"@type": "MusicEvent", "name": f"{DATA['band']} at {g['venue']}", "startDate": g["date"],
                   "location": {"@type": "Place", "name": g["venue"], "address": g["city"] + ", Finland"}}
                  for g in DATA["gigs"] if g["date"] >= TODAY.isoformat()],
    }
    if DATA["site_url"]:
        data["url"] = absolute("index.html", LANG)
    if DATA["press"].get("email"):
        data["email"] = DATA["press"]["email"]
    if DATA["press"].get("phone"):
        data["telephone"] = DATA["press"]["phone"]
    if not data["event"]:
        del data["event"]
    # "</" is written "<\/" (the same text to a JSON reader), so nothing in the data can end the script element early.
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'\n  <script type="application/ld+json">{payload}</script>'


def build_index() -> str:
    return (head(_(DATA["title"]), _(DATA["description"]), "index.html", DATA["bio"]["photo"], json_ld())
            + header("index.html")
            + '\n  <main id="main">' + section_hero() + section_bio() + section_gigs() + section_members()
            + section_gallery() + section_videos() + section_music() + section_booking()
            + "  </main>\n" + footer(social_links=False) + lightbox() + "</body>\n</html>\n")


# ---------------------------------------------------------------- lyrics

def read_arrangement(title: str) -> list[tuple[str | None, list[str]]]:
    """Parse a working lyric file into (section label, lines) stanzas, dropping arrangement-only notes.

    The working files stay with the band. Without them, the clean lyrics/NN-title.md file is read instead
    (same words, but no section labels, so choruses are not marked).
    """
    working = LYRICS / "arrangements" / f"{slug(title)}.md"
    if working.exists():
        text = working.read_text(encoding="utf-8").split("---", 2)[2]
    else:
        clean = next(LYRICS.glob(f"[0-9][0-9]-{slug(title)}.md")).read_text(encoding="utf-8")
        text = "\n".join(l for l in clean.splitlines() if not re.match(r"^\*.*\*$", l.strip()))
    stanzas, label, lines = [], None, []
    for raw in text.splitlines() + [""]:
        line = raw.strip()
        if line.startswith("# "):
            continue
        if line.startswith("### ") or not line:
            if lines:
                stanzas.append((label, lines))
                lines = []
            if line.startswith("### "):
                label = line[4:]
            continue
        if re.match(r"^X{3,}", line):          # the band's riff/arrangement notation
            continue
        lines.append(line)
    return stanzas


def build_lyrics() -> str:
    live = {t: vid for vid, t in DATA["videos"]["items"]}
    a = DATA["album"]
    index, songs = [], []
    for n, (title, _len) in enumerate(a["tracks"], 1):
        stanzas = read_arrangement(title)
        if LANG == "en":   # clean, publishable Markdown copy of the lyrics (language independent)
            (LYRICS / f"{n:02d}-{slug(title)}.md").write_text(
                f"# {title}\n\n*{DATA['band']}, {a['title']}, track {n}*\n\n"
                + "\n\n".join("  \n".join(ls) for _l, ls in stanzas) + "\n", encoding="utf-8")
        sid = slug(title)
        index.append(f'          <li><a href="#{sid}">{esc(title)}</a></li>')
        watch = (f'\n        <p class="watch">{ext("https://www.youtube.com/watch?v=" + live[title], _("Watch the unplugged version (Grand, 2022) ↗"))}</p>'
                 if title in live else "")
        note = DATA.get("song_notes", {}).get(title)
        about = f'\n        <p class="small writers">{_("Written by {names}").format(names=esc(a["track_credits"][title]["writers"]))}</p>'
        if note:
            about += f'\n        <p class="about"><span class="label">{_("Songwriter’s note")}</span>{esc(_(note))}</p>'
        body = "\n".join(
            f'        <p class="stanza{" chorus" if (lab or "").lower().startswith(("chorus", "refrain")) else ""}">\n'
            + "\n".join(f'          <span class="line">{esc(l)}</span>' for l in ls) + "\n        </p>"
            for lab, ls in stanzas)
        songs.append(f"""      <article class="song" id="{sid}">
        <p class="label">{_('Track {n}').format(n=n)}</p>
        <h2 lang="en">{esc(title)}</h2>{watch}{about}
        <div lang="en">
{body}
        </div>
        <a class="top" href="#songs">{_('Back to tracklist ↑')}</a>
      </article>""")
    desc = _("Lyrics to all {n} songs on {title} ({year}) by {band}, indie rock band from Finland: {songs}.").format(
        n=len(a["tracks"]), title=a["title"], year=a["released"][:4], band=DATA["band"], songs=", ".join(t for t, _l in a["tracks"]))
    return (head(_("{title} lyrics – {band}").format(title=a["title"], band=DATA["band"]), desc, "lyrics.html", a["cover"])
            + header("lyrics.html", current="Lyrics")
            + f"""
  <main id="main">
    <div class="page-head">
      <div class="wrap">
        <h1>{_('Lyrics')}</h1>
        <p>{_('Lyrics to all {n} songs on <em>{title}</em>.').format(n=len(a['tracks']), title=esc(a['title']))}</p>
      </div>
    </div>

    <div class="wrap" id="songs">
      <ol class="song-index">
{chr(10).join(index)}
      </ol>
{chr(10).join(songs)}
    </div>
  </main>
""" + footer(home_link=True) + "</body>\n</html>\n")


# ---------------------------------------------------------------- press kit & rider

def build_press() -> str:
    L, P, B, A = DATA["links"], DATA["press"], DATA["bio"], DATA["album"]
    long_bio = "\n".join(f"        <p>{_(p)}</p>" for p in [B["lead"], *B["paragraphs"]])
    press_quote = ""
    if B.get("quote"):
        press_quote = f"""        <div class="press">
          <p>{_('“{quote}”').format(quote=esc(_(B['quote'])))}</p>
          <cite>{esc(_(B['quote_source']))}</cite>
        </div>"""
    past = sorted((g for g in DATA["gigs"] if g["date"] < TODAY.isoformat()), key=lambda g: g["date"], reverse=True)
    gigs = "\n".join(f'          <li><time datetime="{g["date"]}">{nice_date(g["date"])}</time> {esc(g["venue"])}, {esc(_(g["city"]))}</li>' for g in past)
    videos = " · ".join(ext(f"https://www.youtube.com/watch?v={vid}", esc(t)) for vid, t in DATA["videos"]["items"])
    home = absolute("index.html", LANG) if DATA["site_url"] else ""
    site = (f'<a href="{esc(home)}">{esc(home.replace("https://", "").rstrip("/"))}</a> · ') if home else ""
    album_line = _("{album} on Spotify, produced by {producer}").format(
        album=ext(L["spotify_album"], esc(A["title"]) + " (2017)"), producer=esc(A["producer"]))
    radio_line = _("“Sun” was a challenger on Yle Vega’s {vegatoppen}, January 2018").format(
        vegatoppen=ext(L["vegatoppen"], "Vegatoppen"))
    return (head(_("Press kit – {band}").format(band=DATA["band"]),
                 _("Press kit (EPK) for {band}, indie rock band from Finland: bio, facts, live videos, press photos and booking.").format(band=DATA["band"]),
                 "press.html", B["photo"])
            + header("press.html", current="Press")
            + f"""
  <main id="main" class="press-page">
    <div class="page-head">
      <div class="wrap">
        <p class="kicker">{_('Press kit')}</p>
        <h1>{esc(DATA['band'])}</h1>
        <p class="lead">{esc(_(DATA['tagline']))}</p>
      </div>
    </div>

    <div class="wrap press-grid">
      <div>
        <h2>{_('Short bio')}</h2>
        <p class="short-bio">{esc(_(P['short_bio']))}</p>

{press_quote}

        <h2>{_('Listen & watch')}</h2>
        <ul class="plain">
          <li><span class="label">{_('Album')}</span>{album_line}</li>
          <li><span class="label">{_('Unplugged at Grand, 2022')}</span>{videos}</li>
          <li><span class="label">{_('Radio')}</span>{radio_line}</li>
        </ul>

        <h2 class="no-print">{_('Long bio')}</h2>
        <div class="no-print">
{long_bio}
        </div>
      </div>

      <aside>
        <img src="{B['photo']}" alt="{esc(_(B['photo_alt']))}" width="1600" height="1036" decoding="async">
        <p class="small">{esc(_(B['photo_caption']))}</p>
        <dl class="facts-list">
{facts_list('          ')}
        </dl>
        <h2>{_('Recent stages')}</h2>
        <ul class="plain gig-history">
{gigs}
        </ul>
      </aside>
    </div>

    <div class="wrap">
      <h2>{_('Booking')}</h2>
      <p class="lead">{booking_contact()}</p>
      <p class="print-only">{site}<a href="{esc(L['instagram'])}">Instagram @underthesatellitesband</a> · <a href="{esc(L['facebook'])}">facebook.com/underthesatellites</a> · <a href="{esc(L['youtube'])}">youtube.com/@underthesatellites</a> · {_('Updated {date}').format(date=nice_date(TODAY.isoformat()))}</p>
      <h2 class="no-print">{_('Downloads')}</h2>
      <ul class="downloads no-print">
        <li><a href="{pdf('one-sheet')}" download>{_('One-sheet (PDF, 1 page)')}</a></li>
        <li><a href="rider.html">{_('Tech rider, stage plot & input list')}</a> (<a href="{pdf('tech-rider')}" download>PDF</a>)</li>
        <li><a href="{P['photos_zip']}" download>{_('Press photos, hi-res (zip, {size})').format(size=P['photos_zip_size'])}</a>: {_('band photo by Satu Alhojärvi in print quality (black and white and colour), 3 older band photos, 4 live photos by Jutta K, album cover')}</li>
      </ul>
    </div>
  </main>
""" + footer(home_link=True) + "</body>\n</html>\n")


def stage_plot() -> str:
    """Stage plot as inline SVG, drawn compact (400 wide) so it stays readable on a phone."""
    def person(cx: int, short: str, name: str, role: str, mic: bool) -> str:
        dot = f'<circle class="mic" cx="{cx}" cy="236" r="6"/>' if mic else ""
        return (f'<circle class="person" cx="{cx}" cy="196" r="26"/>{dot}'
                f'<text class="name" x="{cx}" y="201" text-anchor="middle">{_(short)}</text>'
                f'<text class="who" x="{cx}" y="264" text-anchor="middle">{name}</text>'
                f'<text class="sub" x="{cx}" y="281" text-anchor="middle">{_(role)}</text>'
                f'<path class="wedge" d="M{cx - 20} 302 h40 l-6 14 h-28 z"/>')

    def amp(x: int, label: str) -> str:
        return (f'<rect class="box" x="{x}" y="124" width="118" height="30"/>'
                f'<text class="sub" x="{x + 59}" y="144" text-anchor="middle">{_(label)}</text>')

    return f"""<svg class="stage-plot" viewBox="0 0 400 420" role="img" aria-labelledby="plot-title">
  <title id="plot-title">{esc(_('Stage plot seen from the audience: drums back centre, bass and backing vocals (Markus) stage right, vocals and rhythm guitar (Jonas) centre, lead guitar (Kim) stage left'))}</title>
  <rect class="stage" x="8" y="8" width="384" height="334" rx="8"/>
  <text class="hint" x="200" y="30" text-anchor="middle">{_('BACK OF STAGE')}</text>
  <rect class="box" x="125" y="44" width="150" height="62" rx="31"/>
  <text class="name" x="200" y="72" text-anchor="middle">{_('Drums')}</text>
  <text class="sub" x="200" y="91" text-anchor="middle">{_('Emilio · own kit')}</text>
  <path class="wedge" d="M292 55 v40 l14 -6 v-28 z"/>
  {amp(15, 'Bass amp (DI)')}{amp(141, 'Gtr amp (mic)')}{amp(267, 'Gtr amp (mic)')}
  {person(74, 'Bass', 'Markus', 'bass, backing vocal', True)}
  {person(200, 'Vox', 'Jonas', 'lead vocal, guitar', True)}
  {person(326, 'Gtr', 'Kim', 'lead guitar', False)}
  <text class="hint" x="12" y="360">{_('Stage right')}</text>
  <text class="hint" x="388" y="360" text-anchor="end">{_('Stage left')}</text>
  <text class="audience" x="200" y="386" text-anchor="middle">{_('AUDIENCE')}</text>
  <text class="hint" x="200" y="410" text-anchor="middle">{_('● vocal mic   ▭ amp   ⏢ monitor wedge')}</text>
</svg>"""


def build_rider() -> str:
    R = DATA["rider"]
    rows = "\n".join(f"          <tr><td>{i}</td><td>{esc(_(src))}</td><td>{esc(_(mic))}</td><td>{esc(_(note))}</td></tr>"
                     for i, (src, mic, note) in enumerate(R["inputs"], 1))

    def li(items: list[str]) -> str:
        return "\n".join(f"          <li>{esc(_(x))}</li>" for x in items)

    return (head(_("Tech rider – {band}").format(band=DATA["band"]),
                 _("Tech rider, stage plot and input list for {band}.").format(band=DATA["band"]),
                 "rider.html", DATA["bio"]["photo"])
            + header("rider.html", current="Press")
            + f"""
  <main id="main" class="press-page rider">
    <div class="page-head">
      <div class="wrap">
        <p class="kicker">{_('Tech rider')}</p>
        <h1>{esc(DATA['band'])}</h1>
        <p class="lead">{esc(_(R['summary']))}</p>
        <p class="no-print"><span class="label">{_('Contact')}</span>{booking_contact()}</p>
        <p class="small no-print">{_('Updated {date}').format(date=nice_date(TODAY.isoformat()))}</p>
      </div>
    </div>

    <div class="wrap rider-body">
      <h2>{_('Stage plot')}</h2>
      <div class="plot-wrap">{stage_plot()}</div>

      <h2>{_('Input list')}</h2>
      <div class="table-wrap">
      <table class="inputs">
        <thead><tr><th>{_('Ch')}</th><th>{_('Source')}</th><th>{_('Mic / DI')}</th><th>{_('Note')}</th></tr></thead>
        <tbody>
{rows}
        </tbody>
      </table>
      </div>

      <div class="rider-cols">
        <div>
          <h2>{_('The band brings')}</h2>
          <ul>
{li(R['band_brings'])}
          </ul>
        </div>
        <div>
          <h2>{_('Please provide')}</h2>
          <ul>
{li(R['venue_provides'])}
          </ul>
        </div>
      </div>
      <div class="rider-foot print-only">
        <p><span class="label">{_('Contact')}</span>{booking_contact()}</p>
        <p class="small">{_('Updated {date}').format(date=nice_date(TODAY.isoformat()))}</p>
      </div>
      <p class="no-print"><a href="{pdf('tech-rider')}" download>{_('Download this rider as PDF')}</a> · <a href="press.html">{_('Press kit')}</a></p>
    </div>
  </main>
""" + footer(home_link=True) + "</body>\n</html>\n")


def build_llms_txt(base: str) -> str:
    """Plain-text summary for AI assistants (the llms.txt convention), built from the same data as the pages."""
    P, A, L, V = DATA["press"], DATA["album"], DATA["links"], DATA["videos"]

    def plain(text: str) -> str:
        """The text without its HTML tags and entities."""
        return html.unescape(re.sub(r"<[^>]+>", "", text))

    def u(path: str) -> str:
        return f"{base}/{path}" if base else path

    lines = [f"# {DATA['band']}", "", f"> {plain(DATA['bio']['lead'])}", "",
             plain(DATA["booking_note"]), "", "## Facts for bookers", ""]
    lines += [f"- {k}: {plain(v)}" for k, v in P["facts"]]
    lines += [f"- Inspired by: {plain(DATA['bio']['influences'])}", "", "## Booking contact", "",
              f"- Email: {P['email']}", f"- Phone: {P['phone_display']}", "", "## Members", ""]
    lines += [f"- {m['name']}: {m['role'].replace('&', 'and').lower()}" for m in DATA["members"]]
    lines += ["", "## Recent gigs", ""]
    for g in sorted(DATA["gigs"], key=lambda g: g["date"], reverse=True)[:12]:
        w = plain(g.get("with", ""))
        lines.append(f"- {g['date']}: {g['venue']}, {g['city']}" + (f" ({w})" if w else ""))
    lines += ["", "## Music", "",
              f"- Album: {A['title']}, released {A['released']}, {len(A['tracks'])} tracks, produced by {A['producer']}",
              f"- Spotify: {L['spotify_artist']}", f"- YouTube: {L['youtube']}",
              f"- Live videos: {plain(V['intro'])}"]
    lines += [f"  - {t}: https://www.youtube.com/watch?v={vid}" for vid, t in V["items"]]
    lines += ["", "## Pages and downloads", "",
              f"- [Home]({u('')}): bio, gigs, band, photos, videos, music, booking",
              f"- [Press kit]({u('press.html')}): short bio, facts, gig history, downloads",
              f"- [One-sheet, PDF]({u('press/under-the-satellites-one-sheet.pdf')})",
              f"- [Tech rider]({u('rider.html')}) and [as PDF]({u('press/under-the-satellites-tech-rider.pdf')}): stage plot and input list",
              f"- [Press photos, zip, {P['photos_zip_size']}]({u(P['photos_zip'])})",
              f"- [Lyrics]({u('lyrics.html')})",
              f"- Also in Finnish ({u('fi/')}) and Swedish ({u('sv/')})",
              f"- Instagram: {L['instagram']}", f"- Facebook: {L['facebook']}", ""]
    return "\n".join(lines)


def build_404() -> str:
    return (head(f"Page not found | {DATA['band']}", "This page does not exist.", "404.html", DATA["bio"]["photo"])
            + header("404.html")
            + """
  <main id="main">
    <div class="page-head">
      <div class="wrap">
        <h1>Page not found</h1>
        <p>This page doesn't exist. <a href="index.html">Back to the home page</a>.
           · <a href="fi/index.html" lang="fi">Sivua ei löytynyt. Etusivulle</a>
           · <a href="sv/index.html" lang="sv">Sidan hittades inte. Till startsidan</a></p>
      </div>
    </div>
  </main>
""" + footer() + "</body>\n</html>\n")


# ---------------------------------------------------------------- output helpers

def with_webp(page_html: str) -> str:
    """Wrap <img src="images/....jpg"> in <picture> with a WebP source when a .webp twin exists."""
    def wrap(m: re.Match) -> str:
        tag, src = m.group(0), m.group(1)
        webp = src[:-4] + ".webp"
        if not (SITE / webp).exists():
            return tag
        return f'<picture><source srcset="{webp}" type="image/webp">{tag}</picture>'
    return re.sub(r'<img src="(images/[^"]+\.jpg)"[^>]*>', wrap, page_html)


def jpeg_size(path: Path) -> tuple[int, int]:
    """Width and height of a JPEG, read from its header (no image library needed)."""
    with open(path, "rb") as f:
        data = f.read()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return 0, 0


def shot_sizes(page_html: str) -> str:
    """Tell the photo viewer how big each full photo is, so it can keep one steady frame for a whole set."""
    def add(m: re.Match) -> str:
        w, h = jpeg_size(SITE / m.group(1))
        return m.group(0) + (f' data-w="{w}" data-h="{h}"' if w and h else "")
    return re.sub(r'<a class="shot" href="([^"]+\.jpe?g)"', add, page_html)


def relocate(page_html: str, prefix: str) -> str:
    """Point shared assets (images, css, js, fonts, press) one folder up for /fi/ and /sv/ pages."""
    if not prefix:
        return page_html
    return re.sub(r'(?<=[="\s,])((?:images|css|js|fonts|press|audio)/)', prefix + r"\1", page_html)


def write(page: str, content: str) -> None:
    folder = SITE / lang_dir(LANG)
    folder.mkdir(exist_ok=True)
    (folder / page).write_text(relocate(with_webp(shot_sizes(content)), "" if LANG == "en" else "../"), encoding="utf-8")


CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")     # where Chrome lives on a Mac


def print_pdf(page: str, out: str) -> bool:
    """Print a page to PDF with headless Google Chrome. Returns False when the PDF was not made."""
    if not CHROME.exists():
        return False
    with tempfile.TemporaryDirectory() as profile:
        done = subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", f"--user-data-dir={profile}",
                               "--no-pdf-header-footer", "--virtual-time-budget=5000",
                               f"--print-to-pdf={SITE / out}", (SITE / page).as_uri()], check=False, capture_output=True)
    return done.returncode == 0


def main() -> None:
    global LANG
    pages = ["index.html", "lyrics.html", "press.html", "rider.html"]
    for LANG in LANGS:
        write("index.html", build_index())
        write("lyrics.html", build_lyrics())
        write("press.html", build_press())
        write("rider.html", build_rider())
    LANG = "en"
    # The 404 page is served for any missing address (also deep ones like /fi/old/page),
    # so its links and assets must be root-based.
    html404 = with_webp(build_404())
    html404 = re.sub(r'((?:href|src|srcset)=")(?!https?:|mailto:|tel:|#|/)', r"\1/", html404)
    html404 = re.sub(r'(srcset="[^"]*?, )(?!/)', r"\1/", html404)
    (SITE / "404.html").write_text(html404, encoding="utf-8")

    base = DATA["site_url"].rstrip("/")
    (SITE / "llms.txt").write_text(build_llms_txt(base), encoding="utf-8")
    (SITE / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"Sitemap: {base}/sitemap.xml\n" if base else ""), encoding="utf-8")
    if base:
        urls = ""
        for page in pages:
            alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{absolute(page, l)}"/>' for l in LANGS)
            for l in LANGS:
                urls += f"  <url><loc>{absolute(page, l)}</loc><lastmod>{TODAY.isoformat()}</lastmod>{alts}\n  </url>\n"
        (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n", encoding="utf-8")

    not_printed = []
    for LANG in LANGS:
        for page, kind in [("press.html", "one-sheet"), ("rider.html", "tech-rider")]:
            if not print_pdf(f"{lang_dir(LANG)}{page}", pdf(kind)):
                not_printed.append(pdf(kind))
    LANG = "en"

    print(f"Built {', '.join(pages)} in {', '.join(l + ('/' if l != 'en' else ' (root)') for l in LANGS)}; 404.html, robots.txt"
          + (", sitemap.xml" if base else "") + f" in {SITE}")
    if not_printed:
        reason = "Google Chrome printed nothing" if CHROME.exists() else f"Google Chrome was not found at {CHROME}"
        print(f"\nPDFs not updated ({reason}): {', '.join(not_printed)}")
    for lang, texts in MISSING.items():
        print(f"\n{len(texts)} texts without a {lang} translation (shown in English):")
        for t in texts:
            print("  ", json.dumps(t, ensure_ascii=False))


if __name__ == "__main__":
    main()
