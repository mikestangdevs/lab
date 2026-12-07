// Render each view with headless Chrome and save PNGs. Reduced motion so nothing is mid-animation.
import puppeteer from "puppeteer-core";
const [base, outDir, ...views] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox", "--force-color-profile=srgb"] });
const page = await browser.newPage();
await page.setViewport({ width: 1600, height: 900, deviceScaleFactor: 2 });
await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }, { name: "prefers-color-scheme", value: "dark" }]);
for (const v of views) {
  await page.goto(`${base}/?view=${v}`, { waitUntil: "networkidle0" });
  await page.waitForSelector("#frame", { timeout: 15000 });
  await new Promise((r) => setTimeout(r, 2500));
  const el = await page.$("#frame");
  await el.screenshot({ path: `${outDir}/${v}.png` });
  console.log("saved", v);
}
await browser.close();
