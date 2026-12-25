import binary from "@sparticuz/chromium";
import { chromium } from "playwright-core";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM || (await binary.executablePath()),
  args: ["--no-sandbox"],
});
try {
  const ctx = await browser.newContext({
    viewport: { width: 360, height: 800 },
  });
  const p = await ctx.newPage();
  await p.clock.install();
  let reads = 0;
  p.on("request", (r) => {
    if (r.url().includes("/api/vao-status")) reads++;
  });
  await p.goto("http://127.0.0.1:8163/");
  await p.getByText(/Falta una fuente/).waitFor({ timeout: 5000 });
  const before = reads;
  const next = p.waitForResponse((r) => r.url().includes("/api/vao-status"), {
    timeout: 5000,
  });
  await p.clock.fastForward(60001);
  await next;
  assert.equal(reads, before + 1);
  await p.locator("select").first().selectOption("C58-IN");
  await p.getByRole("button", { name: /Actualizar/ }).click();
  await p.getByText(/Fuente y cobertura/).click();
  await p.getByText(/SCT ·/).waitFor({ timeout: 3000 });
  await p.getByText(/Laboratorio/).focus();
  await p.keyboard.press("Enter");
  await p.keyboard.press("Tab");
  assert(
    await p
      .locator("select")
      .last()
      .evaluate((el) => el === document.activeElement),
  );
  for (const status of ["SOLO", "TWO", "REVERSE", "CLOSED", "UNKNOWN"]) {
    await p.locator("select").last().selectOption(status);
    await p.getByText(/DEMO ·/).waitFor();
    assert(await p.evaluate(() => document.documentElement.scrollWidth <= 360));
    assert.equal(
      await p.locator("h2").last().innerText(),
      {
        SOLO: "Abierto para 0",
        TWO: "Solo 2 o más",
        REVERSE: "Sentido contrario",
        CLOSED: "Cerrado",
        UNKNOWN: "Sin verificar",
      }[status],
    );
    assert.match(await p.locator("h2").first().innerText(), /Sin verificar/);
  }
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 360));
  const audit = await new AxeBuilder({ page: p }).analyze();
  console.log(
    audit.violations.map((v) => [v.id, v.nodes.map((n) => n.target.join())]),
  );
  await p.setViewportSize({ width: 1280, height: 800 });
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 1280));
  await p.locator("select").first().selectOption("A6-OUT");
  await p.getByText(/Falta una fuente/).waitFor({ timeout: 5000 });
  assert.equal(await p.locator("h2").count(), 1);
  await p.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  await ctx.setOffline(true);
  await p
    .locator("section")
    .getByText(/Consulta interrumpida/)
    .waitFor({ timeout: 3000 });
  await ctx.setOffline(false);
  await p.getByText(/Falta una fuente/).waitFor({ timeout: 5000 });
  await ctx.setOffline(true);
  await p.reload();
  await p
    .getByRole("heading", { name: /Sin verificar/ })
    .first()
    .waitFor({ timeout: 5000 });
  assert.equal(audit.violations.length, 0);
  console.log("OK móvil, demo, axe y recarga offline");
} finally {
  await browser.close();
}
