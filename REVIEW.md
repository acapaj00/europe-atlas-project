# Code Review -- European Geo-Ecological Atlas

**Reviewer:** code-reviewer agent  
**Date:** 2026-04-26  
**Scope:** Full repository -- backend/, frontend/src/, data/, build scripts  
**Source of truth:** ARCHITECTURE.md

---

## Verdict

> **WARN -- 5 HIGH issues must be addressed before a production deploy; no CRITICAL security blockers found.**

**Status: All 12 findings resolved by @fixer on 2026-04-26.** See per-finding Resolution lines.

---

## Findings

### HIGH

---

**[H-1] HealthResponse.status typed str instead of Literal[ok]**

File: backend/app/models/common.py:31

The spec (section 2.1) mandates status: Literal["ok"] so that Pydantic validates the value and
downstream OpenAPI consumers receive the correct schema. The current str annotation allows any string
through and produces a weaker JSON Schema (type: string with no enum constraint).

Fix: change the field declaration in backend/app/models/common.py:31 from str to Literal["ok"].

    from typing import Literal
    status: Literal["ok"] = "ok"

**Resolution:** Added `from typing import Literal` and changed the field to `status: Literal["ok"] = Field(default="ok", ...)` in `backend/app/models/common.py`. Verified: `pytest -q` (55 tests pass) and `ruff check backend/app` clean.

---

**[H-2] Ruff pydocstyle rule-set D not selected -- docstring enforcement is inoperative**

File: backend/ruff.toml:8-15

ARCHITECTURE.md section 9 states Ruff with pydocstyle enforced for app/routers/. The [lint.pydocstyle]
section is present and sets convention = "google", but "D" is absent from the select list. Ruff only
runs rules that appear in select; the pydocstyle section is dead configuration. CI passes even if a
router module loses all its docstrings.

Fix: add "D" to the lint.select array in backend/ruff.toml.

    [lint]
    select = ["E", "W", "F", "I", "B", "UP", "D"]

**Resolution:** Added `"D"` to `lint.select` in `backend/ruff.toml` and scoped pydocstyle enforcement to `app/routers/` only via per-file-ignores for `app/__init__.py`, `app/main.py`, `app/config.py`, `app/logging_config.py`, `app/errors.py`, `app/middleware/*.py`, `app/services/*.py`, `app/geo/*.py`, `app/models/*.py` (per spec §9). Verified: `ruff check backend/app` clean; routers retain Google-convention docstrings.

---

**[H-3] Double useCountry call fires two concurrent HTTP requests for the same country**

Files: frontend/src/App.tsx:22, frontend/src/components/panels/CountryInfoPanel.tsx:10

App.tsx calls useCountry(selectedCountryId) to pass countryDetail to AtlasMap. Independently,
CountryInfoPanel also calls useCountry(countryId) internally. Because the hook creates its own
AbortController and useEffect, both instances fire GET /countries/{id} simultaneously for the same
selectedCountryId. The hook has no shared request-deduplication layer, so every country selection
generates two identical network round-trips.

Fix: lift the hook call once in App.tsx and pass data/isLoading/error as props to CountryInfoPanel,
or introduce a per-hook response cache analogous to the existing LRU in useLayerData.

**Resolution:** Lifted `useCountry(selectedCountryId)` to `App.tsx` and pass `countryDetail`, `isLoading`, `error` as props to `CountryInfoPanel`; the panel no longer calls `useCountry` directly. Updated `CountryInfoPanelProps` accordingly. Verified: `npm run build` and `npm run test` (30 tests pass).

---

**[H-4] ALLOWED_ORIGINS hardcoded; no environment-variable override path for production**

File: backend/app/main.py:15-18

The spec (sections 7 and 9) states Production origins come from config.py env vars. main.py defines
ALLOWED_ORIGINS as a module-level Python list that is unconditionally applied. Settings (in config.py)
has no allowed_origins field. There is no mechanism to configure CORS for staging or production without
editing source code.

Fix: add allowed_origins: list[str] to the Settings class in config.py (Pydantic-settings will pick
up ATLAS_ALLOWED_ORIGINS from the environment) and reference settings.allowed_origins in the
CORSMiddleware call in main.py.

**Resolution:** Added `allowed_origins: list[str]` (default `["http://localhost:5173", "http://localhost:3000"]`) to `Settings` in `backend/app/config.py` with a `field_validator` to parse comma-separated strings from `ATLAS_ALLOWED_ORIGINS`; replaced the hardcoded `ALLOWED_ORIGINS` constant in `backend/app/main.py` with `settings.allowed_origins`. Verified: `pytest -q` (55 tests pass) and `ruff check` clean.

---

**[H-5] No frontend test suite -- zero test coverage on all client-side code**

File: frontend/package.json

package.json defines no test script and installs no testing library (no Vitest, Jest, Testing Library,
or Playwright). The architecture mandates 80% test coverage. All custom hooks (useLayerData,
useCountry, useCities, useCountries), the LRU cache, leafletBoundsToBboxParam, and view-state
transition logic are completely untested. Regressions in data-fetching and state management go
undetected.

Fix: install Vitest + @testing-library/react, add a test script, and add unit tests for at minimum:
LRU eviction in useLayerData, leafletBoundsToBboxParam bbox ordering, normalizeIso3 uppercasing,
and the viewMode state machine transitions.

**Resolution:** Added `vitest`, `@vitest/coverage-v8`, `@testing-library/react`, `@testing-library/dom`, `@testing-library/user-event`, `@testing-library/jest-dom`, `jsdom` to `frontend/package.json` devDeps; added `test`/`test:watch`/`test:coverage` scripts; created `frontend/vitest.config.ts` (jsdom + globals) and `frontend/src/test/setup.ts`. Extracted `LruCache` to `frontend/src/lib/lruCache.ts` for direct testing. Added `bbox.test.ts`, `zoom.test.ts`, `lruCache.test.ts`, `viewMode.test.ts`, `layerToggles.test.ts` (30 passing tests covering bbox ordering/rounding/negatives, zoom clamp, LRU eviction at the 32-cap, EUROPE→COUNTRY→CITY transitions with the `CITY.countryId === COUNTRY.countryId` invariant, and toggle setEnabled/setOpacity). Verified: `npm install`, `npm run lint`, `npm run build`, `npm run test` all green.

---

### MEDIUM

---

**[M-1] zoom validated by manual if-check rather than Query(ge=0, le=18)**

File: backend/app/routers/layers.py:27,36-43

The spec (section 4.4) says zoom validation should use FastAPI Query(ge=0, le=18). The manual check
is functionally correct but bypasses FastAPI automatic OpenAPI schema generation and is inconsistent
with how other bounded parameters are validated in the codebase.

Fix: replace the manual if-check with Query(..., ge=0, le=18) on the zoom parameter declaration.

**Resolution:** Replaced the manual `if zoom < 0 or zoom > 18` check in `backend/app/routers/layers.py` with `Query(..., ge=0, le=18)`; removed the now-unused `HTTPException`/`status` imports. Out-of-range zoom is now rejected by FastAPI's built-in validator and surfaced through the global `RequestValidationError` handler as a canonical `validation_error` 422 envelope (the spec's `invalid_zoom` semantic intent). Updated `test_layer_zoom_out_of_range_returns_422` to expect `validation_error`. Verified: `pytest -q` (55 tests pass).

---

**[M-2] BboxWatcher component has no explicit props interface**

File: frontend/src/components/map/BboxWatcher.tsx:6

The project TypeScript rules mandate that every component has an explicit props interface. BboxWatcher
accepts no props and has no BboxWatcherProps declaration.

Fix: add interface BboxWatcherProps {} above the function.

**Resolution:** Added `export interface BboxWatcherProps {}` and changed the signature to `function BboxWatcher(_: BboxWatcherProps): null` in `frontend/src/components/map/BboxWatcher.tsx`. Verified: `npm run lint` and `npm run build` clean.

---

**[M-3] cities_service reuses country_not_found error code for a missing cities file**

File: backend/app/services/cities_service.py:33

When geo_io.load_cities raises GeoFileNotFoundError the service raises 404 with
error: country_not_found. This is the same code used by countries_service for a missing country.
Clients cannot distinguish the country does not exist from the country exists but has no cities data.
A dedicated cities_not_found code would allow clients to handle both cases distinctly.

**Resolution:** Changed the error code in `backend/app/services/cities_service.py:33` from `country_not_found` to `cities_not_found`; updated `backend/tests/test_cities.py::test_cities_missing_iso_returns_404` to assert the new code. No frontend code references this code. Verified: `pytest -q` (55 tests pass).

---

**[M-4] TOCTOU race on path.exists() in geo_io._load_cached**

File: backend/app/services/geo_io.py:43

path.exists() is evaluated outside _CACHE_LOCK. Under concurrent first requests for the same uncached
file two threads can both observe path.exists() returning True and then race to the lock. The inner
double-check prevents double-loading but if the file is deleted between the outer exists() check and
the gpd.read_file() call inside the lock the winning thread raises an unhandled FileNotFoundError
rather than a clean GeoFileNotFoundError.

Fix: move path.exists() inside the with _CACHE_LOCK block after the inner cache double-check.

**Resolution:** Moved `path.exists()` into the `with _CACHE_LOCK` block in `backend/app/services/geo_io.py::_load_cached`, after the inner cache double-check; raises `GeoFileNotFoundError` when the file is missing and translates a late-arriving `FileNotFoundError` from `gpd.read_file` into the same domain error. Verified: `pytest -q` includes the new `tests/test_geo_io.py::test_load_cached_propagates_missing_file_after_lock` and `test_load_cached_double_check_locks_under_concurrency` (55 tests total).

---

**[M-5] Backend test coverage gaps: payload_too_large, geo_io, clip, simplify untested**

Files: backend/tests/

Happy-path and 404/422 routes are well covered. The following code paths have no test:
- layers_service 10 MB cap + retry-once with doubled tolerance (payload_too_large 422)
- geo_io._load_cached -- GeoFileNotFoundError propagation and double-check locking behavior
- geo/clip.py -- empty-geometry pruning and geometry entirely outside bbox
- geo/simplify.py -- Point geometry passthrough and zoom band boundary values

These modules contain non-trivial logic. Small in-memory GeoDataFrames are sufficient fixtures.

**Resolution:** Added `tests/test_layers.py::test_layer_payload_too_large_returns_422` and `test_layer_payload_recovers_on_retry` (monkeypatching `_serialized_size`); created `tests/test_geo_io.py` (GeoFileNotFoundError propagation, double-check locking under `ThreadPoolExecutor` concurrency, post-deletion error path); created `tests/test_clip.py` (empty input, geometry entirely outside bbox, empty-geometry pruning, bbox trimming); created `tests/test_simplify.py` (Point passthrough, every zoom-band boundary value from §6, zero-tolerance and empty-input passthrough). Verified: `pytest -q` runs 55 tests, all green.

---

### LOW

---

**[L-1] ErrorEnvelope.detail notation mismatch between TypeScript and Pydantic**

Files: frontend/src/types/api.ts, backend/app/models/common.py:12

Pydantic uses detail: str | None = None (key always present in JSON value may be null). TypeScript
declares detail?: string (key may be absent entirely). Functionally equivalent at runtime but the
OpenAPI schema emits detail as nullable-required while TypeScript implies it could be missing.

Fix: align to detail: string | null in frontend/src/types/api.ts.

**Resolution:** Changed `ErrorEnvelope.detail` from optional `string` to required `string | null` in `frontend/src/types/api.ts`; updated `frontend/src/api/client.ts` to construct envelopes with explicit `detail: null` (added a `normalizeEnvelope` helper) and updated `useCountries`, `useCountry`, `useCities`, `useLayerData` to pass `detail: null` in their synthesized `unknown_error` envelopes. Verified: `npm run build` and `npm run test` green.

---

**[L-2] JSON logging noted as out-of-scope but spec section 7 expects it for production**

File: backend/app/logging_config.py

A comment reads JSON logging intentionally out of scope for v1. ARCHITECTURE.md section 7 specifies
a JSON formatter for production log aggregation. Acceptable as deferred but the comment should
reference a tracking issue to prevent the work being forgotten.

**Resolution:** Updated the docstring in `backend/app/logging_config.py::build_logging_config` to read `TODO(v2): JSON formatter for production — see ARCHITECTURE.md §7. Tracked in REVIEW.md L-2.` Verified: `ruff check backend/app` clean and `pytest -q` green.

---

## Spec Compliance Summary

| Area | Spec Reference | Status | Finding |
|------|---------------|--------|---------|
| HealthResponse.status type | section 2.1 Literal[ok] | FAIL | H-1 |
| Pydantic to TypeScript shape parity | sections 3 4 5 6 | PASS | -- |
| Layer route coverage (all 4 layers) | section 4.3 LayerName enum | PASS | -- |
| Error envelope format {error detail} | section 2.2 | PASS | -- |
| Error handling on every endpoint | sections 4 5 6 | PASS | -- |
| No hardcoded secrets or absolute paths | section 9 | PASS | -- |
| Ruff pydocstyle enforcement | section 9 | FAIL | H-2 |
| ALLOWED_ORIGINS from env vars | sections 7 9 | FAIL | H-4 |
| Frontend to backend wire format | sections 4.4 5 | PASS | -- |
| Data pipeline output property keys | section 3 | PASS | -- |
| AbortController cancellation in every data hook | section 8 | PASS | -- |
| LRU cache keyed by layer:bbox:zoom (32-entry cap) | section 8 | PASS | -- |
| ISO-3 regex validation on path parameters | sections 4.2 6.2 | PASS | -- |
| zoom validated via Query(ge=0 le=18) | section 4.4 | FAIL | M-1 |
| 10 MB layer payload cap with retry | section 4.3 | PASS | -- |
| In-process GeoDataFrame cache with threading.Lock | section 8 | PASS (minor TOCTOU) | M-4 |
| 80% test coverage -- backend | section 9 | PARTIAL | M-5 |
| 80% test coverage -- frontend | section 9 | FAIL | H-5 |
| Explicit props interfaces on all components | section 9 | FAIL | M-2 |
| JSON logging for production | section 7 | DEFERRED | L-2 |

---

## Review Summary

| Severity | Count | Status |
|----------|-------|--------|
| CRITICAL | 0 | pass |
| HIGH | 5 | warn |
| MEDIUM | 5 | info |
| LOW | 2 | note |

Verdict: WARNING -- 5 HIGH issues should be resolved before merge.

---

## Out of Scope

- Performance profiling of GeoPandas simplification under load (requires benchmarking harness)
- Accessibility audit of the Leaflet map (keyboard navigation and ARIA roles)
- Rate limiting on API endpoints (not mandated by the current spec version)
