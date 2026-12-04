import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  INITIAL, POSTALS, validateAssets, districtScale, summarize, selection,
  scaledDecimal, formatMWh, formatMetric, formatBoundary, compactBoundary,
} from "../web/atlas-data.mjs";

const files = ["pilot_geography.geojson", "pilot_geography_metadata.json", "energy_analytics.json"];
const assets = await Promise.all(files.map(async name =>
  JSON.parse(await readFile(new URL(`../web/generated/${name}`, import.meta.url), "utf8"))));
const { records } = validateAssets(...assets);

test("accepts the approved assets and rejects inconsistencies before interaction", () => {
  assert.equal(records.length, 8);
  for (const change of [
    ([geo]) => { geo.features[1].properties.postal_code = geo.features[0].properties.postal_code; },
    ([geo]) => { geo.features[0].properties.vintage = "2023-01-01"; },
    (([, meta]) => { meta.bounds.reverse(); }),
    (([, meta]) => { delete meta.source_sha256; }),
    (([, , analytics]) => { analytics.metadata.schema_version = "2.0"; }),
    (([, , analytics]) => { analytics.metadata.synthetic = false; }),
    (([, , analytics]) => { analytics.metadata.locale = "es-US"; }),
    (([, , analytics]) => { analytics.metadata.currency = "EUR"; }),
    (([, , analytics]) => { analytics.records = analytics.records.filter(row => row.postal_code !== "08534"); }),
    (([, , analytics]) => { analytics.records[0].postal_code = 8534; }),
    (([, , analytics]) => { analytics.records[0].bill_amount = "Infinity"; }),
    (([, , analytics]) => { delete analytics.records[0].known_avoidable_cost; }),
    (([, , analytics]) => { analytics.records[0].customer_count = 1.5; }),
    (([, , analytics]) => { analytics.records[0].unrated_consumption_kwh = "1.00"; }),
  ]) {
    const modified = structuredClone(assets);
    change(modified);
    assert.throws(() => validateAssets(...modified), Error);
  }
});

test("regional and scoped KPIs reconcile exactly, including the absent Industrial segment", () => {
  const district = summarize(records, "all", "all");
  assert.equal(district.energy, 91197809n);
  assert.equal(formatMWh(district.energy), "911.978");
  assert.equal(formatMetric(district.billing, "billing"), "$200,424.63");
  assert.equal(district.customers, 1000n);
  assert.deepEqual(district.composition, { RESIDENTIAL: 850n, COMMERCIAL: 150n, INDUSTRIAL: 0n });
  assert.equal(summarize(records, "08534", "all").billing, 5727195n);
  assert.equal(summarize(records, "all", "COMMERCIAL").customers, 150n);
  assert.equal(summarize(records, "08542", "COMMERCIAL").customers, 50n);
  const empty = summarize(records, "08542", "INDUSTRIAL");
  assert.equal(empty.observed, false);
  assert.equal(empty.energy, 0n);
  assert.equal(empty.billing, 0n);
});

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

test("compact legend labels round independently of the exact class boundaries", () => {
  const scale = districtScale(records, "COMMERCIAL", "billing");
  const first = scale.classes[0];
  assert.equal(compactBoundary(first.low, "billing"), "2.2k");
  assert.equal(compactBoundary(first.high, "billing"), "8.6k");
  assert.equal(formatBoundary(first.low, "billing"), "2,175.45");
  assert.equal(formatBoundary(first.high, "billing"), "8,597.5225");
  assert.equal(scale.classes[1].low, first.high);
  assert.equal(compactBoundary(100000n, "customers"), "25,000");
});
