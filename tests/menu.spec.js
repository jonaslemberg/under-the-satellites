// The menu: the ☰ button on phones and tablets, the plain row of links on a wide screen,
// the language switch, and the highlight of the section on screen.
const { test, expect } = require("./fixtures");

test.beforeEach(async ({ page }) => { await page.goto(""); });

test("menu opens, closes and takes you to a section", async ({ page }) => {
  const toggle = page.locator(".nav-toggle");
  const gigsLink = page.locator('#site-nav > a[href="#gigs"]');

  if (!(await toggle.isVisible())) {
    // Wide screen: no button, the links are simply there.
    await expect(gigsLink).toBeVisible();
    await gigsLink.click();
    await expect(page.locator("#gigs")).toBeInViewport();
    return;
  }

  await expect(gigsLink).toBeHidden();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(toggle).toHaveAttribute("aria-label", "Close menu");
  await expect(gigsLink).toBeVisible();

  await page.keyboard.press("Escape");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(toggle).toHaveAttribute("aria-label", "Open menu");
  await expect(gigsLink).toBeHidden();
  await expect(toggle).toBeFocused();

  await toggle.click();
  await gigsLink.click();
  await expect(gigsLink).toBeHidden();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(page.locator("#gigs")).toBeInViewport();
});

test("the section on screen is marked in the menu", async ({ page }) => {
  await page.evaluate(() => document.getElementById("videos").scrollIntoView({ block: "start", behavior: "instant" }));
  await expect(page.locator('#site-nav > a[href="#videos"]')).toHaveAttribute("aria-current", "location");
  await expect(page.locator('#site-nav > a[aria-current="location"]')).toHaveCount(1);
});

test("language switch goes to Finnish and Swedish and back", async ({ page }) => {
  const go = async (lang) => {
    const link = page.locator(`a[hreflang="${lang}"]:visible`);
    if (!(await link.count())) await page.locator(".nav-toggle").click();   // on a phone the switch is inside the menu
    await link.first().click();
    await expect(page.locator("html")).toHaveAttribute("lang", lang);
    await expect(page.locator(`a[hreflang="${lang}"][aria-current="true"]`).first()).toBeAttached();
  };
  await go("fi");
  await expect(page).toHaveURL(/\/fi\/(index\.html)?$/);
  await go("sv");
  await expect(page).toHaveURL(/\/sv\/(index\.html)?$/);
  await go("en");
  await expect(page).toHaveURL(/127\.0\.0\.1:\d+\/(index\.html)?$/);
});
