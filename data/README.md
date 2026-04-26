# `/data/` — Geospatial Data Pipeline

This directory holds every geospatial artifact the European Geo-Ecological
Atlas backend reads at runtime, plus the (git-ignored) raw inputs from which
those artifacts are produced.

The backend never queries a database. It serves files from
`data/processed/` directly. See `ARCHITECTURE.md` §8 for the full file
contract.

## Layout

```
data/
├── raw/                                 # GIT-IGNORED. Raw shapefiles, ZIPs, etc.
│   └── .gitkeep
└── processed/                           # COMMITTED. Outputs of build_*.py.
    ├── countries_simplified.geojson     # FeatureCollection, ~50 features
    ├── countries/
    │   ├── FRA.geojson                  # one Feature per country, near-full detail
    │   └── ...
    ├── layers/
    │   ├── terrain.geojson
    │   ├── hydrology.geojson
    │   ├── vegetation.geojson
    │   └── agriculture.geojson
    └── cities/
        ├── FRA.geojson                  # Point FeatureCollection per country
        └── ...
```

All processed files are **GeoJSON RFC 7946** in **EPSG:4326** (lon/lat
degrees).

## Regenerating

From the repo root:

```bash
python backend/scripts/build_countries.py
python backend/scripts/build_layers.py
python backend/scripts/build_cities.py
```

The scripts are idempotent — rerunning overwrites outputs cleanly. Order
matters once: `build_cities.py` reads `countries/{ISO}.geojson` to look up
each country's capital, so run `build_countries.py` first.

Optional flags:

- `--raw-dir <path>` — override raw input dir (default `<repo>/data/raw`).
- `--processed-dir <path>` — override output dir (default = backend
  `Settings.data_dir`).
- `--log-level {DEBUG,INFO,WARNING,ERROR}` — default `INFO`.

### Required dependencies

The build scripts use `geopandas`, `shapely`, `pandas`, `requests`, and
`pyogrio`. Install via the optional `data` extra:

```bash
pip install -e "./backend[data]"
```

The runtime backend itself only needs the base dependencies — the `data`
extra is build-time only.

## Sources, licenses, preprocessing

### `countries_simplified.geojson` and `countries/{ISO}.geojson`

- **Source**: Natural Earth `ne_50m_admin_0_countries` (Cultural,
  1:50,000,000), with 1:110m or 1:10m fallbacks if 1:50m is unreachable.
- **URL**:
  `https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip`
- **License**: CC0 / Public Domain
  ([naturalearthdata.com/about/terms-of-use](https://www.naturalearthdata.com/about/terms-of-use/)).
- **Preprocessing**:
  - Filter to the European country set defined in `ARCHITECTURE.md` §10 Q7
    (EU-27 + UK, NOR, CHE, ISL, BIH, SRB, MKD, MNE, ALB, XKX, MDA, UKR,
    BLR, AND, MCO, LIE, SMR, VAT).
  - Reproject to EPSG:4326 if necessary.
  - `countries_simplified.geojson` is simplified at tolerance ≈ 0.05 deg
    (Douglas–Peucker, topology preserved).
  - `countries/{ISO}.geojson` is simplified at tolerance ≤ 0.001 deg
    (basically only vertex de-duplication) and carries the full
    `CountryMetadata` schema (`area_km2`, `population`, `capital`,
    `iso_a3`, `iso_a2`, `name`, `name_local`).
  - `area_km2` is computed in an equal-area projection (ESRI:54012 World
    Equal-Area Eckert IV) and rounded to two decimals.

### `cities/{ISO}.geojson`

- **Source**: Natural Earth `ne_50m_populated_places`, with
  `ne_10m_populated_places_simple` and `ne_110m_populated_places` as
  fallbacks.
- **URL**:
  `https://naciscdn.org/naturalearth/50m/cultural/ne_50m_populated_places.zip`
- **License**: CC0 / Public Domain.
- **Preprocessing**:
  - Filter places to the same European country set (matched on the
    populated-places `ISO_A3` / `ADM0_A3` columns).
  - Per country, keep capitals + cities with `SCALERANK <= 6` plus the top
    50 by `POP_MAX`, deduplicated. Capitals are always kept.
  - `city_id` slug = `"<iso3-lower>-<slug(name)>"`. Slug strips diacritics
    and replaces non-alphanumerics with hyphens. ID collisions inside a
    country are disambiguated with a numeric suffix.
  - `is_capital` is true if Natural Earth's `FEATURECLA` indicates an
    Admin-0 capital, *or* if the place name matches the country's
    `capital` field from the per-country metadata produced by
    `build_countries.py`.
  - `population` is `POP_MAX` (or `POP_MIN` fallback). `null` when
    Natural Earth has no value.
  - For any European country with no source rows, an empty
    `FeatureCollection` (or a single synthetic capital point at the
    country centroid) is written so the API never 404s on a valid ISO-3.

### `layers/hydrology.geojson`

- **Source**: Natural Earth `ne_50m_rivers_lake_centerlines` and
  `ne_50m_lakes`.
- **URLs**:
  - `https://naciscdn.org/naturalearth/50m/physical/ne_50m_rivers_lake_centerlines.zip`
  - `https://naciscdn.org/naturalearth/50m/physical/ne_50m_lakes.zip`
- **License**: CC0 / Public Domain.
- **Preprocessing**:
  - Filter to features whose bounding box intersects Europe
    `[-25, 34, 45, 72]`.
  - Light simplification (tolerance ≈ 0.02 deg).
  - Each feature carries `properties.class_name ∈ {"river", "lake"}` and
    optionally `properties.name`.
- **Fallback**: if both downloads fail, the script writes a small
  deterministic synthetic seed (20 rivers + 15 lakes) and emits a
  `WARNING`. Real production deployments must replace this.

### `layers/terrain.geojson`, `layers/vegetation.geojson`, `layers/agriculture.geojson`

> **These are SYNTHETIC SEED DATA, not real land-cover polygons.**

The scripts generate ~110–140 deterministic rotated-rectangle polygons per
layer distributed randomly (seeded RNG) across the European bounding box.
The class vocabularies are realistic, but the geometries are placeholders.

| Layer | `class_name` values | Synthetic `value` semantics |
|---|---|---|
| `terrain` | `alpine`, `mountain`, `lowland`, `coastal` | Indicative elevation in metres |
| `vegetation` | `coniferous_forest`, `broadleaf_forest`, `mixed_forest`, `mediterranean_shrubland` | Notional canopy density (0..1) |
| `agriculture` | `crops`, `vineyards`, `olive_groves` | Notional intensity (0..1) |

#### Production replacements

Before deploying for real users, replace these synthetic files with build
outputs derived from the following datasets:

- **Terrain** — Copernicus DEM GLO-30 / GLO-90
  ([spacedata.copernicus.eu](https://spacedata.copernicus.eu/)). Requires
  account registration. Vectorize elevation bands into polygons during
  build.
- **Vegetation + Agriculture** — Copernicus CORINE Land Cover
  ([land.copernicus.eu/pan-european/corine-land-cover](https://land.copernicus.eu/pan-european/corine-land-cover)).
  Map CORINE codes onto the `class_name` vocabulary above. Requires
  account registration; the dataset is ~1 GB per release.
- **Hydrology (high-resolution)** — HydroSHEDS / HydroRIVERS / HydroLAKES
  ([hydrosheds.org](https://www.hydrosheds.org/)) for richer river network
  topology than Natural Earth provides.

When swapping in the real datasets, the only constraint is that each
output remains a single FeatureCollection in EPSG:4326 with each feature's
`properties` containing at minimum a `class_name`. `value` and `name` are
optional. The build scripts can be extended (or replaced) module by module
without any backend code change.

## Determinism

All synthetic generation is driven by `random.Random(seed)` with module-
level seed constants in `backend/scripts/build_layers.py`. Re-running the
build with the same seeds produces byte-identical outputs.

## Versioning policy

`/data/raw/` is **git-ignored** (`.gitignore` enforces this). The raw
ZIPs/shapefiles are recreated on demand by re-running the build scripts
and should never be committed.

`/data/processed/` **is committed** so the backend can serve immediately
after a fresh clone, with no build step.
