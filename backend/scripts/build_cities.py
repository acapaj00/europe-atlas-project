"""Build per-country city Point FeatureCollections.

Pipeline:

1. Ensure the Natural Earth ``ne_50m_populated_places`` shapefile is present
   under ``data/raw/`` (with 1:10m or 1:110m fallbacks if 1:50m is unreachable).
2. Filter to features whose admin country is one of the European countries in
   :data:`build_countries.EUROPE_ISO_A3`.
3. Per country, keep visually meaningful cities only — capitals, scalerank
   <= 5, MEGACITY-flagged cities, plus the top-N populated as filler so that
   small countries still have at least a few markers.
4. Compute ``city_id`` as ``"{iso3-lower}-{slug(name)}"`` (matches §10 Q4).
5. Determine ``is_capital`` from Natural Earth ``FEATURECLA`` or by matching
   the country's ``capital`` field from ``countries/{ISO}.geojson``.
6. Write ``data/processed/cities/{ISO}.geojson`` per country.

Run as ``python -m backend.scripts.build_cities`` or directly.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import requests

_SCRIPT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _BACKEND_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

# Re-use the canonical Europe set, ISO mapping and microstate name lookup.
from app.config import get_settings  # noqa: E402
from build_countries import (  # noqa: E402
    EUROPE_ISO_A3,
    _NAME_TO_ISO3,)

logger = logging.getLogger("build_cities")

# Order matters: the 10m simple dataset is the richest source of European
# city points (~7,000 globally vs ~1,250 at 50m). We try it first, falling
# back to 50m and then 110m if download fails.
NE_DOWNLOAD_CANDIDATES: tuple[tuple[str, str], ...] = (
    (
        "ne_10m_populated_places_simple",
        "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_populated_places_simple.zip",
    ),
    (
        "ne_50m_populated_places",
        "https://naciscdn.org/naturalearth/50m/cultural/ne_50m_populated_places.zip",
    ),
    (
        "ne_110m_populated_places",
        "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_populated_places.zip",
    ),
)

# Visual budget per country.
MAX_CITIES_PER_COUNTRY: int = 50
SCALERANK_THRESHOLD: int = 6
MIN_CITIES_PER_COUNTRY: int = 3


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slugify(name: str) -> str:
    """Return a stable ASCII kebab-case slug for ``name``.

    Strips diacritics and non-alphanumerics. Empty input returns ``""``.
    """
    if not name:
        return ""
    # NFKD strips diacritics into a combining-mark form we can drop.
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_only = decomposed.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    # Replace any run of non-alphanumeric chars with a single hyphen.
    slug = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    return slug


def _ensure_natural_earth_places(raw_dir: Path) -> Path:
    """Ensure the populated-places shapefile is on disk; download if missing."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for stem, _ in NE_DOWNLOAD_CANDIDATES:
        shp = raw_dir / stem / f"{stem}.shp"
        if shp.exists():
            logger.info("Using existing places shapefile: %s", shp)
            return shp

    last_error: Exception | None = None
    for stem, url in NE_DOWNLOAD_CANDIDATES:
        zip_path = raw_dir / f"{stem}.zip"
        try:
            if not zip_path.exists():
                logger.info("Downloading %s from %s", stem, url)
                resp = requests.get(url, timeout=60)
                resp.raise_for_status()
                zip_path.write_bytes(resp.content)
            extract_dir = raw_dir / stem
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(extract_dir)
            shp = extract_dir / f"{stem}.shp"
            if shp.exists():
                return shp
            candidates = list(extract_dir.rglob(f"{stem}.shp"))
            if candidates:
                return candidates[0]
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to obtain %s: %s", stem, exc)
            last_error = exc
            continue

    raise RuntimeError(
        f"Could not download any Natural Earth populated_places dataset: {last_error}"
    )


def _pick(row: Any, *names: str) -> Any:
    """Return the first non-null/non-sentinel value among the requested columns.

    Case-insensitive — Natural Earth ships some shapefiles with uppercase
    column names (``NAME``, ``ISO_A3``) and others with lowercase
    (``name``, ``iso_a3``).
    """
    # Build a lower-case index lookup once per call.
    available = {str(c).lower(): c for c in row.index}
    for n in names:
        col = available.get(n.lower())
        if col is None:
            continue
        v = row[col]
        if v is None:
            continue
        if isinstance(v, float) and v != v:  # NaN
            continue
        if isinstance(v, str) and v.strip() in {"", "-99"}:
            continue
        return v
    return None


def _coerce_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f or f < 0:
        return None
    return int(f)


def _read_country_capitals(processed_dir: Path) -> dict[str, str]:
    """Map ISO-3 → capital name from previously-built per-country files."""
    countries_dir = processed_dir / "countries"
    out: dict[str, str] = {}
    if not countries_dir.exists():
        logger.warning(
            "Per-country files not found at %s; capital matching will be"
            " best-effort from the cities source only.",
            countries_dir,
        )
        return out
    for path in countries_dir.glob("*.geojson"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            feats = data.get("features") or []
            if not feats:
                continue
            props = feats[0].get("properties", {})
            iso3 = props.get("iso_a3")
            capital = props.get("capital")
            if iso3 and isinstance(capital, str) and capital:
                out[iso3.upper()] = capital
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to read %s for capital lookup: %s", path, exc)
    return out


def _resolve_iso3(row: Any) -> str | None:
    v = _pick(row, "ISO_A3", "ADM0_A3", "ADM0_A3_US", "SOV_A3")
    if isinstance(v, str) and len(v) == 3:
        return v.upper()
    name = _pick(row, "ADM0NAME", "SOV0NAME")
    if isinstance(name, str):
        iso = _NAME_TO_ISO3.get(name.lower())
        if iso:
            return iso
    return None


def _is_capital_row(row: Any) -> bool:
    """Determine whether a Natural Earth place row is the country's capital.

    The `ADM0CAP` integer flag is the authoritative Natural Earth field for
    "this is the country's primary capital". `FEATURECLA == "Admin-0 capital"`
    is equivalent and used as a fallback when `ADM0CAP` is missing or `-99`.
    Sub-classes like `"Admin-0 region capital"` or `"Admin-0 capital alt"`
    are intentionally NOT treated as the capital.
    """
    adm0cap = _pick(row, "ADM0CAP")
    if adm0cap is not None:
        try:
            return int(float(adm0cap)) == 1
        except (TypeError, ValueError):
            pass
    cls = _pick(row, "FEATURECLA")
    if isinstance(cls, str) and cls.strip().lower() == "admin-0 capital":
        return True
    return False


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def build(raw_dir: Path, processed_dir: Path) -> None:
    """Build per-country city Point FeatureCollections."""
    shp_path = _ensure_natural_earth_places(raw_dir)
    logger.info("Reading places shapefile %s", shp_path)
    gdf = gpd.read_file(shp_path)

    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    elif str(gdf.crs).upper() not in {"EPSG:4326", "WGS 84"}:
        gdf = gdf.to_crs("EPSG:4326")

    gdf["__iso_a3"] = gdf.apply(_resolve_iso3, axis=1)
    european = gdf[gdf["__iso_a3"].isin(EUROPE_ISO_A3)].copy()
    logger.info(
        "Filtered %d -> %d European places", len(gdf), len(european)
    )
    if european.empty:
        raise RuntimeError("No European places found in source.")

    capital_lookup = _read_country_capitals(processed_dir)

    cities_dir = processed_dir / "cities"
    cities_dir.mkdir(parents=True, exist_ok=True)

    grouped = european.groupby("__iso_a3", sort=True)
    countries_written = 0
    total_features = 0
    missing_capital_countries: list[str] = []

    for iso3, group in grouped:
        # Sort by scalerank ascending (lower = more important), pop_max desc.
        group_sorted = group.copy()
        group_sorted["__scalerank"] = group_sorted.apply(
            lambda r: _coerce_int(_pick(r, "SCALERANK")) or 99,
            axis=1,
        )
        group_sorted["__pop_max"] = group_sorted.apply(
            lambda r: _coerce_int(_pick(r, "POP_MAX", "POP_MIN")) or 0,
            axis=1,
        )
        group_sorted["__is_capital_src"] = group_sorted.apply(_is_capital_row, axis=1)

        # Selection: capitals + scalerank<=threshold + top-N by population.
        important = group_sorted[
            group_sorted["__is_capital_src"]
            | (group_sorted["__scalerank"] <= SCALERANK_THRESHOLD)
        ]
        topn = group_sorted.sort_values("__pop_max", ascending=False).head(
            MAX_CITIES_PER_COUNTRY
        )
        selected = (
            gpd.GeoDataFrame(
                pd.concat([important, topn], ignore_index=False)            )
            .drop_duplicates(subset=group_sorted.index.name or None, keep="first")
        )
        # Drop duplicates by point geometry to avoid the same city twice.
        selected = selected.assign(
            __key=selected.geometry.apply(
                lambda g: (round(float(g.x), 4), round(float(g.y), 4))
            )
        ).drop_duplicates("__key").drop(columns="__key")

        # Cap at MAX_CITIES_PER_COUNTRY, keep capitals always.
        if len(selected) > MAX_CITIES_PER_COUNTRY:
            keep_capital = selected[selected["__is_capital_src"]]
            keep_rest = selected[~selected["__is_capital_src"]].sort_values(
                "__pop_max", ascending=False
            ).head(MAX_CITIES_PER_COUNTRY - len(keep_capital))
            selected = gpd.GeoDataFrame(
                pd.concat([keep_capital, keep_rest], ignore_index=True)            )

        # Ensure minimum number of cities even if all are obscure.
        if len(selected) < MIN_CITIES_PER_COUNTRY:
            extras = (
                group_sorted.sort_values("__pop_max", ascending=False)
                .head(MIN_CITIES_PER_COUNTRY)
            )
            selected = gpd.GeoDataFrame(
                pd.concat([selected, extras], ignore_index=True)            ).drop_duplicates(subset="geometry")

        country_capital = capital_lookup.get(iso3.upper())
        if iso3.upper() in EUROPE_ISO_A3 and country_capital is None:
            missing_capital_countries.append(iso3.upper())

        features: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for _, row in selected.iterrows():
            name = _pick(row, "NAME", "NAMEASCII", "NAMEALT")
            if not isinstance(name, str) or not name:
                continue
            slug = _slugify(name)
            if not slug:
                continue
            iso_lower = iso3.lower()
            city_id = f"{iso_lower}-{slug}"
            # Disambiguate clashes deterministically.
            disamb = 2
            base_id = city_id
            while city_id in seen_ids:
                city_id = f"{base_id}-{disamb}"
                disamb += 1
            seen_ids.add(city_id)

            population = _coerce_int(_pick(row, "POP_MAX", "POP_MIN", "POP_OTHER"))
            is_capital = bool(row.get("__is_capital_src", False))
            if (
                not is_capital
                and country_capital
                and name.casefold() == country_capital.casefold()
            ):
                is_capital = True

            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [round(float(geom.x), 6), round(float(geom.y), 6)],
                    },
                    "properties": {
                        "city_id": city_id,
                        "name": name,
                        "population": population,
                        "is_capital": is_capital,
                    },
                }
            )

        # Sort: capitals first, then by population desc.
        features.sort(
            key=lambda f: (
                not f["properties"]["is_capital"],
                -(f["properties"]["population"] or 0),
                f["properties"]["name"],
            )
        )

        payload = {"type": "FeatureCollection", "features": features}
        out_path = cities_dir / f"{iso3.upper()}.geojson"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload), encoding="utf-8")
        countries_written += 1
        total_features += len(features)

    # Synthesize empty FeatureCollections for any European country with no
    # cities in the source so the API never 404s on a valid ISO-3.
    for iso3 in sorted(EUROPE_ISO_A3):
        out_path = cities_dir / f"{iso3}.geojson"
        if out_path.exists():
            continue
        logger.warning(
            "No cities source rows for %s; writing empty FeatureCollection",
            iso3,
        )
        # Synthesize a single capital point at country centroid if we know it.
        synth_features: list[dict[str, Any]] = []
        capital_name = _read_country_capitals(processed_dir).get(iso3)
        if capital_name:
            # Compute centroid from per-country file as a placeholder.
            country_path = processed_dir / "countries" / f"{iso3}.geojson"
            try:
                if country_path.exists():
                    cdata = json.loads(country_path.read_text(encoding="utf-8"))
                    cgdf = gpd.GeoDataFrame.from_features(cdata["features"])
                    # Use union_all() if available (geopandas >= 1.0); fall
                    # back to unary_union on older releases.
                    union_op = getattr(cgdf.geometry, "union_all", None)
                    union = union_op() if callable(union_op) else cgdf.geometry.unary_union
                    centroid = union.centroid
                    synth_features.append(
                        {
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [
                                    round(float(centroid.x), 6),
                                    round(float(centroid.y), 6),
                                ],
                            },
                            "properties": {
                                "city_id": f"{iso3.lower()}-{_slugify(capital_name)}",
                                "name": capital_name,
                                "population": None,
                                "is_capital": True,
                            },
                        }
                    )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed centroid synthesis for %s: %s", iso3, exc
                )
        out_path.write_text(
            json.dumps({"type": "FeatureCollection", "features": synth_features}),
            encoding="utf-8",
        )
        countries_written += 1
        total_features += len(synth_features)

    # Count what's actually on disk so re-runs (where the synthesis loop
    # short-circuits because the file already exists) still report
    # accurate totals.
    on_disk_files = sorted(cities_dir.glob("*.geojson"))
    on_disk_total = 0
    for fp in on_disk_files:
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
            on_disk_total += len(data.get("features", []))
        except Exception:  # noqa: BLE001
            pass
    logger.info(
        "Wrote cities for %d countries (%d total features)",
        len(on_disk_files),
        on_disk_total,
    )
    if missing_capital_countries:
        logger.info(
            "Countries with no recorded capital in metadata (capital flag is"
            " source-only): %s",
            ", ".join(missing_capital_countries),
        )


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    """Entrypoint for ``python backend/scripts/build_cities.py``."""
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=_REPO_ROOT / "data" / "raw",
        help="Directory containing raw source data (default: <repo>/data/raw).",
    )
    parser.add_argument(
        "--processed-dir",
        type=Path,
        default=settings.data_dir,
        help="Directory to write processed GeoJSON outputs (default: settings).",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=args.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    build(args.raw_dir.resolve(), args.processed_dir.resolve())


if __name__ == "__main__":  # pragma: no cover
    main()

# Used by import re-exports for testing.
__all__ = ["_slugify", "build", "main"]
