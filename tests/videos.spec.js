// Videos and the Spotify player: nothing comes from another site until the visitor asks for it,
// and a video starts on the first tap. On iPhone and iPad the player is loaded a little earlier,
// when the video scrolls into view, because Safari there needs that to start with sound on the first tap.
const { test, expect, isApple, YOUTUBE, SPOTIFY } = require("./fixtures");

const scrollWholePage = async (page) => {
  await page.evaluate(async () => {
    for (let y = 0; y < document.documentElement.scrollHeight; y += window.innerHeight / 2) {
      window.scrollTo({ top: y, behavior: "instant" });
      await new Promise((r) => setTimeout(r, 60));
    }
  });
};

test.beforeEach(async ({ page }) => { await page.goto(""); });

test("nothing loads from other sites before a click", async ({ page, outside }, testInfo) => {
  await scrollWholePage(page);
  await page.waitForLoadState("networkidle");
  const hosts = [...new Set(outside)];
  // Only iPhone and iPad fetch the YouTube player early (see above). Nothing else, ever.
  expect(hosts).toEqual(isApple(testInfo) ? [YOUTUBE] : []);
});

test("a video starts on the first tap", async ({ page }, testInfo) => {
  const id = await page.locator("a.video[data-id]").first().getAttribute("data-id");
  const link = page.locator(`a.video[data-id="${id}"]`);
  const label = await link.getAttribute("aria-label");
  await expect(page.locator("iframe")).toHaveCount(0);

  await link.scrollIntoViewIfNeeded();
  const player = page.locator(`iframe[src*="/embed/${id}"]`);

  if (isApple(testInfo)) {
    // The player waits under the picture, silent, and the picture is still what you tap.
    await expect(player).toHaveAttribute("src", /autoplay=0/);
    await expect(page.locator(".video.is-waiting").filter({ has: player })).toHaveCount(1);
    await expect(link).toBeVisible();
    await expect(player.contentFrame().locator("body")).not.toHaveAttribute("data-plays");
  } else {
    await expect(player).toHaveCount(0);
  }

  await link.click();

  await expect(page.locator(".video.is-playing").filter({ has: player })).toHaveCount(1);
  await expect(link).toHaveCount(0);
  await expect(player).toHaveAttribute("title", label);
  await expect(player).toHaveAttribute("src", /playsinline=1/);
  // The player is told to play: once when it is ready, and on iPhone and iPad also at once on the tap itself.
  await expect(player.contentFrame().locator("body")).toHaveAttribute("data-plays", isApple(testInfo) ? "2" : "1");
  if (!isApple(testInfo)) await expect(player).toHaveAttribute("src", /autoplay=1/);
});

test("each video gets its own player", async ({ page }) => {
  const links = page.locator("a.video[data-id]");
  const ids = await links.evaluateAll((all) => all.map((a) => a.dataset.id));
  expect(new Set(ids).size).toBe(ids.length);
  for (const id of ids.slice(0, 2)) {
    await page.locator(`a.video[data-id="${id}"]`).click();
    await expect(page.locator(`.video.is-playing iframe[src*="/embed/${id}"]`)).toHaveCount(1);
  }
  await expect(page.locator(".video.is-playing")).toHaveCount(2);
});

test("the Spotify player loads on a click", async ({ page, outside }) => {
  const link = page.locator("a.embed-facade[data-embed]");
  const src = await link.getAttribute("data-embed");
  await link.scrollIntoViewIfNeeded();
  expect(outside).not.toContain(SPOTIFY);

  const height = await link.getAttribute("data-height");
  await link.click();
  const player = page.locator("iframe.embed");
  await expect(player).toHaveAttribute("src", src);
  await expect(player).toHaveAttribute("height", height);
  await expect(link).toHaveCount(0);
  await expect.poll(() => outside).toContain(SPOTIFY);
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("videos and Spotify are plain links", async ({ page }) => {
    await expect(page.locator("a.video[data-id]").first()).toHaveAttribute("href", /^https:\/\/www\.youtube\.com\/watch\?v=/);
    await expect(page.locator("a.embed-facade")).toHaveAttribute("href", /^https:\/\/open\.spotify\.com\//);
    await expect(page.locator("iframe")).toHaveCount(0);
  });
});
