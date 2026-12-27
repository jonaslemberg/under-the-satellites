// Tests for the website in website/, as it is served. Run with: npm test
// The site is served from this computer by Python (the same Python the build uses), so nothing is deployed.
const { defineConfig, devices } = require("@playwright/test");

const PORT = 4173;

module.exports = defineConfig({
  testDir: "tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}/`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: `python3 -m http.server ${PORT} --bind 127.0.0.1 --directory website`,
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: !process.env.CI,
    stderr: "ignore",      // Python lists every file it serves
  },
  projects: [
    // WebKit is the engine of Safari. `platform` makes the site script see an iPhone or iPad
    // (an iPad says it is a Mac with a touch screen), which is what it checks before loading videos early.
    { name: "iphone", use: { ...devices["iPhone 15"], platform: "iPhone" } },
    { name: "ipad", use: { ...devices["iPad (gen 7)"], platform: "MacIntel" } },
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
  ],
});
