import {
  INITIAL, POSTALS, SEGMENTS, METRICS, validateAssets, selection, summarize,
  districtScale, formatMetric, formatMWh, formatBoundary, compactBoundary, formatScaled,
} from "./atlas-data.mjs";

const BASEMAP = {
  url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  maxZoom: 19,
};
const byId = id => document.getElementById(id);
const segmentLabel = { all: "All segments", RESIDENTIAL: "Residential", COMMERCIAL: "Commercial", INDUSTRIAL: "Industrial" };
const segmentColor = { RESIDENTIAL: "#788c69", COMMERCIAL: "#c5ad76", INDUSTRIAL: "#b87960" };
const period = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
let state = { ...INITIAL };
let data;
let map;
let boundaries;
const layers = new Map();
const labels = new Map();

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function link(text, href) {
  const node = element("a", text);
  node.href = href;
  return node;
}

function swatch(color) {
  const node = element("span", undefined, "swatch");
  node.style.setProperty("--swatch", color);
  node.setAttribute("aria-hidden", "true");
  return node;
}

async function fetchAsset(filename) {
  const response = await fetch(`generated/${filename}`);
  if (!response.ok) throw new Error(`${filename} returned HTTP ${response.status}.`);
  try {
    return await response.json();
  } catch {
    throw new Error(`${filename} contains invalid JSON.`);
  }
}

function change(action, value) {
  state = selection(state, action, value);
  render();
}

function fitDistrict() {
  const mobile = matchMedia("(max-width: 900px)").matches;
  const legendHeight = byId("legend").offsetHeight;
  map.fitBounds(boundaries.getBounds(), {
    paddingTopLeft: mobile ? [18, 37] : [38, 34],
    paddingBottomRight: mobile ? [18, legendHeight + 18] : [34, Math.min(legendHeight, 132) + 22],
    animate: false,
  });
}

function contains(ring, x, y) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function labelPoints(feature, bounds) {
  const parts = feature.geometry.type === "Polygon" ? [feature.geometry.coordinates] : feature.geometry.coordinates;
  const center = bounds.getCenter();
  const inside = ({ lng, lat }) => parts.some(([outer, ...holes]) =>
    contains(outer, lng, lat) && holes.every(hole => !contains(hole, lng, lat)));
  const points = [center];
  for (let column = 1; column < 20; column++) {
    for (let row = 1; row < 20; row++) {
      points.push({
        lng: bounds.getWest() + (bounds.getEast() - bounds.getWest()) * column / 20,
        lat: bounds.getSouth() + (bounds.getNorth() - bounds.getSouth()) * row / 20,
      });
    }
  }
  const distance = point => (point.lng - center.lng) ** 2 + (point.lat - center.lat) ** 2;
  return points.filter(inside).sort((a, b) => distance(a) - distance(b));
}

function avoidLabelCollisions() {
  const viewport = byId("map").getBoundingClientRect();
  const occupied = [byId("legend")];
  const zoom = byId("map").querySelector(".leaflet-control-zoom");
  if (zoom) occupied.push(zoom);
  if (!byId("context-status").hidden) occupied.push(byId("context-status"));
  const boxes = occupied.map(node => node.getBoundingClientRect());
  const order = [...labels.keys()].sort((a, b) =>
    Number(b === state.postal) - Number(a === state.postal) ||
    Number(b === "08542") - Number(a === "08542"));
  for (const code of order) {
    const { label, marker, points } = labels.get(code);
    const { width, height } = label.getBoundingClientRect();
    let placed = false;
    for (const point of points) {
      const pixel = map.latLngToContainerPoint(point);
      const left = viewport.left + pixel.x - width / 2;
      const top = viewport.top + pixel.y - height / 2;
      const right = left + width;
      const bottom = top + height;
      if (left < viewport.left + 4 || right > viewport.right - 4 ||
          top < viewport.top + 4 || bottom > viewport.bottom - 4) continue;
      if (boxes.some(box => left < box.right + 5 && right > box.left - 5 &&
          top < box.bottom + 5 && bottom > box.top - 5)) continue;
      marker.setLatLng(point);
      boxes.push({ left, top, right, bottom });
      placed = true;
      break;
    }
    label.style.visibility = placed ? "visible" : "hidden";
  }
}

function installMap() {
  map = L.map("map", { attributionControl: false, zoomAnimation: false, zoomSnap: 0.25, maxZoom: BASEMAP.maxZoom });
  const context = byId("context-status");
  const tiles = L.tileLayer(BASEMAP.url, { maxZoom: BASEMAP.maxZoom, referrerPolicy: "strict-origin-when-cross-origin" });
  let loaded = 0;
  let failed = 0;
  tiles.on("loading", () => { loaded = 0; failed = 0; });
  tiles.on("tileerror", () => { failed++; });
  tiles.on("tileload", () => { loaded++; });
  tiles.on("load", () => {
    if (failed) {
      context.textContent = loaded ? "Some contextual tiles are unavailable." : "Context map unavailable · district boundaries shown";
      context.hidden = false;
    } else {
      context.hidden = true;
    }
    byId("map").classList.toggle("live-context", loaded > 0 && !failed);
    avoidLabelCollisions();
  });
  boundaries = L.geoJSON(data.geography, {
    onEachFeature(feature, layer) {
      const code = feature.properties.postal_code;
      layers.set(code, layer);
      layer.on("click", () => change("polygon", code));
    },
  }).addTo(map);
  fitDistrict();
  for (const [code, layer] of layers) {
    const path = layer.getElement();
    // The postal selector supplies the equivalent keyboard action.
    path.setAttribute("data-postal", code);
    layer.bindTooltip(element("span", `${layer.feature.properties.label} · ${code}`));
    const points = labelPoints(layer.feature, layer.getBounds());
    if (!points.length) continue;
    const label = element("div", layer.feature.properties.label, "map-label");
    label.append(element("span", code));
    const marker = L.marker(points[0], { interactive: false, keyboard: false,
      icon: L.divIcon({ html: label, className: "atlas-marker", iconSize: [0, 0], iconAnchor: [0, 0] }),
    }).addTo(map);
    labels.set(code, { label, marker, points });
  }
  map.on("moveend zoomend", avoidLabelCollisions);
  new ResizeObserver(() => {
    map.invalidateSize({ pan: false });
    avoidLabelCollisions();
  }).observe(byId("map"));
  return tiles;
}

function renderLegend(scale) {
  const metric = METRICS[state.metric];
  const legend = byId("legend");
  const open = legend.querySelector("details")?.open ?? false;
  const compact = element("ul", undefined, "legend-compact");
  const exact = element("ul", undefined, "legend-exact");
  let abbreviated = false;
  function item(list, color, text) {
    const row = element("li");
    row.append(swatch(color), document.createTextNode(text));
    list.append(row);
  }
  for (const [index, entry] of scale.classes.entries()) {
    const low = formatBoundary(entry.low, state.metric);
    const high = formatBoundary(entry.high, state.metric);
    const shortLow = compactBoundary(entry.low, state.metric);
    const shortHigh = compactBoundary(entry.high, state.metric);
    const last = index === scale.classes.length - 1;
    const short = !scale.equal && shortLow !== shortHigh && (shortLow !== low || shortHigh !== high);
    abbreviated ||= short;
    const range = scale.equal ? `Equal values · ${low}` :
      last ? `${low}–${high} (inclusive)` : `${low} to < ${high}`;
    item(compact, entry.color, short ? `${shortLow}–${shortHigh}` :
      scale.equal ? range : last ? `${low}–${high}` : `${low}–<${high}`);
    item(exact, entry.color, range);
  }
  if (scale.areas.some(area => !area.observed)) {
    item(compact, scale.emptyColor, "No observed customers");
    item(exact, scale.emptyColor, "No observed customers");
  }
  legend.replaceChildren(element("h3", `${metric.name} · ${metric.unit}`), compact);
  if (abbreviated) {
    const details = element("details");
    details.append(element("summary", "Approx. ranges · exact bounds"), exact);
    details.open = open;
    details.addEventListener("toggle", avoidLabelCollisions);
    legend.append(details);
  }
}

function renderTotals(totals) {
  const entries = [
    ["Energy consumption", formatMWh(totals.energy), "MWh",
      `${formatMetric(totals.energy, "energy")} kWh`],
    ["Total billed", formatMetric(totals.billing, "billing")],
    ["Billed customers", formatMetric(totals.customers, "customers")],
  ];
  byId("totals").replaceChildren(...entries.map(([term, value, unit, precise]) => {
    const row = element("div");
    const number = element("dd", value);
    if (unit) number.append(element("small", unit));
    if (precise) number.title = precise;
    row.append(element("dt", term), number);
    return row;
  }));
}

const comparisonButtons = new Map();
function renderComparison(scale) {
  byId("comparison-detail").textContent = `District-wide · ${segmentLabel[state.segment]} · ${METRICS[state.metric].unit}`;
  for (const area of scale.areas) {
    const button = comparisonButtons.get(area.postal);
    const selected = state.postal === area.postal;
    button.setAttribute("aria-pressed", selected);
    const bar = element("span", undefined, "bar");
    bar.setAttribute("aria-hidden", "true");
    const fill = element("span");
    // Ratio is for graphical width only. All reported numbers remain exact.
    const share = scale.maximum ? Number(area[state.metric] * 10000n / scale.maximum) / 100 : 0;
    fill.style.setProperty("--share", `${share}%`);
    fill.style.setProperty("--swatch", area.color);
    bar.append(fill);
    const value = area.observed ? formatMetric(area[state.metric], state.metric) : "No observations";
    button.replaceChildren(element("span", area.postal), bar, element("span", value));
    button.setAttribute("aria-label", `${layers.get(area.postal).feature.properties.label}, ${area.postal}: ${value}`);
  }
}

function renderComposition(totals) {
  const host = byId("composition");
  host.replaceChildren();
  if (totals.customers > 0n) {
    const dots = element("div", undefined, "dots");
    dots.setAttribute("aria-hidden", "true");
    let cumulative = 0n;
    let drawn = 0;
    for (const segment of SEGMENTS) {
      cumulative += totals.composition[segment];
      const end = Number((200n * cumulative + totals.customers) / (2n * totals.customers));
      for (; drawn < end; drawn++) {
        const dot = element("span", undefined, "dot");
        dot.style.setProperty("--swatch", segmentColor[segment]);
        dots.append(dot);
      }
    }
    host.append(dots, element("p", "Each dot represents about 1% of selected customers.", "detail"));
  } else {
    host.append(element("p", "No observed customers for this selection.", "detail"));
  }
  const list = element("ul", undefined, "segment-list");
  for (const segment of SEGMENTS) {
    const number = totals.composition[segment];
    const percent = totals.customers ?
      (20000n * number + totals.customers) / (2n * totals.customers) : null;
    const item = element("li", undefined, "segment-count");
    item.append(swatch(segmentColor[segment]), element("span", segmentLabel[segment]),
      element("strong", `${formatMetric(number, "customers")}${percent === null ? "" : ` · ${formatScaled(percent, 2)}%`}`));
    list.append(item);
  }
  host.append(list);
}

function render() {
  for (const id of ["postal", "segment", "metric"]) byId(id).value = state[id];
  const selected = layers.get(state.postal);
  byId("scope").textContent = selected?.feature.properties.label ?? "Princeton District";
  byId("scope-detail").textContent = [
    selected?.feature.properties.postal_code, segmentLabel[state.segment], byId("period").textContent,
  ].filter(Boolean).join(" · ");
  const scale = districtScale(data.records, state.segment, state.metric);
  for (const area of scale.areas) {
    const layer = layers.get(area.postal);
    layer.setStyle({
      fillColor: area.color, fillOpacity: .40, opacity: 1,
      color: state.postal === area.postal ? "#344738" : "#657365",
      weight: state.postal === area.postal ? 2.7 : 1.15,
      dashArray: area.observed ? null : "4 3",
    });
  }
  selected?.bringToFront();
  renderLegend(scale);
  const totals = summarize(data.records, state.postal, state.segment);
  renderTotals(totals);
  renderComparison(scale);
  renderComposition(totals);
  avoidLabelCollisions();
}

async function boot() {
  data = validateAssets(...await Promise.all([
    fetchAsset("pilot_geography.geojson"), fetchAsset("pilot_geography_metadata.json"),
    fetchAsset("energy_analytics.json"),
  ]));
  if (!globalThis.L) throw new Error("The local Leaflet files could not be loaded.");
  byId("period").textContent = period.format(new Date(`${data.meta.billing_period}T00:00:00Z`));
  const tiles = installMap();
  for (const code of POSTALS) {
    const label = layers.get(code).feature.properties.label;
    const option = element("option", `${code} · ${label}`);
    option.value = code;
    byId("postal").append(option);
    const row = element("li");
    const button = element("button");
    button.type = "button";
    button.addEventListener("click", () => change("polygon", code));
    comparisonButtons.set(code, button);
    row.append(button);
    byId("comparison").append(row);
  }
  byId("map-source").append(
    link("U.S. Census Bureau · 2020 ZCTAs", data.provenance.source),
    document.createTextNode(" · © "), link("OpenStreetMap contributors", "https://www.openstreetmap.org/copyright"),
  );
  byId("notes-source").textContent =
    `Synthetic billing data · Census ZCTAs approximate ZIP delivery areas. Boundary vintage: ${data.provenance.vintage}.`;
  for (const id of ["postal", "segment", "metric"]) {
    byId(id).addEventListener("change", event => change(id, event.target.value));
  }
  byId("reset").addEventListener("click", () => change("reset"));
  byId("fit").addEventListener("click", fitDistrict);
  for (const id of ["legend", "analysis", "map-source"]) byId(id).hidden = false;
  render();
  fitDistrict();
  tiles.addTo(map);
  byId("load-status").hidden = true;
  for (const id of ["postal", "segment", "metric", "reset", "fit"]) byId(id).disabled = false;
}

boot().catch(error => {
  const status = byId("load-status");
  status.textContent = `Atlas unavailable. ${error.message} Prepare and validate the three generated assets, serve the web directory over HTTP, then reload.`;
  status.setAttribute("role", "alert");
});
