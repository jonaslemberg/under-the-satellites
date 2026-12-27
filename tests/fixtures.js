// Shared setup for all tests.
// - Nothing is fetched from the internet. YouTube and Spotify players are replaced by small stand-ins,
//   and every other outside address is refused. `outside` lists the outside hosts the page asked for.
// - With `platform` set (see playwright.config.js) the page sees an iPhone or iPad.
const base = require("@playwright/test");

const YOUTUBE = "www.youtube-nocookie.com";
const SPOTIFY = "open.spotify.com";

// Answers like YouTube's player: says "onReady" when asked, and counts the play commands it is sent.
const playerStandIn = `<!doctype html><title>Stand-in player</title><body><script>
addEventListener("message", (e) => {
  let d; try { d = JSON.parse(e.data); } catch { return; }
  if (d.event === "listening") parent.postMessage(JSON.stringify({ event: "onReady", id: 1 }), "*");
  if (d.func === "playVideo") document.body.dataset.plays = String(Number(document.body.dataset.plays || 0) + 1);
});
</script>`;

/** Every page of the site, as addresses under the site root. */
const PAGE_NAMES = ["index.html", "lyrics.html", "press.html", "rider.html"];
const LANG_FOLDERS = { en: "", fi: "fi/", sv: "sv/" };

const test = base.test.extend({
  platform: ["", { option: true }],

  // `auto`: every test gets this setup, whether it asks for `outside` or not.
  outside: [async ({ context, baseURL, platform }, use) => {
    const outside = [];
    const home = new URL(baseURL).host;
    await context.route("**/*", (route) => {
      const url = new URL(route.request().url());
      if (url.host === home || !url.protocol.startsWith("http")) return route.continue();
      outside.push(url.host);
      if (url.host === YOUTUBE) return route.fulfill({ contentType: "text/html", body: playerStandIn });
      if (url.host === SPOTIFY) return route.fulfill({ contentType: "text/html", body: "<!doctype html><title>Stand-in Spotify</title>" });
      return route.abort();
    });
    if (platform) {
      await context.addInitScript((name) => {
        Object.defineProperty(Navigator.prototype, "platform", { get: () => name });
        Object.defineProperty(Navigator.prototype, "maxTouchPoints", { get: () => 5 });
      }, platform);
    }
    await use(outside);
  }, { auto: true }],
});

/** True when the site script treats this device as an iPhone or iPad. */
const isApple = (testInfo) => !!testInfo.project.use.platform;

module.exports = { test, expect: base.expect, isApple, YOUTUBE, SPOTIFY, PAGE_NAMES, LANG_FOLDERS };
