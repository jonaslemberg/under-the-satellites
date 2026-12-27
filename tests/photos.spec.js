// The photo viewer ("stories"): opening, tapping and swiping between photos, pausing, sound, closing.
// Also the "show more" button that shortens the gallery on phones.
const { test, expect } = require("./fixtures");

const box = (page) => page.locator("dialog.lightbox");
const caption = (page) => box(page).locator("figcaption");

/** The gallery photos in order: the picture each one opens, and its credit (shown as the caption). */
const galleryPhotos = (page) =>
  page.locator("a.shot:not([data-group])").evaluateAll((shots) =>
    shots.map((s) => ({ file: s.getAttribute("href"), credit: s.dataset.credit })));

/** The viewer is showing this photo. */
const expectShowing = async (page, photo, options) => {
  await expect(box(page).locator("img.is-cur")).toHaveAttribute("src", new RegExp(photo.file.replace(/[.\\/]/g, "\\$&") + "$"), options);
  await expect(caption(page)).toHaveText(photo.credit);
};

const openGallery = async (page) => {
  await page.locator(".gallery a.shot").first().click();
  await expect(box(page)).toHaveAttribute("open", "");
};

/** Tap the photo on screen near its left or right edge. */
const tapPhoto = async (page, side) => {
  const r = await box(page).locator("img.is-cur").boundingBox();
  await page.mouse.click(side === "left" ? r.x + 8 : r.x + r.width - 8, r.y + r.height / 2);
};

/** A point on the photo area: fx and fy are fractions of its width and height. */
const at = async (page, fx, fy = 0.5) => {
  const r = await box(page).locator(".stage").boundingBox();
  return { x: r.x + r.width * fx, y: r.y + r.height * fy };
};

/** Press, drag and let go, as a finger or mouse would. */
const drag = async (page, from, to) => {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move((from.x + to.x) / 2, (from.y + to.y) / 2, { steps: 4 });
  await page.mouse.move(to.x, to.y, { steps: 4 });
  await page.mouse.up();
};

test.beforeEach(async ({ page }) => { await page.goto(""); });

test("a gallery photo opens in the viewer with its caption", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);

  await expectShowing(page, photos[0]);
  await expect(box(page).locator(".bars > span")).toHaveCount(photos.length);
  await expect(box(page).locator(".bars > span.is-active")).toHaveCount(1);

  // The photo fits on the screen.
  const photo = await box(page).locator("img.is-cur").boundingBox();
  const view = page.viewportSize();
  expect(photo.width).toBeLessThanOrEqual(view.width + 1);
  expect(photo.height).toBeLessThanOrEqual(view.height + 1);
});

test("tapping the right and left side moves between photos", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);

  await tapPhoto(page, "right");
  await expectShowing(page, photos[1]);
  await tapPhoto(page, "right");
  await expectShowing(page, photos[2]);
  await tapPhoto(page, "left");
  await expectShowing(page, photos[1]);
});

test("going back from the first photo shows the last one", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);
  await page.keyboard.press("ArrowLeft");
  await expectShowing(page, photos[photos.length - 1]);
  await page.keyboard.press("ArrowRight");
  await expectShowing(page, photos[0]);
});

test("swiping sideways changes the photo", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);

  await drag(page, await at(page, 0.8), await at(page, 0.2));      // swipe left: next
  await expectShowing(page, photos[1]);
  await expect(box(page).locator(".track")).not.toHaveClass(/is-moving/);

  await drag(page, await at(page, 0.2), await at(page, 0.8));      // swipe right: back
  await expectShowing(page, photos[0]);
});

test("a short sideways drag springs back to the same photo", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);
  const from = await at(page, 0.5);
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(from.x - 30, from.y, { steps: 3 });
  await page.waitForTimeout(350);                                    // slow, so it does not count as a flick
  await page.mouse.up();
  await expect(box(page).locator(".track")).not.toHaveClass(/is-moving/);
  await expectShowing(page, photos[0]);
  await expect(box(page)).toHaveAttribute("open", "");
});

test("swiping down closes the viewer", async ({ page }) => {
  await openGallery(page);
  await drag(page, await at(page, 0.5, 0.3), await at(page, 0.5, 0.75));
  await expect(box(page)).not.toHaveAttribute("open");
});

test("the close button and Escape close the viewer", async ({ page }) => {
  await openGallery(page);
  await box(page).locator(".close").click();
  await expect(box(page)).not.toHaveAttribute("open");

  await openGallery(page);
  await page.keyboard.press("Escape");
  await expect(box(page)).not.toHaveAttribute("open");
});

test("photos change by themselves, and pause stops them", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);
  await expectShowing(page, photos[1], { timeout: 9000 });      // one photo stays for five seconds

  const pause = box(page).locator(".pause");
  await pause.click();
  await expect(box(page)).toHaveClass(/is-paused/);
  await expect(pause).toHaveAttribute("aria-label", "Play");
  await page.waitForTimeout(6000);
  await expectShowing(page, photos[1]);

  await pause.click();
  await expect(box(page)).not.toHaveClass(/is-paused/);
  await expect(pause).toHaveAttribute("aria-label", "Pause");
});

test("holding a photo pauses, letting go carries on", async ({ page }) => {
  const photos = await galleryPhotos(page);
  await openGallery(page);
  const p = await at(page, 0.8);
  await page.mouse.move(p.x, p.y);
  await page.mouse.down();
  await expect(box(page)).toHaveClass(/is-paused/);
  await page.mouse.up();
  await expect(box(page)).not.toHaveClass(/is-paused/);
  await expectShowing(page, photos[0]);                          // a hold is not a tap: same photo
});

test("the sound button names the song and turns on and off", async ({ page }) => {
  await openGallery(page);
  const sound = box(page).locator(".sound");
  const title = await page.locator(".gallery a.shot").first().getAttribute("data-music-title");
  await expect(sound).toBeVisible();
  await expect(sound).toContainText(title);
  await expect(sound).toHaveAttribute("aria-pressed", "false");
  await sound.click();
  await expect(sound).toHaveAttribute("aria-pressed", "true");
  await expect(sound).toHaveAttribute("aria-label", "Turn sound off");
  await sound.click();
  await expect(sound).toHaveAttribute("aria-pressed", "false");
});

test("band members play as their own set", async ({ page }) => {
  const members = page.locator('a.shot[data-group="members"]');
  const count = await members.count();
  await members.nth(1).click();
  await expect(box(page)).toHaveAttribute("open", "");
  await expect(box(page).locator(".bars > span")).toHaveCount(count);
  await expect(caption(page)).toHaveText(await members.nth(1).getAttribute("data-credit"));
  await expect(box(page).locator(".bars > span.is-done")).toHaveCount(1);
});

test("a single photo opens without bars, pause or sound", async ({ page }) => {
  const band = page.locator('a.shot[data-group="band"]');
  await band.click();
  await expect(box(page)).toHaveAttribute("open", "");
  await expect(caption(page)).toHaveText(await band.getAttribute("data-credit"));
  await expect(box(page).locator(".bars > span")).toHaveCount(0);
  await expect(box(page).locator(".pause")).toBeHidden();
  await expect(box(page).locator(".sound")).toBeHidden();

  const p = await at(page, 0.5);
  await page.mouse.click(p.x, p.y);                                            // a tap on a single photo closes it
  await expect(box(page)).not.toHaveAttribute("open");
});

test("on a phone the gallery starts short and 'show more' opens the rest", async ({ page }) => {
  const shots = page.locator(".gallery a.shot");
  const more = page.locator(".gallery-more");
  const total = await shots.count();
  const visible = () => shots.evaluateAll((all) => all.filter((s) => s.offsetParent !== null).length);

  if (page.viewportSize().width > 640) {
    await expect(more).toBeHidden();
    expect(await visible()).toBe(total);
    return;
  }
  expect(total).toBeGreaterThan(8);
  expect(await visible()).toBe(8);
  await more.click();
  expect(await visible()).toBe(total);
  await expect(more).toBeHidden();

  // The viewer plays the whole gallery either way.
  await openGallery(page);
  await expect(box(page).locator(".bars > span")).toHaveCount(total);
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("every photo is shown and is a plain link to the picture", async ({ page }) => {
    const shots = page.locator(".gallery a.shot");
    const total = await shots.count();
    for (let i = 0; i < total; i += 1) await expect(shots.nth(i)).toBeVisible();
    await expect(page.locator(".gallery-more")).toBeHidden();
    await expect(shots.first()).toHaveAttribute("href", /\.jpg$/);
  });
});
