import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { POSTALS, validateAssets, summarize, calculateScenario, formatMWh,
  formatMetric, formatPercent, districtScale, compactBoundary, formatBoundary } from "../web/atlas-data.mjs";

const files = ["pilot_geography.geojson", "pilot_geography_metadata.json", "energy_analytics.json"];
const assets = await Promise.all(files.map(async name =>
  JSON.parse(await readFile(new URL(`../web/generated/${name}`, import.meta.url)))));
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

test("pilot scenarios preserve exact products and reconcile before display rounding", () => {
  const district = summarize(records, "all", "all");
  assert.equal(district.avoidableCost, 182424352400n);
  assert.equal(district.ratedEnergy, 91197809n);
  const examples = [
    [0, "0.00", "$0.00", "911,978.09", "$200,424.63", "0.00%"],
    [10, "91,197.81", "$18,242.44", "820,780.28", "$182,182.19", "9.10%"],
    [30, "273,593.43", "$54,727.31", "638,384.66", "$145,697.32", "27.31%"],
  ];
  for (const [p, energy, money, remainingEnergy, remainingBill, billingReduction] of examples) {
    const result = calculateScenario(records, "all", "all", p);
    assert.equal(formatMetric(result.energySavings, "energySavings"), energy);
    assert.equal(formatMetric(result.financialSavings, "financialSavings"), money);
    assert.equal(formatMetric(result.remainingEnergy, "energySavings"), remainingEnergy);
    assert.equal(formatMetric(result.remainingBilling, "financialSavings"), remainingBill);
    assert.equal(formatPercent(result.billingReduction), billingReduction);
  }
  for (const p of [0, 1, 10, 30, 100]) {
    const result = calculateScenario(records, "all", "all", p);
    assert.equal(result.energySavings, district.energy * BigInt(p));
    assert.equal(result.financialSavings, district.avoidableCost * BigInt(p));
    assert.equal(result.energySavings + result.remainingEnergy, 9119780900n);
    assert.equal(result.financialSavings + result.remainingBilling, 20042463000000n);
    assert.equal(formatPercent(result.coverage), "100.00%");
  }
  for (const postal of POSTALS) {
    for (const segment of ["all", "RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL"]) {
      const totals = summarize(records, postal, segment);
      const result = calculateScenario(records, postal, segment, 30);
      const matching = records.filter(r => r.postal === postal && (segment === "all" || r.segment === segment));
      assert.equal(totals.observed, matching.length > 0);
      assert.equal(result.financialSavings, matching.reduce((sum, r) => sum + r.avoidableCost * 30n, 0n));
    }
  }
});
