import { test, expect } from "@playwright/test";
import { AxeBuilder } from "@axe-core/playwright";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const tiles = "https://tile.openstreetmap.org/**";
const asset = "**/generated/energy_analytics.json";
const data = () => readFile(join(process.env.EA_WEB_ROOT ?? "dist/candidate/web",
  "generated/energy_analytics.json"), "utf8").then(JSON.parse);
const zip = page => page.getByRole("combobox", { name: /^Postal area/ });
const segment = page => page.getByRole("combobox", { name: /^Customer segment/ });
const metric = page => page.getByRole("combobox", { name: "Map metric" });
const slider = page => page.getByRole("slider", { name: "Consumption reduction" });
const figures = page => page.locator("#scenario-results");

async function open(page) {
  await page.goto("./");
  await expect(zip(page)).toBeEnabled();
}

async function forceFallback(page) {
  await page.route(tiles, route => route.abort("blockedbyclient"));
}

test("subpath atlas synchronizes baseline, map controls, and exact scenario references", async ({ page }) => {
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await forceFallback(page);
  await open(page);
  await expect(page.locator("#context-status")).toContainText("Context map unavailable");
  await expect(page.locator("#totals")).toContainText("911.978");
  await expect(page.locator("#totals")).toContainText("$200,424.63");
  await expect(page.locator("#totals")).toContainText("1,000");
  await expect(page.getByRole("link", { name: /U.S. Census Bureau · 2020 ZCTAs/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "OpenStreetMap contributors" })).toBeVisible();
  const rights = page.getByRole("link", { name: /Proprietary proof of concept/ });
  await expect(rights).toHaveAttribute("href", "RIGHTS_NOTICE.txt");
  const notice = await page.request.get(new URL("RIGHTS_NOTICE.txt", page.url()).href);
  expect(notice.ok()).toBe(true);
  expect(await notice.text()).toContain("evaluation purposes");

  await page.locator('path[data-postal="08542"]').click({ position: { x: 15, y: 12 } });
  await expect(zip(page)).toHaveValue("08542");
  await page.locator("#comparison button").filter({ hasText: "08542" }).click();
  await expect(zip(page)).toHaveValue("all");
  await zip(page).selectOption("08542");
  await segment(page).selectOption("COMMERCIAL");
  await expect(page.locator("#totals")).toContainText("50");
  await page.getByRole("button", { name: "Reset filters" }).click();

  const shape = page.locator('path[data-postal="08540"]');
  const original = await shape.getAttribute("d");
  const chart = await page.locator("#comparison").innerText();
  await slider(page).focus();
  for (let point = 0; point < 10; point++) await page.keyboard.press("ArrowRight");
  await expect(figures(page)).toContainText("$18,242.44");
  await expect(figures(page)).toContainText("91.198 MWh");
  await expect(figures(page)).toContainText("$182,182.19");
  await expect(figures(page)).toContainText("9.10%");
  await expect(page.locator("#scenario-announcement")).toContainText("10% reduction");
  expectSame(await page.locator("#comparison").innerText(), chart);
  await expect(shape).toHaveAttribute("d", original);
  for (const value of ["billing", "customers", "energy", "energySavings", "financialSavings"]) {
    await metric(page).selectOption(value);
    await expect(metric(page)).toHaveValue(value);
  }
  const bounds = await page.locator(".legend-compact").innerText();
  await page.locator("#legend summary").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".legend-exact")).toContainText("15,606.57384");
  const sliderBox = await slider(page).boundingBox();
  await page.mouse.click(sliderBox.x + sliderBox.width - 2, sliderBox.y + sliderBox.height / 2);
  await expect(slider(page)).toHaveValue("30");
  await expect(figures(page)).toContainText("273.593 MWh");
  await expect(figures(page)).toContainText("$54,727.31");
  await expect(figures(page)).toContainText("638.385 MWh");
  await expect(figures(page)).toContainText("$145,697.32");
  await expect(figures(page)).toContainText("27.31%");
  expectSame(await page.locator(".legend-compact").innerText(), bounds);
  await page.getByRole("button", { name: "Zoom in" }).click();
  await expect(shape).not.toHaveAttribute("d", original);
  const zoomed = await shape.getAttribute("d");
  await zip(page).selectOption("08534");
  await expect(shape).toHaveAttribute("d", zoomed);
  await page.getByRole("button", { name: "Fit district" }).click();
  await expect(shape).not.toHaveAttribute("d", zoomed);
  await page.getByRole("button", { name: "Reset scenario" }).click();
  await expect(zip(page)).toHaveValue("08534");
  await expect(metric(page)).toHaveValue("financialSavings");
  await expect(slider(page)).toHaveValue("0");
  await segment(page).selectOption("INDUSTRIAL");
  await expect(page.locator("#scenario-note")).toContainText("No observed customers");
  await page.getByRole("button", { name: "Reset filters" }).click();
  await expect(metric(page)).toHaveValue("energy");
  await expect(zip(page)).toHaveValue("all");
  expect(errors).toEqual([]);
});

function expectSame(actual, expected) { expect(actual).toBe(expected); }

test("incomplete coverage remains explicit at rounded 100%, then financial projection is unavailable", async ({ page }) => {
  const payload = await data();
  const row = payload.records[0];
  row.unrated_consumption_kwh = "0.01";
  row.rated_consumption_kwh = (Number(row.consumption_kwh) - 0.01).toFixed(2);
  row.missing_rate_customer_count = 1;
  await forceFallback(page);
  await page.route(asset, route => route.fulfill({ json: payload }));
  await open(page);
  await expect(figures(page)).toContainText("100.00%");
  await expect(page.locator("#scenario-note")).toContainText("coverage is incomplete");
  await expect(figures(page)).toContainText("$0.00");
  await slider(page).focus();
  await page.keyboard.press("End");
  await expect(figures(page)).toContainText("273.593 MWh");
  await expect(figures(page)).toContainText("Unavailable");
  await expect(page.locator("#scenario-announcement")).toContainText("no known avoidable rate");
});

test("scenario announcement settles on the last slider input", async ({ page }) => {
  await forceFallback(page);
  await open(page);
  const status = page.locator("#scenario-announcement");
  await expect(status).toContainText("0% reduction");
  await slider(page).evaluate(input => {
    for (const value of [1, 2, 3]) {
      input.value = String(value);
      input.dispatchEvent(new Event("input", { bubbles: true }));
    }
  });
  await expect(figures(page)).toContainText("$5,472.73");
  await expect(status).toContainText("3% reduction");
});

test("district rejects a ZIP deficit despite sufficient district billing", async ({ page }) => {
  const payload = await data();
  for (const row of payload.records.filter(record => record.postal_code === "08542")) row.bill_amount = "0.01";
  await forceFallback(page);
  await page.route(asset, route => route.fulfill({ json: payload }));
  await open(page);
  await slider(page).focus();
  await page.keyboard.press("End");
  await expect(page.locator("#scenario-note")).toContainText("billing in a selected postal area");
  await zip(page).selectOption("08534");
  await expect(figures(page)).toContainText("$15,606.57");
});

for (const kind of ["missing", "malformed", "contradictory"]) {
  test(`${kind} analytical asset disables interaction`, async ({ page }) => {
    await forceFallback(page);
    const payload = await data();
    payload.records[0].missing_rate_customer_count = 0;
    payload.records[0].rated_consumption_kwh = "0.00";
    payload.records[0].unrated_consumption_kwh = payload.records[0].consumption_kwh;
    await page.route(asset, route => route.fulfill(kind === "missing" ? { status: 404 } :
      kind === "malformed" ? { body: "not JSON" } : { json: payload }));
    await page.goto("./");
    await expect(page.getByRole("alert")).toContainText("Atlas unavailable");
    await expect(zip(page)).toBeDisabled();
  });
}

for (const [name, width, height] of [["desktop", 1440, 900], ["laptop", 1280, 720], ["mobile", 390, 844]]) {
  test(`${name} responsive and targeted accessibility checks`, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    await forceFallback(page);
    await open(page);
    await expect(page.locator("#context-status")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await expect(slider(page)).toBeEnabled();
    await slider(page).focus();
    await page.keyboard.press("End");
    const results = await new AxeBuilder({ page })
      .withRules(["button-name", "document-title", "html-has-lang", "label", "link-name",
        "select-name", "color-contrast", "aria-input-field-name"]).analyze();
    expect(results.violations).toEqual([]);
    await page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
  });
}

test("opt-in live OpenStreetMap smoke", async ({ page }, info) => {
  test.skip(!process.env.EA_LIVE, "Live tile access is separate from the offline qualification.");
  await page.setViewportSize({ width: 1440, height: 900 });
  await open(page);
  await expect(page.locator("#map.live-context")).toBeVisible();
  await page.mouse.move(2, 2);
  await page.screenshot({ path: info.outputPath("desktop-baseline.png") });
  await metric(page).selectOption("financialSavings");
  await slider(page).focus();
  await page.keyboard.press("End");
  await expect(figures(page)).toContainText("$54,727.31");
  await page.mouse.move(2, 2);
  await page.screenshot({ path: info.outputPath("desktop-financial-30.png") });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Fit district" }).click();
  await expect(page.locator("#map.live-context")).toBeVisible();
  await page.screenshot({ path: info.outputPath("mobile-scenario.png"), fullPage: true });
});
