// Every page in every language: it loads, has no script errors, is in the right language,
// and does not spill over the side of the screen.
const { test, expect, PAGE_NAMES, LANG_FOLDERS } = require("./fixtures");

for (const [lang, folder] of Object.entries(LANG_FOLDERS)) {
  for (const name of PAGE_NAMES) {
    test(`${folder}${name}`, async ({ page }) => {
      const errors = [];
      page.on("pageerror", (e) => errors.push(String(e)));
      page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

      const response = await page.goto(folder + name);
      expect(response.status()).toBe(200);
      await expect(page.locator("html")).toHaveAttribute("lang", lang);
      await expect(page).toHaveTitle(/Under the Satellites/);
      await expect(page.locator("h1")).toHaveCount(1);
      await expect(page.locator("h1")).toBeVisible();

      // Scroll to the end so lazy pictures load, then look for trouble.
      await page.evaluate(async () => {
        for (let y = 0; y < document.documentElement.scrollHeight; y += window.innerHeight) {
          window.scrollTo({ top: y, behavior: "instant" });
          await new Promise((r) => setTimeout(r, 40));
        }
      });
      await page.waitForLoadState("networkidle");

      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(width, "page is wider than the screen").toBeLessThanOrEqual(page.viewportSize().width);

      const broken = await page.locator("img").evaluateAll((imgs) =>
        imgs.filter((i) => i.complete && !i.naturalWidth && i.getAttribute("src")).map((i) => i.getAttribute("src")));
      expect(broken, "pictures that did not load").toEqual([]);
      expect(errors, "errors in the browser console").toEqual([]);
    });
  }
}

test("the 404 page loads and links home", async ({ page }) => {
  await page.goto("404.html");
  await expect(page.locator("h1")).toBeVisible();
  await page.locator('main a[href="/"], main a[href="/index.html"]').first().click();
  await expect(page.locator("#bio")).toBeAttached();
});

test("the front page header, headline and buttons fit on the screen", async ({ page }) => {
  await page.goto("");
  const view = page.viewportSize();
  for (const part of [page.locator(".brand"), page.locator(".nav-toggle:visible, #site-nav:visible").first(), page.locator(".wordmark"), page.locator(".hero .actions")]) {
    const r = await part.boundingBox();
    expect(r.x).toBeGreaterThanOrEqual(0);
    expect(r.x + r.width).toBeLessThanOrEqual(view.width + 1);
  }
});
