// Under the Satellites: small progressive enhancements, no dependencies.
// Everything works without JavaScript; this only adds the mobile menu,
// the photo viewer, click-to-load YouTube and Spotify players, and the
// menu highlight for the section on screen.

initMenu();
initLightbox();
initVideos();
initEmbeds();
initScrollSpy();
initGalleryMore();

/** Mobile menu: toggle, close on link click or Escape. */
function initMenu() {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById(toggle?.getAttribute("aria-controls"));
  if (!toggle || !nav) return;

  const setOpen = (open) => {
    nav.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? (toggle.dataset.labelClose || "Close menu") : (toggle.dataset.labelOpen || "Open menu"));
  };

  toggle.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));
  nav.addEventListener("click", (e) => { if (e.target.closest("a")) setOpen(false); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && nav.classList.contains("is-open")) { setOpen(false); toggle.focus(); }
  });
}

/** Photo viewer built on <dialog>, in the style of phone "stories". Every a.shot opens it; photos play within
 *  their own group (the gallery, the band members, or a single photo such as the band picture).
 *  Photos change by themselves (the progress bar's CSS animation is the timer). Tap or click the right side for
 *  the next photo and the left side for the previous one, swipe sideways, hold to pause, swipe down or Esc to close. */
function initLightbox() {
  const all = [...document.querySelectorAll("a.shot")];
  const box = document.querySelector(".lightbox");
  if (!all.length || !box || typeof box.showModal !== "function") return;

  const stage = box.querySelector(".stage");
  const track = box.querySelector(".track");
  // Three photo slots: the one on screen and its two neighbours, which wait off screen so that dragging can bring them in.
  let cur = box.querySelector("img.is-cur");
  let before = box.querySelector("img.is-prev");
  let after = box.querySelector("img.is-next");
  const caption = box.querySelector("figcaption");
  const bars = box.querySelector(".bars");
  const pauseBtn = box.querySelector(".pause");
  const prev = box.querySelector(".prev");
  const next = box.querySelector(".next");
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let shots = [];
  let index = 0;
  let userPaused = false;

  // Music: off until the visitor turns it on (browsers do not let sound start by itself). The file starts loading when a group with a song opens.
  // Like a reel, the song follows the photos: it stops when they are paused or the viewer closes, and carries on after.
  const soundBtn = box.querySelector(".sound");
  let audio = null;
  let soundOn = false;
  let withMusic = false;      // a group of photos has music when its links name a song (data-music); single photos have none
  let song = "";
  const loadAudio = () => {
    if (!audio) {
      audio = new Audio();
      audio.preload = "auto";
      audio.loop = true;
    }
    if (song && audio.getAttribute("src") !== song) audio.src = song;     // each group plays its own song from the start
  };
  const syncSound = () => {
    if (!audio) return;
    const play = soundOn && box.open && withMusic && !box.classList.contains("is-paused");
    if (play) audio.play().catch(() => {}); else audio.pause();
  };
  const setSound = (on) => {
    soundOn = on;
    loadAudio();
    soundBtn.setAttribute("aria-pressed", String(on));
    soundBtn.setAttribute("aria-label", on ? soundBtn.dataset.labelOff : soundBtn.dataset.labelOn);
    syncSound();
  };

  const setPaused = (on) => { box.classList.toggle("is-paused", on); syncSound(); };
  const setUserPaused = (on) => {
    userPaused = on;
    setPaused(on);
    pauseBtn.setAttribute("aria-label", on ? pauseBtn.dataset.labelPlay : pauseBtn.dataset.labelPause);
  };

  // On a computer the bars, buttons, arrows and caption sit on and beside the photo. To keep them from jumping about
  // when upright and wide photos alternate, a set of photos gets one frame: big enough for its widest and its tallest
  // photo as they will be shown. The stylesheet places everything by that frame. A single photo is simply measured.
  const fit = () => {
    const availW = window.innerWidth - 160, availH = window.innerHeight - 48;      // matches the stage padding in the stylesheet
    const sizes = shots.map((s) => [Number(s.dataset.w), Number(s.dataset.h)]);
    let w = 0, h = 0;
    if (shots.length > 1 && sizes.every(([sw, sh]) => sw && sh)) {
      sizes.forEach(([sw, sh]) => { const k = Math.min(1, availW / sw, availH / sh); w = Math.max(w, sw * k); h = Math.max(h, sh * k); });
    } else {
      w = cur.offsetWidth; h = cur.offsetHeight;      // layout size: not affected by the grow-in animation as the viewer opens
    }
    if (!w) return;
    box.style.setProperty("--pw", `${Math.round(w)}px`);
    box.style.setProperty("--ph", `${Math.round(h)}px`);
  };
  window.addEventListener("resize", () => { if (box.open) fit(); });

  const wrap = (i) => (i + shots.length) % shots.length;
  const load = (slot, i) => {
    const shot = shots[wrap(i)];
    slot.alt = shot.querySelector("img").alt;
    if (slot.getAttribute("src") !== shot.getAttribute("href")) slot.src = shot.href;
  };
  const dress = () => {                                    // give the three slots their places
    cur.className = "is-cur"; before.className = "is-prev"; after.className = "is-next";
    cur.hidden = false; cur.removeAttribute("aria-hidden");
    [before, after].forEach((s) => { s.hidden = shots.length < 2; s.setAttribute("aria-hidden", "true"); });
  };

  // Show photo i. One step forward or back reuses the neighbour that is already loaded, so the change is instant.
  const show = (i) => {
    const step = i - index;
    index = wrap(i);
    const shot = shots[index];
    const many = shots.length > 1;
    if (many && step === 1) [before, cur, after] = [cur, after, before];
    else if (many && step === -1) [before, cur, after] = [after, before, cur];
    load(cur, index);
    if (many) { load(before, index - 1); load(after, index + 1); }
    dress();
    [...bars.children].forEach((bar, n) => { bar.className = n < index ? "is-done" : ""; });
    caption.textContent = shot.dataset.credit;
    const slot = cur;
    const ready = () => {
      if (shots[index] !== shot || cur !== slot) return;       // the viewer has moved on while this photo loaded
      fit();
      if (many) { void bars.offsetWidth; bars.children[index].className = "is-active"; }   // the timer starts when the photo is on screen
    };
    slot.onload = ready;
    if (slot.complete && slot.naturalWidth) ready();
  };

  // Slide one photo over (after a drag), then make the neighbour the photo on screen.
  let sliding = false;
  const settle = (x, y, fade, done) => {
    sliding = true;
    track.classList.add("is-moving");
    track.style.transform = `translate(${x}px, ${y}px)`;
    track.style.opacity = fade ? "0" : "";
    let finished = false;
    const end = () => {
      if (finished) return;
      finished = true;
      track.classList.remove("is-moving");
      done();
      track.style.transform = "";
      track.style.opacity = "";
      sliding = false;
    };
    track.addEventListener("transitionend", end, { once: true });
    setTimeout(end, 320);                                        // in case no transition runs (reduced motion, no movement)
  };

  const open = (shot) => {
    const group = shot.dataset.group || "gallery";
    shots = all.filter((s) => (s.dataset.group || "gallery") === group);
    const many = shots.length > 1;
    bars.replaceChildren(...(many ? shots.map(() => { const b = document.createElement("span"); b.append(document.createElement("i")); return b; }) : []));
    box.classList.toggle("no-auto", still);
    pauseBtn.hidden = !many || still;
    withMusic = !!soundBtn && many && !!shot.dataset.music;
    if (soundBtn) soundBtn.hidden = !withMusic;
    if (withMusic) {
      song = shot.dataset.music;
      soundBtn.querySelector("span").textContent = shot.dataset.musicTitle || "";
      if (audio) loadAudio();
    }
    // Start fetching the song as soon as the gallery opens, so the sound starts at once when it is turned on
    // (not for visitors who have asked their browser to save data).
    if (withMusic && !(navigator.connection && navigator.connection.saveData)) loadAudio();
    prev.hidden = next.hidden = !many;
    setUserPaused(false);
    index = shots.indexOf(shot);
    [cur, before, after].forEach((s) => s.removeAttribute("src"));
    show(index);
    box.showModal();
    syncSound();
    box.focus();          // keep the focus ring off the buttons until the keyboard is used
  };

  all.forEach((shot) => shot.addEventListener("click", (e) => { e.preventDefault(); open(shot); }));

  bars.addEventListener("animationend", () => show(index + 1));
  box.querySelector(".close").addEventListener("click", () => box.close());
  pauseBtn.addEventListener("click", () => setUserPaused(!userPaused));
  if (soundBtn) soundBtn.addEventListener("click", () => setSound(!soundOn));
  prev.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  // The photo stays in place while the viewer fades out (an emptied <img> would show its description text
  // for that moment); open() empties the slots before the next use.
  box.addEventListener("close", () => { bars.replaceChildren(); syncSound(); });
  document.addEventListener("visibilitychange", () => { if (box.open) setPaused(document.hidden || userPaused); });
  box.addEventListener("keydown", (e) => {
    if (shots.length < 2) return;
    if (e.key === "ArrowLeft") show(index - 1);
    if (e.key === "ArrowRight") show(index + 1);
    if (e.key === " " && e.target === box) { e.preventDefault(); setUserPaused(!userPaused); }
  });

  // Touch and mouse on the photo area. Dragging sideways moves the photo with the finger and brings the next one in
  // beside it; letting go finishes the slide or lets it spring back. Dragging down pulls the photo away and closes.
  // A short tap moves one photo. Only a longer press pauses (photos and music), so tapping and dragging never
  // interrupt the music; while dragging only the progress bar waits.
  const HOLD = 300;      // milliseconds before a press counts as a hold
  let down = null;
  stage.addEventListener("pointerdown", (e) => {
    if (e.button || sliding) return;
    down = { x: e.clientX, y: e.clientY, t: Date.now(), mouse: e.pointerType === "mouse", onPhoto: e.target.tagName === "IMG",
             held: false, axis: "", timer: setTimeout(() => { if (down && !down.axis) { down.held = true; setPaused(true); } }, HOLD) };
    try { stage.setPointerCapture(e.pointerId); } catch (_) { /* not essential */ }
  });
  stage.addEventListener("pointermove", (e) => {
    if (!down || down.held) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (!down.axis) {
      if (Math.hypot(dx, dy) < 10) return;
      clearTimeout(down.timer);                                             // a finger that moves is a drag, not a hold
      down.axis = Math.abs(dx) >= Math.abs(dy) ? "x" : "y";
      box.classList.add("is-dragging");
    }
    if (down.axis === "x") track.style.transform = `translateX(${shots.length > 1 ? dx : dx / 4}px)`;
    else { const y = Math.max(0, dy); track.style.transform = `translateY(${y}px)`; track.style.opacity = String(Math.max(.3, 1 - y / 500)); }
  });
  const release = (e) => {
    if (!down) return;
    const d = down, dx = e.clientX - d.x, dy = e.clientY - d.y;
    down = null;
    clearTimeout(d.timer);
    box.classList.remove("is-dragging");
    if (d.held) { setPaused(userPaused); return; }                         // end of a hold: carry on, nothing else
    const many = shots.length > 1;
    if (d.axis) {
      const quick = Date.now() - d.t < 300;
      const cancelled = e.type === "pointercancel";
      if (d.axis === "x" && many && !cancelled && (Math.abs(dx) > window.innerWidth / 4 || (quick && Math.abs(dx) > 40))) {
        const dir = dx < 0 ? 1 : -1;
        settle(-dir * window.innerWidth, 0, false, () => show(index + dir));
      } else if (d.axis === "y" && !cancelled && dy > 80) {
        settle(0, window.innerHeight, true, () => { cur.hidden = true; box.close(); });   // already swiped away: keep it away during the fade
      } else settle(0, 0, false, () => {});                                 // not far enough: spring back
      return;
    }
    if (e.type === "pointercancel") return;
    if (d.mouse && !d.onPhoto) { box.close(); return; }                    // a mouse click beside the photo closes
    if (!many) { box.close(); return; }
    show(index + (e.clientX < window.innerWidth / 3 ? -1 : 1));
  };
  stage.addEventListener("pointerup", release);
  stage.addEventListener("pointercancel", release);
  stage.addEventListener("contextmenu", (e) => e.preventDefault());
}

/** Live videos: links to YouTube that become an embedded (no-cookie) player when clicked.
 *  Nothing is loaded from YouTube before the click, except on iPhone and iPad: Safari there only starts a video
 *  with sound on the first tap if the player was already loaded. So on those, each player is loaded under its
 *  picture when the video scrolls into view, and the tap tells the waiting player to start. */
function initVideos() {
  const host = "https://www.youtube-nocookie.com";
  const from = location.origin.startsWith("http") ? `&origin=${encodeURIComponent(location.origin)}` : "";
  const play = { event: "command", func: "playVideo", args: [], id: 1, channel: "widget" };
  // An iPad may say it is a Mac, so check for a touch screen too.
  const loadEarly = /^iP/.test(navigator.platform) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

  /** Put a YouTube player where the link is. With `waiting`, the link stays on top of it as the picture to tap.
   *  Returns say() for sending the player a command, and ready, which resolves when the player can take one. */
  const makePlayer = (link, waiting) => {
    const frame = document.createElement("iframe");
    frame.src = `${host}/embed/${link.dataset.id}?autoplay=${waiting ? 0 : 1}&rel=0&playsinline=1&enablejsapi=1${from}`;
    frame.title = link.getAttribute("aria-label");
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    frame.allowFullscreen = true;
    if (waiting) frame.tabIndex = -1;
    const box = document.createElement("div");
    box.className = waiting ? "video is-waiting" : "video is-playing";
    link.replaceWith(box);
    box.append(frame);
    if (waiting) box.append(link);

    // YouTube's player takes commands by postMessage once it has answered a "listening" call with "onReady".
    const say = (message) => frame.contentWindow?.postMessage(JSON.stringify(message), host);
    const ready = new Promise((resolve) => {
      let hello = 0, tries = 0;
      const stop = () => { clearInterval(hello); window.removeEventListener("message", onMessage); };
      const onMessage = (event) => {
        if (event.source !== frame.contentWindow || event.origin !== host) return;
        let data;
        try { data = JSON.parse(event.data); } catch { return; }
        if (data.event !== "onReady") return;
        stop();
        resolve();
      };
      window.addEventListener("message", onMessage);
      frame.addEventListener("load", () => {
        hello = setInterval(() => {
          say({ event: "listening", id: 1, channel: "widget" });
          if (++tries > 80) stop();   // give up after 20 seconds
        }, 250);
      }, { once: true });
    });
    return { box, frame, say, ready };
  };

  const waiting = new Map();   // link -> its player, loaded and waiting under the picture
  const nearby = loadEarly && "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      nearby.unobserve(entry.target);
      waiting.set(entry.target, makePlayer(entry.target, true));
    });
  }, { rootMargin: "200px 0px" }) : null;

  document.querySelectorAll(".video[data-id]").forEach((link) => {
    nearby?.observe(link);
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const early = waiting.get(link);
      if (early) {            // the tap itself has to send the command, or Safari will not start the sound
        early.box.className = "video is-playing";
        early.frame.removeAttribute("tabindex");
        link.remove();
        early.say(play);
      }
      // Safari also ignores autoplay=1 in a player made after the click, so ask again once the player is ready.
      const player = early || makePlayer(link, false);
      player.ready.then(() => player.say(play));
    }, { once: true });
  });
}

/** Spotify: a link to the artist page that becomes the embedded player when clicked (no cookies before that). */
function initEmbeds() {
  document.querySelectorAll(".embed-facade[data-embed]").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const frame = document.createElement("iframe");
      frame.className = "embed";
      frame.src = link.dataset.embed;
      frame.title = link.dataset.title;
      frame.height = link.dataset.height;
      frame.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
      link.replaceWith(frame);
    }, { once: true });
  });
}

/** Menu: mark the link of the section that is on screen (aria-current="location"), so the stylesheet can highlight it.
 *  A section counts as "on screen" while it crosses a line 40% down the window, so exactly one is marked at a time. */
function initScrollSpy() {
  if (!("IntersectionObserver" in window)) return;
  const links = new Map();
  document.querySelectorAll('.nav > a[href^="#"]').forEach((link) => {
    const section = document.getElementById(link.hash.slice(1));
    if (section) links.set(section, link);
  });
  if (!links.size) return;
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      const link = links.get(entry.target);
      if (entry.isIntersecting) link.setAttribute("aria-current", "location"); else link.removeAttribute("aria-current");
    });
  }, { rootMargin: "-40% 0px -60% 0px" });
  links.forEach((_, section) => spy.observe(section));
}

/** Gallery on phones: show the first photos and a button for the rest (the stylesheet decides at which width).
 *  Without this script all photos are simply shown. The viewer always plays the whole gallery. */
function initGalleryMore() {
  const gallery = document.querySelector(".gallery");
  const more = document.querySelector(".gallery-more");
  if (!gallery || !more) return;
  gallery.classList.add("is-short");
  more.hidden = false;
  more.addEventListener("click", () => { gallery.classList.remove("is-short"); more.hidden = true; });
}
