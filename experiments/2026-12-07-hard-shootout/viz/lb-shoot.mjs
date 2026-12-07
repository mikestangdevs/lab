// Render the leaderboard: 1:1 at 2048 px (1024 CSS x2) and 16:9 at 1920x1080 (1280 CSS x1.5). Also the repo dashboard.
import puppeteer from "puppeteer-core";
const [base, outDir] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox", "--force-color-profile=srgb"] });
const page = await browser.newPage();
for (const [v, w, h, dsf] of [["lb11", 1024, 1024, 2], ["lb16", 1280, 720, 1.5], ["dashboard", 1600, 1200, 2]]) {
  await page.setViewport({ width: w, height: h, deviceScaleFactor: dsf });
  await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }, { name: "prefers-color-scheme", value: "dark" }]);
  await page.goto(`${base}/?view=${v}`, { waitUntil: "networkidle0" });
  await page.waitForSelector("#frame", { timeout: 15000 });
  await page.evaluate(() => document.fonts.ready);
  await new Promise((r) => setTimeout(r, 1500));
  const el = await page.$("#frame");
  await el.screenshot({ path: `${outDir}/${v === "lb11" ? "leaderboard-1x1" : v === "lb16" ? "leaderboard-16x9" : "dashboard"}.png` });
  console.log("saved", v);
}
await browser.close();
