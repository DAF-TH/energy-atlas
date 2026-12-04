import assert from "node:assert/strict";
import test from "node:test";
import {
  INITIAL, POSTALS, districtScale, selection,
  scaledDecimal, formatMWh, formatBoundary,
} from "../web/atlas-data.mjs";

test("parses and rounds exactly without binary-floating accumulation", () => {
  assert.equal(scaledDecimal("0.10", 2) + scaledDecimal("0.20", 2), 30n);
  assert.equal(scaledDecimal("182424.352400", 6), 182424352400n);
  assert.equal(formatMWh(150n), "0.002");
  assert.equal(formatMWh(149n), "0.001");
  for (const invalid of ["1.5", "-1.50", "NaN", "1e+3", Infinity, 5.22]) {
    assert.throws(() => scaledDecimal(invalid, 2));
  }
});

test("equal interval boundaries include lower edges and the overall maximum", () => {
  const fixtures = POSTALS.map((postal, i) => ({ postal, segment: "RESIDENTIAL",
    customers: 1n, energy: [0n, 1n, 2n, 4n][i], billing: 50n,
    avoidableCost: 0n, ratedEnergy: [0n, 1n, 2n, 4n][i], unratedEnergy: 0n, missingRateCustomers: 0n }));
  const energy = districtScale(fixtures, "all", "energy");
  assert.deepEqual(energy.areas.map(area => area.color), energy.classes.map(item => item.color));
  assert.equal(formatBoundary(energy.classes[1].low, "energy"), "0.01");
  assert.equal(formatBoundary(energy.classes.at(-1).high, "energy"), "0.04");
  const billing = districtScale(fixtures, "all", "billing");
  assert.equal(billing.equal, true);
  assert.equal(new Set(billing.areas.map(area => area.color)).size, 1);
  assert.notEqual(energy.areas[0].color, energy.emptyColor);
  const missing = districtScale(fixtures, "INDUSTRIAL", "energy");
  assert.deepEqual(missing.classes, []);
  assert(missing.areas.every(area => !area.observed && area.color === missing.emptyColor));
});

test("polygon toggle, controls and reset share a selection model", () => {
  const selected = selection(INITIAL, "polygon", "08534");
  assert.equal(selected.postal, "08534");
  assert.equal(selection(selected, "polygon", "08534").postal, "all");
  const updated = selection(selection(selected, "segment", "COMMERCIAL"), "metric", "billing");
  assert.deepEqual(updated, { postal: "08534", segment: "COMMERCIAL", metric: "billing", reductionPercent: 0 });
  assert.deepEqual(selection(updated, "reset"), INITIAL);
});
