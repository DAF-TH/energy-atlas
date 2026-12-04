import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  POSTALS, INITIAL, validateAssets, summarize, selection, calculateScenario,
  savingsScale, districtScale, formatMetric, formatScenarioMWh, formatPercent,
} from "../web/atlas-data.mjs";

const assets = await Promise.all([
  "pilot_geography.geojson", "pilot_geography_metadata.json", "energy_analytics.json",
].map(async name => JSON.parse(await readFile(new URL(`../web/generated/${name}`, import.meta.url)))));
const { records } = validateAssets(...assets);

function row(overrides = {}) {
  return {
    postal: POSTALS[0], segment: "RESIDENTIAL", customers: 1n, energy: 10000n, billing: 1000n,
    ratedEnergy: 10000n, unratedEnergy: 0n, avoidableCost: 5000000n, missingRateCustomers: 0n,
    observed: true, ...overrides,
  };
}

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
    const result = calculateScenario(district, p);
    assert.equal(formatMetric(result.energySavings, "energySavings"), energy);
    assert.equal(formatMetric(result.financialSavings, "financialSavings"), money);
    assert.equal(formatMetric(result.remainingEnergy, "energySavings"), remainingEnergy);
    assert.equal(formatMetric(result.remainingBilling, "financialSavings"), remainingBill);
    assert.equal(formatPercent(result.billingReduction), billingReduction);
  }
  for (const p of [0, 1, 10, 30, 100]) {
    const result = calculateScenario(district, p);
    assert.equal(result.energySavings, district.energy * BigInt(p));
    assert.equal(result.financialSavings, district.avoidableCost * BigInt(p));
    assert.equal(result.energySavings + result.remainingEnergy, 9119780900n);
    assert.equal(result.financialSavings + result.remainingBilling, 20042463000000n);
    assert.equal(formatPercent(result.coverage), "100.00%");
  }
  for (const postal of POSTALS) {
    for (const segment of ["all", "RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL"]) {
      const totals = summarize(records, postal, segment);
      const result = calculateScenario(totals, 30);
      const matching = records.filter(r => r.postal === postal && (segment === "all" || r.segment === segment));
      assert.equal(totals.observed, matching.length > 0);
      assert.equal(result.financialSavings, matching.reduce((sum, r) => sum + r.avoidableCost * 30n, 0n));
    }
  }
});

test("engine rejects unsupported representations and inconsistent operands", () => {
  for (const p of [-1, 101, "10", NaN, Infinity, 0.1, null, 10n]) {
    assert.throws(() => calculateScenario(row(), p), /whole percentage/);
  }
  for (const override of [{ billing: -1n }, { ratedEnergy: 9n }, { avoidableCost: 50 },
    { missingRateCustomers: 2n }]) {
    assert.throws(() => calculateScenario(row(override), 0), /Invalid scenario operands/);
  }
});

test("fractional cents are preserved and display rounds half up", () => {
  const result = calculateScenario(row({ avoidableCost: 50000n }), 10);
  assert.equal(result.financialSavings, 500000n);
  assert.equal(formatMetric(result.financialSavings, "financialSavings"), "$0.01");
  assert.equal(result.remainingBilling + result.financialSavings, 1000000000n);
  assert.equal(formatScenarioMWh(5000n), "0.001");
  assert.equal(formatScenarioMWh(4999n), "0.000");
});

test("coverage, zero reduction and zero energy have explicit precedence", () => {
  const missing = row({ ratedEnergy: 2500n, unratedEnergy: 7500n, missingRateCustomers: 1n });
  const zero = calculateScenario(missing, 0);
  assert.equal(zero.financialSavings, 0n);
  assert.equal(zero.remainingBilling, 1000000000n);
  assert.equal(formatPercent(zero.coverage), "25.00%");
  const unavailable = calculateScenario(missing, 10);
  assert.equal(unavailable.financialStatus, "missing-rates");
  assert.equal(unavailable.financialSavings, null);
  assert.equal(unavailable.remainingBilling, null);
  assert.equal(unavailable.billingReduction, null);
  assert.equal(unavailable.energySavings, 100000n);
  assert.equal(unavailable.remainingEnergy, 900000n);
  const zeroEnergy = calculateScenario(row({ energy: 0n, ratedEnergy: 0n, avoidableCost: 0n,
    missingRateCustomers: 1n }), 30);
  assert.equal(zeroEnergy.coverage, null);
  assert.equal(zeroEnergy.financialSavings, 0n);
  assert.equal(zeroEnergy.remainingBilling, 1000000000n);
  const inactiveMissing = calculateScenario(row({ customers: 2n, missingRateCustomers: 1n }), 30);
  assert.equal(inactiveMissing.financialStatus, "complete");
  const freeRate = calculateScenario(row({ avoidableCost: 0n, billing: 0n }), 30);
  assert.equal(freeRate.financialSavings, 0n);
  assert.equal(freeRate.billingReduction, null);
  assert.equal(formatPercent(freeRate.coverage), "100.00%");
});

test("billing safeguard permits equality and rejects local deficits even when district billing is sufficient", () => {
  const exact = calculateScenario(row({ billing: 500n }), 100);
  assert.equal(exact.remainingBilling, 0n);
  assert.equal(formatPercent(exact.billingReduction), "100.00%");
  const anomalous = row({ billing: 1n });
  const invalid = calculateScenario(anomalous, 100);
  assert.equal(invalid.financialStatus, "inconsistent-billing");
  assert.equal(invalid.remainingBilling, null);
  assert.equal(invalid.financialSavings, null);
  assert.equal(invalid.remainingEnergy, 0n);
  assert.equal(calculateScenario(row({ billing: 0n }), 1).financialStatus, "inconsistent-billing");
  const healthy = row({ postal: POSTALS[1], billing: 10000n });
  const district = summarize([anomalous, healthy], "all", "all");
  assert.equal(calculateScenario(district, 30, [anomalous, healthy]).financialStatus, "inconsistent-postal");
  assert.equal(calculateScenario(healthy, 30).financialStatus, "complete");
});

test("stable reference scales distinguish available, zero, empty and unavailable areas", () => {
  const missing = row({ postal: POSTALS[1], ratedEnergy: 0n, unratedEnergy: 10000n,
    avoidableCost: 0n, missingRateCustomers: 1n });
  const healthy = row();
  const district = summarize([healthy, missing], "all", "all");
  assert.equal(calculateScenario(district, 30, [healthy, missing]).financialStatus, "missing-rates");
  assert.equal(calculateScenario(district, 0, [healthy, missing]).financialSavings, 0n);
  const start = savingsScale([healthy, missing], "all", "financialSavings", 0);
  const later = savingsScale([healthy, missing], "all", "financialSavings", 30);
  assert.deepEqual(start.classes, later.classes);
  assert.deepEqual(later.classes.map(entry => entry.low), [0n, 150000000n, 300000000n, 450000000n]);
  assert.equal(later.classes.at(-1).high, 600000000n);
  assert.equal(start.areas[1].financialSavings, 0n);
  assert.equal(later.areas[0].color, later.classes.at(-1).color);
  assert.equal(later.areas[1].status, "missing-rates");
  assert.equal(later.areas[2].status, "empty");
  assert.notEqual(later.areas[1].color, later.areas[2].color);
  const energy = savingsScale([healthy, missing], "all", "energySavings", 30);
  assert.equal(energy.areas[1].status, "available");
  assert.equal(energy.areas[1].energySavings, 300000n);
  const noReference = savingsScale([missing], "all", "financialSavings", 0);
  assert.equal(noReference.noReference, true);
  assert.equal(noReference.areas[1].status, "unscaled-zero");
  const zeroReference = savingsScale([row({ avoidableCost: 0n })], "all", "financialSavings", 30);
  assert.equal(zeroReference.equal, true);
  assert.equal(zeroReference.classes.length, 1);
});

test("class edges are exact and a valid current value beyond the reference keeps its value", () => {
  const rows = POSTALS.map((postal, i) => row({ postal, energy: BigInt(i + 1), ratedEnergy: BigInt(i + 1) }));
  const scale = savingsScale(rows, "all", "energySavings", 30);
  assert.equal(scale.areas[0].color, scale.classes[1].color);
  assert.equal(scale.areas[3].color, scale.classes[3].color);
  const anomaly = row({ billing: 100n });
  const tiny = row({ postal: POSTALS[1], avoidableCost: 1000n });
  const partial = savingsScale([anomaly, tiny], "all", "financialSavings", 1);
  assert.equal(partial.areas[0].status, "outside-reference");
  assert.equal(partial.areas[0].financialSavings, 5000000n);
  const absent = savingsScale([anomaly], "all", "financialSavings", 1);
  assert.equal(absent.noReference, true);
  assert.equal(absent.areas[0].financialSavings, 5000000n);
  assert.equal(absent.classes.length, 0);
});

test("reduction persists across controls while resets and baseline metrics retain their scope", () => {
  let state = selection(INITIAL, "reductionPercent", 17);
  state = selection(selection(selection(state, "postal", POSTALS[1]), "segment", "COMMERCIAL"), "metric", "billing");
  assert.equal(state.reductionPercent, 17);
  assert.deepEqual(selection(state, "resetScenario"), { ...state, reductionPercent: 0 });
  assert.deepEqual(selection(state, "reset"), INITIAL);
  assert.deepEqual(districtScale(records, state.segment, state.metric, 17),
    districtScale(records, state.segment, state.metric, 0));
});
