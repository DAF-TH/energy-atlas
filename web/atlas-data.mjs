export const POSTALS = ["08540", "08542", "08550", "08534"];
export const SEGMENTS = ["RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL"];
export const INITIAL = Object.freeze({ postal: "all", segment: "all", metric: "energy", reductionPercent: 0 });
export const METRICS = {
  energy: { name: "Energy consumption", unit: "kWh" },
  billing: { name: "Billed amount", unit: "USD" },
  customers: { name: "Billed customers", unit: "customers" },
  energySavings: { name: "Potential energy savings", unit: "kWh", scale: 4 },
  financialSavings: { name: "Potential financial savings", unit: "USD", scale: 8 },
};

const COLORS = ["#DCE3D0", "#B5C5A2", "#C5AD76", "#B87960"];
export const MAX_INTERACTIVE_REDUCTION = 30;
const SAVINGS_COLORS = ["#DCE3D0", "#A3B693", "#788C69", "#526B48"];
const UNAVAILABLE_COLOR = "#bfc3bb";
const EXCEPTION_COLOR = "#829582";
const EMPTY_COLOR = "#e9e7dd";
const GROUPS = new Intl.NumberFormat("en-US");

function requireValue(condition, message) {
  if (!condition) throw new Error(message);
}

export function scaledDecimal(value, scale) {
  requireValue(typeof value === "string" && new RegExp(`^\\d+\\.\\d{${scale}}$`).test(value),
    "Expected a nonnegative fixed-scale decimal string.");
  return BigInt(value.replace(".", ""));
}

function count(value) {
  requireValue(Number.isSafeInteger(value) && value >= 0, "Invalid customer count.");
  return BigInt(value);
}

const DECIMALS = {
  consumption_kwh: 2, bill_amount: 2, known_avoidable_cost: 6,
  rated_consumption_kwh: 2, unrated_consumption_kwh: 2,
};

function polygonParts(geometry) {
  if (geometry?.type === "Polygon") return [geometry.coordinates];
  if (geometry?.type === "MultiPolygon") return geometry.coordinates;
  return [];
}

function validRing(ring) {
  return Array.isArray(ring) && ring.length >= 4 && ring.every(point =>
    Array.isArray(point) && point.length === 2 && point.every(Number.isFinite) &&
    Math.abs(point[0]) <= 180 && Math.abs(point[1]) <= 90
  ) && ring[0][0] === ring.at(-1)[0] && ring[0][1] === ring.at(-1)[1];
}

export function validateAssets(geography, provenance, analytics) {
  requireValue(geography?.type === "FeatureCollection" &&
    Array.isArray(geography.features) && geography.features.length === POSTALS.length,
  "Expected four Census ZCTA features.");
  requireValue(provenance?.publisher === "U.S. Census Bureau" &&
    typeof provenance.dataset === "string" && provenance.dataset.trim() &&
    provenance.output_crs === "EPSG:4326" &&
    /^\d{4}-\d{2}-\d{2}$/.test(provenance.vintage) &&
    /^\d{4}-\d{2}-\d{2}$/.test(provenance.retrieval_date_utc) &&
    /^[a-f0-9]{64}$/.test(provenance.source_sha256) &&
    typeof provenance.source === "string" && new URL(provenance.source).protocol === "https:" &&
    Array.isArray(provenance.bounds) && provenance.bounds.length === 4 &&
    provenance.bounds.every(Number.isFinite), "Invalid Census source metadata.");

  const bounds = [Infinity, Infinity, -Infinity, -Infinity];
  const postalKeys = new Set();
  for (const feature of geography.features) {
    const props = feature?.properties;
    requireValue(feature?.type === "Feature" && POSTALS.includes(props?.postal_code) &&
      !postalKeys.has(props.postal_code) && typeof props.label === "string" && props.label.trim() &&
      props.boundary_type === "census_zcta" && props.source === provenance.source &&
      props.vintage === provenance.vintage, "Invalid or inconsistent postal boundary metadata.");
    postalKeys.add(props.postal_code);
    const parts = polygonParts(feature.geometry);
    requireValue(Array.isArray(parts) && parts.length && parts.every(part =>
      Array.isArray(part) && part.length && part.every(validRing)), "Invalid GeoJSON polygon coordinates.");
    for (const polygon of parts) {
      for (const ring of polygon) {
        for (const [lon, lat] of ring) {
          bounds[0] = Math.min(bounds[0], lon);
          bounds[1] = Math.min(bounds[1], lat);
          bounds[2] = Math.max(bounds[2], lon);
          bounds[3] = Math.max(bounds[3], lat);
        }
      }
    }
  }
  requireValue(bounds.every((value, index) => Math.abs(value - provenance.bounds[index]) < 1e-7) &&
    bounds[0] < bounds[2] && bounds[1] < bounds[3], "Geographic bounds do not match the source metadata.");

  const meta = analytics?.metadata;
  requireValue(meta?.schema_version === "1.0" && meta.dataset === "energy_billing" &&
    meta.country === "US" && meta.state === "NJ" && meta.currency === "USD" &&
    meta.locale === "en-US" && meta.synthetic === true && meta.geographic_status === "census_zcta" &&
    /^\d{4}-(0[1-9]|1[0-2])-01$/.test(meta.billing_period) && Array.isArray(analytics.records),
  "Unsupported analytical metadata or schema.");

  const observed = new Set();
  const combinations = new Set();
  const records = analytics.records.map(row => {
    const key = `${row?.postal_code}/${row?.customer_segment}`;
    requireValue(postalKeys.has(row?.postal_code) && SEGMENTS.includes(row.customer_segment) &&
      !combinations.has(key), "Invalid or duplicate analytical postal and segment keys.");
    combinations.add(key);
    observed.add(row.postal_code);
    const values = Object.fromEntries(Object.entries(DECIMALS).map(
      ([field, scale]) => [field, scaledDecimal(row[field], scale)],
    ));
    const customers = count(row.customer_count);
    const missing = count(row.missing_rate_customer_count);
    const operands = { postal: row.postal_code, segment: row.customer_segment, customers,
      energy: values.consumption_kwh, billing: values.bill_amount,
      avoidableCost: values.known_avoidable_cost, ratedEnergy: values.rated_consumption_kwh,
      unratedEnergy: values.unrated_consumption_kwh, missingRateCustomers: missing };
    validateOperands(operands);
    requireValue(customers > 0n, "Observed analytical records must have customers.");
    return operands;
  });
  requireValue(observed.size === postalKeys.size, "Analytical and geographic postal keys do not match.");
  return { geography, provenance, meta, records };
}

export function selection(state, action, value) {
  if (action === "reset") return { ...INITIAL };
  if (action === "resetScenario") return { ...state, reductionPercent: 0 };
  if (action === "polygon") return { ...state, postal: state.postal === value ? "all" : value };
  return { ...state, [action]: value };
}

export function summarize(records, postal, segment) {
  const result = { energy: 0n, billing: 0n, customers: 0n, observed: false,
    avoidableCost: 0n, ratedEnergy: 0n, unratedEnergy: 0n, missingRateCustomers: 0n,
    composition: Object.fromEntries(SEGMENTS.map(name => [name, 0n])) };
  for (const row of records) {
    if ((postal !== "all" && row.postal !== postal) || (segment !== "all" && row.segment !== segment)) continue;
    result.observed = true;
    result.energy += row.energy;
    result.billing += row.billing;
    result.customers += row.customers;
    for (const operand of ["avoidableCost", "ratedEnergy", "unratedEnergy", "missingRateCustomers"]) {
      result[operand] += row[operand];
    }
    result.composition[row.segment] += row.customers;
  }
  return result;
}

export function districtScale(records, segment, metric) {
  const areas = POSTALS.map(postal => ({ postal, ...summarize(records, postal, segment) }));
  const values = areas.filter(area => area.observed).map(area => area[metric]);
  const minimum = values.reduce((a, b) => a < b ? a : b, values[0] ?? 0n);
  const maximum = values.reduce((a, b) => a > b ? a : b, values[0] ?? 0n);
  const span = maximum - minimum;
  const classes = !values.length ? [] : span === 0n ?
    [{ low: minimum * 4n, high: maximum * 4n, color: COLORS[1] }] :
    COLORS.map((color, index) => ({
      low: minimum * 4n + span * BigInt(index),
      high: minimum * 4n + span * BigInt(index + 1), color,
    }));
  for (const area of areas) {
    const index = span ? Math.min(3, Number((area[metric] - minimum) * 4n / span)) : 0;
    area.color = area.observed ? classes[index].color : EMPTY_COLOR;
  }
  return { areas, classes, maximum, equal: values.length > 0 && span === 0n, emptyColor: EMPTY_COLOR };
}

// All ratios here have nonnegative operands. Presentation is the only rounding step.
function roundHalfUp(numerator, denominator) {
  return (2n * numerator + denominator) / (2n * denominator);
}

const OPERANDS = ["energy", "billing", "customers", "avoidableCost",
  "ratedEnergy", "unratedEnergy", "missingRateCustomers"];

function validateOperands(totals) {
  requireValue(OPERANDS.every(key => typeof totals[key] === "bigint" && totals[key] >= 0n) &&
    totals.ratedEnergy + totals.unratedEnergy === totals.energy &&
    totals.missingRateCustomers <= totals.customers &&
    (totals.ratedEnergy > 0n || totals.avoidableCost === 0n) &&
    (totals.unratedEnergy === 0n || totals.missingRateCustomers > 0n) &&
    (totals.ratedEnergy === 0n || totals.missingRateCustomers < totals.customers) &&
    (totals.customers > 0n || OPERANDS.every(key => totals[key] === 0n)),
  "Invalid scenario operands.");
}

export function calculateScenario(records, postal, segment, reductionPercent) {
  requireValue(Array.isArray(records) && (postal === "all" || POSTALS.includes(postal)) &&
    (segment === "all" || SEGMENTS.includes(segment)), "Invalid scenario scope.");
  requireValue(Number.isInteger(reductionPercent) && reductionPercent >= 0 && reductionPercent <= 100,
    "Expected whole percentage points from 0 to 100.");
  const selected = records.filter(row => (postal === "all" || row.postal === postal) &&
    (segment === "all" || row.segment === segment));
  for (const row of selected) {
    requireValue(POSTALS.includes(row.postal) && SEGMENTS.includes(row.segment), "Invalid scenario record scope.");
    validateOperands(row);
  }
  const totals = summarize(selected, "all", "all");
  const postalTotals = postal === "all" ? POSTALS.map(code => summarize(selected, code, "all")) : [totals];
  requireValue(OPERANDS.every(key => postalTotals.reduce((sum, area) => sum + area[key], 0n) === totals[key]),
    "District operands do not reconcile with the selected postal totals.");
  return projectScenario(totals, postalTotals, reductionPercent);
}

function projectScenario(totals, postalTotals, reductionPercent) {
  const { energy, billing, avoidableCost, ratedEnergy, unratedEnergy } = totals;
  const percent = BigInt(reductionPercent);
  // Scenario quantities use kWh at scale 4 and USD at scale 8.
  const energySavings = energy * percent;
  const remainingEnergy = energy * 100n - energySavings;
  const coverage = energy === 0n ? null : { numerator: ratedEnergy, denominator: energy };
  const baselineBilling = billing * 1000000n;
  let financialSavings = 0n;
  let financialStatus = "complete";
  if (percent > 0n && energy > 0n) {
    if (unratedEnergy > 0n) financialStatus = "missing-rates";
    else if (avoidableCost * percent > baselineBilling) financialStatus = "inconsistent-billing";
    else if (postalTotals.some(area => area.energy > 0n && area.avoidableCost * percent > area.billing * 1000000n)) {
      financialStatus = "inconsistent-postal";
    } else financialSavings = avoidableCost * percent;
  }
  if (financialStatus !== "complete") financialSavings = null;
  return {
    energySavings, remainingEnergy, coverage, financialStatus, financialSavings,
    remainingBilling: financialSavings === null ? null : baselineBilling - financialSavings,
    billingReduction: financialSavings === null || baselineBilling === 0n ? null :
      { numerator: financialSavings, denominator: baselineBilling },
  };
}

export function savingsScale(records, segment, metric, reductionPercent) {
  const areas = POSTALS.map(postal => ({ postal, ...summarize(records, postal, segment) }));
  const reference = areas.filter(area => area.observed)
    .map(area => calculateScenario(records, area.postal, segment, MAX_INTERACTIVE_REDUCTION)[metric])
    .filter(value => value !== null);
  const maximum = reference.reduce((max, value) => value > max ? value : max, 0n);
  const classes = !reference.length ? [] : maximum === 0n ?
    [{ low: 0n, high: 0n, color: SAVINGS_COLORS[0] }] :
    SAVINGS_COLORS.map((color, i) => ({ low: maximum * BigInt(i), high: maximum * BigInt(i + 1), color }));

  for (const area of areas) {
    const result = area.observed ? calculateScenario(records, area.postal, segment, reductionPercent) : null;
    area[metric] = result?.[metric] ?? null;
    const value = area[metric];
    area.status = !area.observed ? "empty" : value === null ? result.financialStatus :
      !reference.length && value === 0n ? "unscaled-zero" :
      !reference.length || value > maximum ? "outside-reference" : "available";
    area.color = area.status === "empty" ? EMPTY_COLOR :
      area.status === "unscaled-zero" ? SAVINGS_COLORS[0] :
      area.status === "outside-reference" ? EXCEPTION_COLOR :
      area.status !== "available" ? UNAVAILABLE_COLOR :
      classes[maximum > 0n ? Math.min(3, Number(value * 4n / maximum)) : 0].color;
  }
  return { areas, classes, maximum, equal: reference.length > 0 && maximum === 0n,
    noReference: reference.length === 0 && areas.some(area => area.observed),
    emptyColor: EMPTY_COLOR, unavailableColor: UNAVAILABLE_COLOR, exceptionColor: EXCEPTION_COLOR,
    zeroColor: SAVINGS_COLORS[0] };
}

export function formatScaled(value, scale, trim = false) {
  const base = 10n ** BigInt(scale);
  const integer = GROUPS.format(value / base);
  if (!scale) return integer;
  let fraction = String(value % base).padStart(scale, "0");
  if (trim) fraction = fraction.replace(/0+$/, "");
  return fraction ? `${integer}.${fraction}` : integer;
}

export function formatMetric(value, metric) {
  if (metric === "customers") return formatScaled(value, 0);
  const precision = METRICS[metric].scale ?? 2;
  const cents = roundHalfUp(value, 10n ** BigInt(precision - 2));
  return `${METRICS[metric].unit === "USD" ? "$" : ""}${formatScaled(cents, 2)}`;
}

export function formatMWh(centiKWh) {
  return formatScaled((centiKWh + 50n) / 100n, 3);
}

export function formatPercent(ratio) {
  return ratio === null ? "Unavailable" :
    `${formatScaled(roundHalfUp(ratio.numerator * 10000n, ratio.denominator), 2)}%`;
}

export function formatScenarioMWh(energy) {
  return formatScaled(roundHalfUp(energy, 10000n), 3);
}

export function formatBoundary(quarters, metric) {
  const precision = metric === "customers" ? 0 : METRICS[metric].scale ?? 2;
  return formatScaled(quarters * 25n, precision + 2, true);
}

export function compactBoundary(quarters, metric) {
  const thousand = 4000n * 10n ** BigInt(METRICS[metric].scale ?? 2);
  if (metric === "customers" || quarters < thousand) return formatBoundary(quarters, metric);
  const tenths = (quarters * 10n + thousand / 2n) / thousand;
  return `${formatScaled(tenths, 1, true)}k`;
}
