# European Geo-Ecological Atlas — Architecture

> Status: Accepted. This document is the single source of truth for structure, contracts, and conventions. Engineers must follow it. Deviations require an updated ADR section here.

---

## 0. Stack Decision: Leaflet vs Mapbox GL JS

**Decision: Leaflet (with `react-leaflet` v4).**

Justification: This project is a layered GeoJSON exploration tool, not a high-performance vector tile renderer. Leaflet's raster + GeoJSON model is simpler, has zero token/billing concerns, and the project's per-bbox GeoJSON streaming strategy aligns with Leaflet's strengths. Mapbox GL JS would add vendor lock-in, an access-token requirement, and complexity (vector tile pipelines) we explicitly do not need.

---

## 1. Directory Structure

```
europe_atlas_project/
├── ARCHITECTURE.md
├── README.md
├── .gitignore                          # excludes /data/raw/, .venv/, node_modules/
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── .eslintrc.cjs
│   ├── .prettierrc
│   ├── public/
│   │   └── favicon.svg
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api/
│       │   ├── client.ts                # fetch wrapper, base URL, error envelope parsing
│       │   ├── countries.ts             # getCountries(), getCountry(id)
│       │   ├── layers.ts                # getLayer(name, bbox, zoom)
│       │   └── cities.ts                # getCities(countryId)
│       ├── components/
│       │   ├── map/
│       │   │   ├── AtlasMap.tsx         # top-level Leaflet container
│       │   │   ├── CountriesLayer.tsx   # Europe-overview layer
│       │   │   ├── CountryFocusLayer.tsx
│       │   │   ├── CitiesLayer.tsx
│       │   │   ├── DynamicLayer.tsx     # bbox-driven layer (terrain/hydro/etc.)
│       │   │   └── BboxWatcher.tsx      # debounced moveend → store update
│       │   ├── panels/
│       │   │   ├── LayerTogglePanel.tsx
│       │   │   ├── LayerToggleRow.tsx
│       │   │   ├── BreadcrumbBar.tsx    # Europe › France › Paris
│       │   │   └── CountryInfoPanel.tsx
│       │   └── ui/
│       │       ├── Slider.tsx
│       │       ├── Checkbox.tsx
│       │       └── Spinner.tsx
│       ├── hooks/
│       │   ├── useDebouncedBbox.ts
│       │   ├── useCountries.ts
│       │   ├── useCountry.ts
│       │   ├── useCities.ts
│       │   └── useLayerData.ts
│       ├── state/
│       │   ├── store.ts                 # zustand root
│       │   ├── viewMode.ts              # EUROPE | COUNTRY | CITY state machine
│       │   ├── layerToggles.ts          # layer toggle slice
│       │   └── selection.ts             # selectedCountryId, selectedCityId, bbox
│       ├── types/
│       │   ├── geojson.ts               # narrowed GeoJSON types
│       │   ├── api.ts                   # response interfaces
│       │   └── layers.ts                # LayerName, LayerGroup, LayerToggle
│       ├── lib/
│       │   ├── bbox.ts                  # leafletBoundsToBboxParam()
│       │   ├── zoom.ts                  # zoom-level helpers
│       │   └── format.ts                # number/area formatting
│       ├── styles/
│       │   ├── tokens.css
│       │   ├── global.css
│       │   └── map.css
│       └── config/
│           └── env.ts                   # VITE_API_BASE_URL
│
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock                          # or poetry.lock
│   ├── .python-version                  # 3.11
│   ├── ruff.toml
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                      # FastAPI app, CORS, middleware wiring
│   │   ├── config.py                    # settings (data dir, allowed origins)
│   │   ├── logging_config.py
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   └── timing.py                # response-time logging middleware
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── health.py                # GET /health
│   │   │   ├── countries.py             # GET /countries, /countries/{id}
│   │   │   ├── layers.py                # GET /layers/{layer_name}
│   │   │   └── cities.py                # GET /cities/{country_id}
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── countries_service.py
│   │   │   ├── layers_service.py
│   │   │   ├── cities_service.py
│   │   │   └── geo_io.py                # GeoJSON file read + caching
│   │   ├── geo/
│   │   │   ├── __init__.py
│   │   │   ├── bbox.py                  # parse "minLon,minLat,maxLon,maxLat"
│   │   │   ├── clip.py                  # clip GeoDataFrame by bbox
│   │   │   └── simplify.py              # zoom → tolerance, simplify helper
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── common.py                # ErrorResponse, BBox
│   │   │   ├── countries.py             # CountryFeature, CountryFC, CountryDetail
│   │   │   ├── layers.py                # LayerName enum, LayerFC
│   │   │   └── cities.py                # CityFeature, CityFC
│   │   └── errors.py                    # exception handlers, JSON error envelope
│   ├── scripts/
│   │   ├── build_countries.py           # /data/raw → countries_simplified.geojson + per-country
│   │   ├── build_layers.py              # raw rasters/shapefiles → /data/processed/layers/*.geojson
│   │   └── build_cities.py              # raw cities CSV/GeoJSON → /data/processed/cities/*.geojson
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_health.py
│       ├── test_countries.py
│       ├── test_layers.py
│       ├── test_cities.py
│       └── test_bbox.py
│
└── data/
    ├── raw/                             # GIT-IGNORED. Source shapefiles/rasters
    │   └── .gitkeep
    └── processed/
        ├── countries_simplified.geojson
        ├── countries/
        │   ├── FRA.geojson
        │   ├── DEU.geojson
        │   ├── ESP.geojson
        │   └── ...                      # one per ISO-3
        ├── layers/
        │   ├── terrain.geojson
        │   ├── hydrology.geojson
        │   ├── vegetation.geojson
        │   └── agriculture.geojson
        └── cities/
            ├── FRA.geojson
            ├── DEU.geojson
            └── ...
```

---

## 2. State Machine — View Modes

The frontend has exactly three view modes. The state machine lives in `frontend/src/state/viewMode.ts`.

```
                      ┌──────────────────────────────┐
                      │                              │
                      ▼                              │
                 ┌─────────┐  selectCountry(id)  ┌────────┐  selectCity(id)  ┌──────┐
   start ──────▶ │ EUROPE  │ ───────────────────▶│COUNTRY │ ────────────────▶│ CITY │
                 └─────────┘                     └────────┘                  └──────┘
                      ▲                              │   ▲                       │
                      │           clearCountry()     │   │   clearCity()         │
                      └──────────────────────────────┘   └───────────────────────┘
```

### State definition (TypeScript)

```ts
// frontend/src/state/viewMode.ts
export type ViewMode =
  | { kind: 'EUROPE' }
  | { kind: 'COUNTRY'; countryId: string }      // ISO-3
  | { kind: 'CITY'; countryId: string; cityId: string };
```

### EUROPE mode

- **Entry conditions**: app start; or user calls `clearCountry()` from `COUNTRY`.
- **Exit conditions**: `selectCountry(countryId)` → `COUNTRY`.
- **API calls fired on entry**:
  - `GET /countries` (only if not cached)
  - `GET /layers/{layerName}?bbox=...&zoom=...` for every enabled layer (only when layer is enabled and bbox/zoom changes; debounced).
- **What is rendered**:
  - Simplified country borders for all of Europe (`CountriesLayer`).
  - Bbox-clipped layers for any enabled toggle (`DynamicLayer` per toggle).
  - No cities, no high-detail country.
- **Map behavior**: Initial fitBounds to Europe `[[34, -25], [72, 45]]`. Click on a country feature → `selectCountry(iso3)`.

### COUNTRY mode

- **Entry conditions**: `selectCountry(countryId)` from `EUROPE` or from another `COUNTRY` (replace).
- **Exit conditions**: `clearCountry()` → `EUROPE`; `selectCity(cityId)` → `CITY`.
- **API calls fired on entry**:
  - `GET /countries/{countryId}` (high-detail outline + metadata).
  - `GET /cities/{countryId}` (always loaded so user can click them).
  - `GET /layers/{layerName}?bbox=...&zoom=...` for every enabled layer (debounced on bbox change).
- **What is rendered**:
  - High-detail border of selected country (`CountryFocusLayer`), other countries dimmed.
  - Cities as points (`CitiesLayer`).
  - Enabled bbox-clipped layers.
  - `CountryInfoPanel` showing metadata (name, ISO codes, area, population).
- **Map behavior**: `fitBounds` to country bbox. Click on a city point → `selectCity(cityId)`.

### CITY mode

- **Entry conditions**: `selectCity(cityId)` from `COUNTRY`.
- **Exit conditions**: `clearCity()` → `COUNTRY`.
- **API calls fired on entry**:
  - No new bulk fetches. Reuses already-loaded country + cities data.
  - `GET /layers/{layerName}?bbox=...&zoom=...` re-fires automatically because bbox + zoom changed (handled by the standard debounced bbox watcher).
- **What is rendered**:
  - High-detail country border (kept).
  - All cities still visible; selected city visually emphasized.
  - Enabled layers, now clipped to a much smaller bbox at higher zoom (more detail per the simplification table).
- **Map behavior**: `flyTo` city coordinates at zoom 11. Esc or breadcrumb click → `clearCity()`.

### Invariants

- `CITY.countryId === COUNTRY.countryId` whenever transitioning up/down.
- Bbox-driven layer fetches are independent of view mode — the same `BboxWatcher` + `useLayerData` machinery works in all three modes.
- Layer toggle state is preserved across mode transitions.

---

## 3. Layer Toggle State Shape

```ts
// frontend/src/types/layers.ts
export type LayerName = 'terrain' | 'hydrology' | 'vegetation' | 'agriculture';

export type LayerGroup =
  | 'Geography'
  | 'Vegetation'
  | 'Agriculture'
  | 'Cities'
  | 'Hydrology'
  | 'Terrain';

export interface LayerToggle {
  id: LayerName | 'countries' | 'cities';
  enabled: boolean;
  opacity: number;          // 0..1 inclusive
  displayName: string;
  group: LayerGroup;
}

export interface LayerTogglesState {
  toggles: Record<LayerToggle['id'], LayerToggle>;
  setEnabled: (id: LayerToggle['id'], enabled: boolean) => void;
  setOpacity: (id: LayerToggle['id'], opacity: number) => void;
}
```

### Default toggle set (initial store state)

```ts
const DEFAULT_TOGGLES: Record<LayerToggle['id'], LayerToggle> = {
  countries:   { id: 'countries',   enabled: true,  opacity: 1.0, displayName: 'Country borders', group: 'Geography' },
  cities:      { id: 'cities',      enabled: true,  opacity: 1.0, displayName: 'Cities',          group: 'Cities' },
  terrain:     { id: 'terrain',     enabled: false, opacity: 0.7, displayName: 'Terrain',         group: 'Terrain' },
  hydrology:   { id: 'hydrology',   enabled: false, opacity: 0.8, displayName: 'Rivers & lakes',  group: 'Hydrology' },
  vegetation:  { id: 'vegetation',  enabled: false, opacity: 0.6, displayName: 'Vegetation',      group: 'Vegetation' },
  agriculture: { id: 'agriculture', enabled: false, opacity: 0.6, displayName: 'Agriculture',     group: 'Agriculture' },
};
```

### Toggle → API mapping

| Toggle `id` | Triggers fetch? | Endpoint | Refetch trigger |
|---|---|---|---|
| `countries` | No (already loaded by view mode) | `GET /countries` | view mode entry |
| `cities` | No (loaded on COUNTRY entry) | `GET /cities/{id}` | view mode entry |
| `terrain` | Yes | `GET /layers/terrain?bbox=…&zoom=…` | enabling + bbox change (debounced 300ms) |
| `hydrology` | Yes | `GET /layers/hydrology?bbox=…&zoom=…` | enabling + bbox change |
| `vegetation` | Yes | `GET /layers/vegetation?bbox=…&zoom=…` | enabling + bbox change |
| `agriculture` | Yes | `GET /layers/agriculture?bbox=…&zoom=…` | enabling + bbox change |

Rules:
- Disabling a layer must immediately remove it from the map, but the most recently fetched payload may stay in cache (LRU keyed by `${layer}:${bbox}:${zoom}`) so re-enabling without map movement is instant.
- `opacity` change does **not** trigger a fetch — only updates Leaflet pane CSS opacity.
- Disabled layers must **not** fire requests on bbox change.

---

## 4. API Contracts

Base URL (dev): `http://localhost:8000`. All responses are JSON. All errors use `ErrorResponse` (see §7).

### Canonical enum (Python)

```python
# backend/app/models/layers.py
from enum import Enum

class LayerName(str, Enum):
    terrain = "terrain"
    hydrology = "hydrology"
    vegetation = "vegetation"
    agriculture = "agriculture"
```

### Canonical enum (TypeScript) — see §3.

---

### 4.1 `GET /health`

- **Purpose**: liveness probe.
- **Params**: none.

**Pydantic response**:
```python
class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
```

**TypeScript interface**:
```ts
export interface HealthResponse {
  status: 'ok';
  version: string;
}
```

**Example**:
```json
{ "status": "ok", "version": "0.1.0" }
```

**Errors**: 500 only on catastrophic failure.

---

### 4.2 `GET /countries`

- **Purpose**: simplified GeoJSON FeatureCollection of all included European country borders for the Europe overview.
- **Query params**: none. (Backend always serves the pre-built simplified file.)

**Pydantic**:
```python
class CountryProperties(BaseModel):
    iso_a3: str           # "FRA"
    iso_a2: str           # "FR"
    name: str             # "France"
    name_local: str | None = None

class CountryFeature(BaseModel):
    type: Literal["Feature"]
    geometry: dict        # GeoJSON geometry (Polygon | MultiPolygon)
    properties: CountryProperties

class CountriesFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[CountryFeature]
```

**TypeScript**:
```ts
export interface CountryProperties {
  iso_a3: string;
  iso_a2: string;
  name: string;
  name_local: string | null;
}
export interface CountryFeature {
  type: 'Feature';
  geometry: GeoJSON.Polygon | GeoJSON.MultiPolygon;
  properties: CountryProperties;
}
export interface CountriesFeatureCollection {
  type: 'FeatureCollection';
  features: CountryFeature[];
}
```

**Example (truncated)**:
```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "MultiPolygon", "coordinates": [[[[2.55,51.07], [2.51,51.15]]]] },
      "properties": { "iso_a3": "FRA", "iso_a2": "FR", "name": "France", "name_local": "France" }
    }
  ]
}
```

**Errors**: 500 if file missing/corrupt.

---

### 4.3 `GET /countries/{country_id}`

- **Path param**: `country_id: str` — ISO 3166-1 alpha-3, uppercase. Validated by regex `^[A-Z]{3}$`.

**Pydantic**:
```python
class CountryMetadata(BaseModel):
    iso_a3: str
    iso_a2: str
    name: str
    name_local: str | None
    area_km2: float
    population: int | None
    capital: str | None

class CountryDetailResponse(BaseModel):
    type: Literal["Feature"]
    geometry: dict
    properties: CountryMetadata
```

**TypeScript**:
```ts
export interface CountryMetadata {
  iso_a3: string;
  iso_a2: string;
  name: string;
  name_local: string | null;
  area_km2: number;
  population: number | null;
  capital: string | null;
}
export interface CountryDetailResponse {
  type: 'Feature';
  geometry: GeoJSON.Polygon | GeoJSON.MultiPolygon;
  properties: CountryMetadata;
}
```

**Example (truncated)**:
```json
{
  "type": "Feature",
  "geometry": { "type": "MultiPolygon", "coordinates": [[[[ ... ]]]] },
  "properties": {
    "iso_a3": "FRA", "iso_a2": "FR", "name": "France", "name_local": "France",
    "area_km2": 643801, "population": 67750000, "capital": "Paris"
  }
}
```

**Errors**:
- `404` — country not found: `{ "error": "country_not_found", "detail": "No country with ISO-3 'XYZ'" }`
- `422` — bad path format (FastAPI default validation, normalized by handler to error envelope).
- `500` — file read failure.

---

### 4.4 `GET /layers/{layer_name}`

- **Path param**: `layer_name: LayerName` (enum-validated).
- **Query params**:
  - `bbox: str` — required. Format `"minLon,minLat,maxLon,maxLat"`. Validated by regex `^-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?$`. Coordinates clamped: lon ∈ [-180,180], lat ∈ [-90,90], `minLon < maxLon`, `minLat < maxLat`.
  - `zoom: int` — required, range `[0, 18]`.

**Pydantic**:
```python
class LayerFeatureProperties(BaseModel):
    # Open-ended per layer; common keys below
    class_name: str | None = None       # e.g. "broadleaf_forest"
    value: float | None = None
    name: str | None = None

class LayerFeature(BaseModel):
    type: Literal["Feature"]
    geometry: dict
    properties: LayerFeatureProperties

class LayerFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[LayerFeature]
    metadata: dict        # { "layer": str, "zoom": int, "bbox": [..], "feature_count": int, "simplified_tolerance": float }
```

**TypeScript**:
```ts
export interface LayerFeatureProperties {
  class_name?: string;
  value?: number;
  name?: string;
  [k: string]: string | number | boolean | null | undefined;
}
export interface LayerFeature {
  type: 'Feature';
  geometry: GeoJSON.Geometry;
  properties: LayerFeatureProperties;
}
export interface LayerFeatureCollection {
  type: 'FeatureCollection';
  features: LayerFeature[];
  metadata: {
    layer: LayerName;
    zoom: number;
    bbox: [number, number, number, number];
    feature_count: number;
    simplified_tolerance: number;
  };
}
```

**Example (truncated)**:
```json
{
  "type": "FeatureCollection",
  "features": [
    { "type": "Feature",
      "geometry": { "type": "Polygon", "coordinates": [[[2.30,48.85],[2.35,48.85],[2.35,48.90],[2.30,48.90],[2.30,48.85]]] },
      "properties": { "class_name": "broadleaf_forest", "value": 0.78 }
    }
  ],
  "metadata": {
    "layer": "vegetation", "zoom": 8,
    "bbox": [2.0, 48.5, 2.7, 49.1],
    "feature_count": 412, "simplified_tolerance": 0.005
  }
}
```

**Errors**:
- `404` — unknown `layer_name` (auto-handled by enum) or processed file missing.
- `422` — malformed bbox or zoom out of range: `{ "error": "invalid_bbox", "detail": "Expected 'minLon,minLat,maxLon,maxLat' with minLon < maxLon" }`.
- `500` — read/clip failure.

---

### 4.5 `GET /cities/{country_id}`

- **Path param**: `country_id: str` (ISO-3 regex, see §4.3).

**Pydantic**:
```python
class CityProperties(BaseModel):
    city_id: str         # slug, e.g. "fra-paris"
    name: str
    population: int | None
    is_capital: bool

class CityFeature(BaseModel):
    type: Literal["Feature"]
    geometry: dict        # Point
    properties: CityProperties

class CitiesFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[CityFeature]
```

**TypeScript**:
```ts
export interface CityProperties {
  city_id: string;
  name: string;
  population: number | null;
  is_capital: boolean;
}
export interface CityFeature {
  type: 'Feature';
  geometry: GeoJSON.Point;
  properties: CityProperties;
}
export interface CitiesFeatureCollection {
  type: 'FeatureCollection';
  features: CityFeature[];
}
```

**Example**:
```json
{
  "type": "FeatureCollection",
  "features": [
    { "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [2.3522, 48.8566] },
      "properties": { "city_id": "fra-paris", "name": "Paris", "population": 2148000, "is_capital": true }
    }
  ]
}
```

**Errors**:
- `404` — country file missing.
- `422` — malformed ISO-3.
- `500` — read failure.

---

## 5. bbox Computation

### Frontend computation

`frontend/src/lib/bbox.ts`:

```ts
import type { LatLngBounds } from 'leaflet';

export type BBoxParam = `${number},${number},${number},${number}`;

export function leafletBoundsToBboxParam(b: LatLngBounds): BBoxParam {
  const minLon = round4(b.getWest());
  const minLat = round4(b.getSouth());
  const maxLon = round4(b.getEast());
  const maxLat = round4(b.getNorth());
  return `${minLon},${minLat},${maxLon},${maxLat}` as BBoxParam;
}

function round4(n: number): number {
  return Math.round(n * 10_000) / 10_000;
}
```

### Order

`minLon, minLat, maxLon, maxLat` — i.e. **west, south, east, north**. Comma-separated, no spaces. Example: `bbox=-1.5320,42.1010,4.0000,51.0890`.

### Precision

Each coordinate is rounded to **4 decimal places** (~11 m at the equator). This:
1. Stabilizes the cache key under tiny mouse-jitter pans.
2. Caps URL length.

### Debounce

The `BboxWatcher` component listens for Leaflet's `moveend` event (which also fires on zoom end) and debounces by **300 ms** before pushing the new bbox/zoom into the store. Only after the debounce settles do `useLayerData` hooks re-fetch enabled layers.

```ts
// frontend/src/hooks/useDebouncedBbox.ts (sketch)
useMapEvent('moveend', () => {
  clearTimeout(timer.current);
  timer.current = setTimeout(() => {
    const bbox = leafletBoundsToBboxParam(map.getBounds());
    const zoom = map.getZoom();
    setBbox(bbox); setZoom(zoom);
  }, 300);
});
```

### Backend parsing

`backend/app/geo/bbox.py` parses the string, validates ranges, and returns a `shapely.geometry.box(minLon, minLat, maxLon, maxLat)` for clipping. Reject `minLon >= maxLon` or `minLat >= maxLat` with 422.

---

## 6. Simplification Strategy

GeoPandas / Shapely `simplify(tolerance, preserve_topology=True)` using the Douglas–Peucker algorithm. Tolerance is in **degrees** (the data CRS is EPSG:4326).

### Per-zoom tolerance table

| Zoom range | Tolerance (deg) | Typical view |
|---|---|---|
| 0–3 | 0.20 | Whole-Europe overview |
| 4–5 | 0.08 | Europe / multi-country |
| 6–7 | 0.03 | Country |
| 8–9 | 0.01 | Region |
| 10–11 | 0.005 | City surroundings |
| 12–13 | 0.002 | City |
| 14+ | 0.0005 | Neighborhood (near full detail) |

### Where simplification happens

- **Build-time (offline)**: `scripts/build_countries.py` produces `countries_simplified.geojson` (tolerance ≈ 0.05) for the Europe overview. Per-country files in `/data/processed/countries/{ISO}.geojson` are stored at near-full detail (tolerance ≤ 0.001 — basically only deduped) and simplified only on the way out if needed.
- **Request-time**: `GET /layers/{name}` clips the source layer to bbox, then applies simplification using the table above keyed by the request's `zoom`. The chosen tolerance is echoed in `metadata.simplified_tolerance`.
- **`GET /countries`** is always served pre-simplified — no per-request simplification.
- **`GET /countries/{id}`** serves high-detail (no simplification) since it represents focus.

### Rules

- Never simplify points (cities) — Douglas–Peucker is undefined for points.
- Always pass `preserve_topology=True` to avoid invalid geometries.
- Cap output size: if a clipped+simplified `LayerFeatureCollection` exceeds 10 MB serialized, double the tolerance and retry once; if still over, return 422 `payload_too_large` (zoom out hint in `detail`).

---

## 7. CORS, Logging, Error Handling

### CORS

`backend/app/main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)
```

Production origins are added via `config.py` from env vars later — out of scope for v1.

### Response-time logging middleware

`backend/app/middleware/timing.py`:

- Wraps every request.
- Logs at `INFO`: `method=GET path=/layers/vegetation status=200 duration_ms=87`.
- Adds `X-Response-Time-ms` response header.
- Never logs query strings that could contain PII (none in this app, but kept as a habit — bbox values are fine).

Configured in `logging_config.py` with a JSON formatter for production and a human formatter for dev.

### Error envelope

Every error — validation, not-found, unhandled — is normalized to:

```json
{ "error": "snake_case_code", "detail": "Optional human-readable string" }
```

Pydantic model (`backend/app/models/common.py`):

```python
class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
```

Handlers in `backend/app/errors.py`:
- `RequestValidationError` → 422 with `error="validation_error"` and `detail` summarizing the first issue.
- `HTTPException` → status code preserved, body becomes `ErrorResponse`.
- Generic `Exception` → 500, `error="internal_error"`, `detail` omitted in non-debug mode; full traceback logged at `ERROR`.

Standard error codes used in this project:
- `country_not_found`
- `layer_not_found`
- `invalid_bbox`
- `invalid_zoom`
- `validation_error`
- `payload_too_large`
- `internal_error`

---

## 8. Data File Layout

The backend reads only files under `data/processed/`. There is **no database**.

```
data/
├── raw/                                 # GIT-IGNORED. Original shapefiles, GeoTIFFs, CSVs.
└── processed/
    ├── countries_simplified.geojson     # FeatureCollection, ~50 features, low-tolerance simplified
    ├── countries/
    │   ├── FRA.geojson                  # single Feature, high detail + metadata in properties
    │   ├── DEU.geojson
    │   ├── ESP.geojson
    │   └── ...
    ├── layers/
    │   ├── terrain.geojson              # Europe-wide; clipped + simplified per request
    │   ├── hydrology.geojson
    │   ├── vegetation.geojson
    │   └── agriculture.geojson
    └── cities/
        ├── FRA.geojson                  # Point FeatureCollection, ≤ ~50 cities
        ├── DEU.geojson
        └── ...
```

### File contracts

- All files are **EPSG:4326** (lon/lat in degrees), valid GeoJSON RFC 7946.
- `countries_simplified.geojson` properties match `CountryProperties` (no detailed metadata).
- `countries/{ISO}.geojson` is a single `Feature`; properties match `CountryMetadata`.
- `layers/{name}.geojson` is a `FeatureCollection`; per-feature properties conform to `LayerFeatureProperties`.
- `cities/{ISO}.geojson` is a `FeatureCollection` of `Point` features with `CityProperties`.

### In-memory caching

`backend/app/services/geo_io.py` lazy-loads each file the first time it's requested via `geopandas.read_file()` and caches the resulting `GeoDataFrame` in a process-local `dict`. Files are small enough (< 200 MB total expected) to keep resident.

---

## 9. Quality Rules (echoed verbatim)

- No `any` types in TypeScript
- All FastAPI endpoints have docstrings
- All React components have explicit props interfaces
- No `console.log` in production paths
- Raw data NEVER committed; only `/data/processed/` outputs

Enforcement:
- ESLint config with `@typescript-eslint/no-explicit-any: error` and `no-console: ["error", { allow: ["warn", "error"] }]`.
- Ruff config with `pydocstyle` enabled for `app/routers/`.
- React props: enforce by ESLint rule `react/prop-types: off` (we use TS) plus a CI grep gate forbidding `: React.FC` without an explicit `Props` interface (since `React.FC` masks props typing).
- `.gitignore` includes `/data/raw/`.

---

## 10. Open Questions Resolved

These were ambiguous in the brief; resolved here so engineers don't have to guess.

1. **Leaflet vs Mapbox**: Resolved — Leaflet (§0).
2. **State management library**: Brief didn't specify. Resolved — **Zustand**. Lightweight, no provider boilerplate, works cleanly with Leaflet refs and the bbox watcher.
3. **Country identifier scheme**: Resolved — ISO 3166-1 alpha-3 uppercase (e.g., `FRA`). All path params normalized to upper case before lookup.
4. **City identifier scheme**: Brief didn't specify. Resolved — slug `"<iso3-lower>-<name-lower-kebab>"`, e.g. `fra-paris`. Stable across rebuilds because keyed off ISO-3 + canonical name.
5. **Coordinate order in bbox**: Brief said `minLon,minLat,maxLon,maxLat` — kept (§5). This matches GeoJSON RFC 7946 bbox member order; do **not** confuse with Leaflet's `LatLngBounds` lat-first API.
6. **bbox precision and debounce**: Brief specified 4 decimals and 300 ms — codified (§5).
7. **Which countries are "Europe"**: Resolved — the set in `countries_simplified.geojson` is the union of EU-27 + UK, Norway, Switzerland, Iceland, the Western Balkans (BIH, SRB, MKD, MNE, ALB, XKX), Moldova, Ukraine, Belarus, and the European microstates. Build script lists them explicitly; engineers extending must add to the list, not infer geographically.
8. **CRS**: Resolved — all stored data is EPSG:4326. Reprojection happens in the build scripts only. The map displays Web Mercator via Leaflet's default tile pane; we do not store Mercator coordinates.
9. **Tile basemap**: Brief didn't specify. Resolved — **OpenStreetMap raster tiles** via `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png` with proper attribution. No API key required; consistent with the Leaflet decision.
10. **Build artifacts vs runtime simplification for layers**: Resolved — store one Europe-wide GeoJSON per layer; clip + simplify per request (§6). This avoids an explosion of pre-built tiles and matches the project's "visual exploration, not high-precision GIS" goal.
11. **Authentication**: Brief didn't mention any. Resolved — **none** in v1. Read-only public API.
12. **Rate limiting**: Brief didn't mention. Resolved — **none in v1**, but the timing middleware logs durations so we can spot abuse later.
13. **Polling vs single-fetch for layers**: Resolved — single-fetch keyed on `(layer, bbox, zoom)` with an LRU client cache of 32 entries.
14. **What `zoom` value to send when first loading**: Resolved — frontend always sends the live `map.getZoom()` post-`whenReady`; never sends a synthetic zoom.
15. **CITY mode geometry**: There is no `/cities/{country_id}/{city_id}` detail endpoint — city detail in v1 is the same point already loaded by `GET /cities/{country_id}`. Future expansion (city polygon, districts) will be a v2 endpoint and a v2 ADR.

---

*End of ARCHITECTURE.md*
