// Every link, picture, font, song and press file a page points to on this site is really there,
// and every "#section" link has a section to land on. The answer is the same on every device,
// so this runs on the desktop only.
const { test, expect, PAGE_NAMES, LANG_FOLDERS } = require("./fixtures");
const fs = require("node:fs");
const path = require("node:path");

const SITE = path.join(__dirname, "..", "website");
const pages = Object.values(LANG_FOLDERS).flatMap((folder) => PAGE_NAMES.map((name) => folder + name)).concat("404.html");

test.skip(({ isMobile }) => isMobile, "same result on every device");

test("nothing on the site points to a missing file or section", async ({ page, request, baseURL }) => {
  test.setTimeout(120_000);
  const targets = new Map();      // address without "#..." -> { from: a page that uses it, ids: section names linked to }

  for (const name of pages) {
    await page.goto(name);
    const found = await page.evaluate(() => {
      const out = [];
      const add = (value) => { if (value) out.push(new URL(value, document.baseURI).href); };
      document.querySelectorAll("[href]").forEach((el) => add(el.getAttribute("href")));
      document.querySelectorAll("[src]").forEach((el) => add(el.getAttribute("src")));
      document.querySelectorAll("[srcset]").forEach((el) =>
        el.getAttribute("srcset").split(",").forEach((part) => add(part.trim().split(/\s+/)[0])));
      document.querySelectorAll("[data-music]").forEach((el) => add(el.dataset.music));
      return out;
    });
    for (const href of found) {
      const url = new URL(href);
      if (url.origin !== new URL(baseURL).origin) continue;
      const key = url.origin + url.pathname;
      if (!targets.has(key)) targets.set(key, { from: name, ids: new Set() });
      if (url.hash.length > 1) targets.get(key).ids.add(decodeURIComponent(url.hash.slice(1)));
    }
  }
  expect(targets.size).toBeGreaterThan(50);

  const problems = [];
  for (const [url, { from, ids }] of targets) {
    if (ids.size) {
      const response = await request.get(url);
      if (!response.ok()) { problems.push(`${url} (linked from ${from}): ${response.status()}`); continue; }
      const html = await response.text();
      for (const id of ids) if (!html.includes(`id="${id}"`)) problems.push(`${url}#${id} (linked from ${from}): no such section`);
    } else {
      const response = await request.head(url);
      if (!response.ok()) problems.push(`${url} (linked from ${from}): ${response.status()}`);
    }
  }
  expect(problems).toEqual([]);
});

test("every address in sitemap.xml is a page on the site", () => {
  const xml = fs.readFileSync(path.join(SITE, "sitemap.xml"), "utf8");
  const addresses = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  expect(addresses.length).toBeGreaterThan(0);
  const missing = addresses.filter((address) => {
    let file = decodeURIComponent(new URL(address).pathname);
    if (file.endsWith("/")) file += "index.html";
    return !fs.existsSync(path.join(SITE, file));
  });
  expect(missing).toEqual([]);
});

test("every page says which translations it has", async ({ page }) => {
  for (const name of pages.filter((p) => p !== "404.html")) {
    await page.goto(name);
    const langs = await page.locator('link[rel="alternate"][hreflang]').evaluateAll((links) => links.map((l) => l.hreflang));
    expect(langs, name).toEqual(expect.arrayContaining(["en", "fi", "sv"]));
  }
});
