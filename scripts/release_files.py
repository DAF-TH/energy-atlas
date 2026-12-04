"""Shared allowlist for the packaged and published static site."""

APP = ("index.html", "atlas.css", "atlas.mjs", "atlas-data.mjs")
VENDOR = (
    "LICENSE", "leaflet.css", "leaflet.js", "images/layers.png", "images/layers-2x.png",
    "images/marker-icon.png", "images/marker-icon-2x.png", "images/marker-shadow.png",
)
RUNTIME_DATA = ("pilot_geography.geojson", "pilot_geography_metadata.json", "energy_analytics.json")
WEB = set(APP) | {f"vendor/leaflet/{name}" for name in VENDOR} | {f"generated/{name}" for name in RUNTIME_DATA}
NOTICES = ("THIRD_PARTY_NOTICES.md", "RIGHTS_NOTICE.txt")
MANIFEST = "SHA256SUMS.txt"
DEPLOYMENT_CONTROL_FILES = frozenset({".nojekyll"})
PUBLIC = WEB | set(NOTICES) | DEPLOYMENT_CONTROL_FILES | {"release.json", MANIFEST}
HTTP_PUBLIC = PUBLIC - DEPLOYMENT_CONTROL_FILES
PRODUCT = "EnergyAtlas — Princeton Edition"
SITE = "https://daf-th.github.io/energy-atlas/"
