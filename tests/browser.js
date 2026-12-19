import assert from "node:assert/strict";
import { chromium } from "@playwright/test";
import { preview } from "vite";
import { mkdirSync } from "node:fs";
mkdirSync("artifacts", { recursive: true });
const server = await preview({ preview: { host: "127.0.0.1", port: 0 } });
const base = "http://127.0.0.1:" + server.httpServer.address().port + "/";
let browser;
try {
  browser = await chromium.launch({
    channel: process.env.PW_CHANNEL || "chrome",
    args: ["--enable-gpu"],
  });
  const p = await browser.newPage({ viewport: { width: 1300, height: 860 } }),
    errors = [];
  p.setDefaultTimeout(10000);
  p.on("pageerror", (e) => errors.push(e.message));
  await p.route("**/*", (r) => {
    if (r.request().url().startsWith(base) && r.request().method() === "GET") return r.continue();
    errors.push("Unexpected request");
    return r.abort();
  });
  await p.goto(base);
  await p.waitForSelector("canvas");
  const status = () => p.locator("#status").innerText();
  const screenshot = async () => p.screenshot({ path: "artifacts/demo.png" });
  async function visible() {
    const colors = await p.locator("canvas").evaluate((el) => {
      const c = document.createElement("canvas");
      c.width = 120;
      c.height = 96;
      const g = c.getContext("2d");
      g.drawImage(el, 0, 0, 120, 96);
      const data = new Uint32Array(g.getImageData(0, 0, 120, 96).data.buffer);
      return new Set(data).size;
    });
    assert.ok(colors > 40, "expected shaded geometry, got " + colors + " colors");
  }

  assert.match(await status(), /Beacon.*7 parts/);
  await visible();
  await screenshot();
  await p.selectOption("#example", "orrery");
  assert.match(await status(), /Orrery.*5 parts/);
  await visible();
  await p.fill("#source", '{"parts":[{"shape":"unknown"}]}');
  await p.click("#render");
  assert.match(await status(), /Invalid/);
  await p.fill(
    "#source",
    '{"parts":[{"shape":"sphere","size":[0.2],"pos":[0,0,0],"color":"#ff5577"}]}',
  );
  await p.click("#render");
  assert.match(await status(), /1 part/);
  await visible();

  const { execFileSync } = await import("node:child_process");
  for (const name of ["beacon", "orrery"]) {
    const data = execFileSync("python3", ["recipe.py", "examples/" + name + ".json"], {
      encoding: "utf8",
    });
    await p.fill("#source", data);
    await p.click("#render");
    assert.match(await status(), /parts/);
    await visible();
  }
  await p.setViewportSize({ width: 375, height: 810 });
  assert.equal(await p.evaluate(() => document.documentElement.scrollWidth), 375);
  assert.deepEqual(errors, []);
  console.log("Browser checks passed with no external requests.");
} finally {
  await browser?.close();
  await server.close();
}
