"""Build ``countries_simplified.geojson`` and per-country GeoJSON files.

Pipeline:

1. Ensure the Natural Earth ``ne_50m_admin_0_countries`` shapefile is present
   under ``data/raw/``. If missing, download the ZIP from naciscdn.org with a
   1:110m fallback if 1:50m is unreachable.
2. Filter to the European country set defined in
   :data:`EUROPE_ISO_A3` (matches ARCHITECTURE.md §10 Q7).
3. Reproject to EPSG:4326 if needed.
4. Emit ``data/processed/countries_simplified.geojson`` simplified at
   ~0.05 deg tolerance with ``CountryProperties`` only.
5. Emit ``data/processed/countries/{ISO}.geojson`` at near-full detail
   (tolerance 0.001 deg) with the full ``CountryMetadata`` schema.

Run as ``python -m backend.scripts.build_countries`` or directly.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import sys
import zipfile
from pathlib import Path
from typing import Any

import geopandas as gpd
import requests

# Make the script runnable both as ``python backend/scripts/build_countries.py``
# and ``python -m backend.scripts.build_countries`` by adding ``backend`` to
# ``sys.path`` if necessary so we can import the runtime ``app`` package and
# share its settings (the data dir resolution rule).
_SCRIPT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _BACKEND_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.config import get_settings  # noqa: E402  (path tweak required first)

logger = logging.getLogger("build_countries")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Per ARCHITECTURE.md §10 Q7: EU-27 + UK, Norway, Switzerland, Iceland,
# Western Balkans (BIH, SRB, MKD, MNE, ALB, XKX), Moldova, Ukraine, Belarus,
# plus European microstates.
EUROPE_ISO_A3: frozenset[str] = frozenset(
    {
        # EU-27
        "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA",
        "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD",
        "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE",
        # Other Europe
        "GBR", "NOR", "CHE", "ISL",
        # Western Balkans
        "BIH", "SRB", "MKD", "MNE", "ALB", "XKX",  # XKX = Kosovo (Natural Earth code)
        # Eastern Europe
        "MDA", "UKR", "BLR",
        # Microstates
        "AND", "MCO", "LIE", "SMR", "VAT",
    }
)

NE_DOWNLOAD_CANDIDATES: tuple[tuple[str, str], ...] = (
    (
        "ne_50m_admin_0_countries",
        "https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip",
    ),
    (
        "ne_110m_admin_0_countries",
        "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip",
    ),
    (
        "ne_10m_admin_0_countries",
        "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip",
    ),
)

SIMPLIFIED_TOLERANCE_DEG: float = 0.05
DETAIL_TOLERANCE_DEG: float = 0.001


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_natural_earth_countries(raw_dir: Path) -> Path:
    """Ensure a Natural Earth admin-0 countries shapefile is present.

    Returns the path to the ``.shp`` file. Downloads (and extracts) the first
    available ZIP from :data:`NE_DOWNLOAD_CANDIDATES` if no extracted shapefile
    exists yet. Raises :class:`RuntimeError` if all downloads fail.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Check for already-extracted shapefile.
    for stem, _ in NE_DOWNLOAD_CANDIDATES:
        shp = raw_dir / stem / f"{stem}.shp"
        if shp.exists():
            logger.info("Using existing Natural Earth shapefile: %s", shp)
            return shp

    # Try downloads in priority order.
    last_error: Exception | None = None
    for stem, url in NE_DOWNLOAD_CANDIDATES:
        zip_path = raw_dir / f"{stem}.zip"
        try:
            if not zip_path.exists():
                logger.info("Downloading %s from %s", stem, url)
                resp = requests.get(url, timeout=60)
                resp.raise_for_status()
                zip_path.write_bytes(resp.content)
            else:
                logger.info("Using already-downloaded ZIP: %s", zip_path)

            extract_dir = raw_dir / stem
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(extract_dir)

            shp = extract_dir / f"{stem}.shp"
            if shp.exists():
                return shp
            # Some Natural Earth ZIPs have a nested directory.
            candidates = list(extract_dir.rglob(f"{stem}.shp"))
            if candidates:
                return candidates[0]
            raise FileNotFoundError(
                f"Extracted ZIP {zip_path} did not contain {stem}.shp"
            )
        except Exception as exc:  # noqa: BLE001 — fall back to next candidate
            logger.warning("Failed to obtain %s: %s", stem, exc)
            last_error = exc
            continue

    raise RuntimeError(
        f"Could not download any Natural Earth countries dataset: {last_error}"
    )


def _pick_attr(row: Any, *names: str) -> Any:
    """Return the first non-null attribute from ``row`` matching one of ``names``.

    Natural Earth columns vary by scale (e.g. ``ISO_A3`` vs ``ISO_A3_EH``);
    this helper makes attribute access tolerant of that.
    """
    for n in names:
        if n in row.index:
            value = row[n]
            if value is not None and value == value:  # noqa: PLR0124 — NaN check
                if isinstance(value, str) and value.strip() in {"", "-99"}:
                    continue
                return value
    return None


def _coerce_int(value: Any) -> int | None:
    """Coerce a numeric value to int, returning None on failure or sentinel ``-99``."""
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    if f < 0:
        return None
    return int(f)


def _coerce_float(value: Any) -> float | None:
    """Coerce to float, returning None on NaN/invalid."""
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    return f


def _equal_area_km2(geom: Any) -> float:
    """Compute the geometry's area in square kilometres via an equal-area CRS."""
    series = gpd.GeoSeries([geom], crs="EPSG:4326")
    # World Equal Area (Eckert IV) is acceptable for area at country scale.
    projected = series.to_crs("ESRI:54012")
    return float(projected.area.iloc[0]) / 1_000_000.0


def _write_geojson(path: Path, payload: dict[str, Any]) -> None:
    """Write a JSON dict as UTF-8 GeoJSON, ensuring the parent dir exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def build(raw_dir: Path, processed_dir: Path) -> None:
    """Build the countries_simplified file and per-country detail files."""
    shp_path = _ensure_natural_earth_countries(raw_dir)
    logger.info("Reading shapefile %s", shp_path)
    gdf = gpd.read_file(shp_path)

    # Reproject to EPSG:4326 if needed.
    if gdf.crs is None:
        logger.warning("Source has no CRS; assuming EPSG:4326")
        gdf = gdf.set_crs("EPSG:4326")
    elif str(gdf.crs).upper() not in {"EPSG:4326", "WGS 84"}:
        logger.info("Reprojecting from %s to EPSG:4326", gdf.crs)
        gdf = gdf.to_crs("EPSG:4326")

    # Some scales use different column names; normalize.
    iso_col_candidates = ("ISO_A3_EH", "ISO_A3", "ADM0_A3", "SOV_A3")
    iso2_col_candidates = ("ISO_A2_EH", "ISO_A2", "WB_A2")

    # Build a derived ISO_A3 column for easy filtering — including manual
    # patches for microstates that Natural Earth tags as ``-99``.
    def _resolve_iso3(row: Any) -> str | None:
        v = _pick_attr(row, *iso_col_candidates)
        if isinstance(v, str) and len(v) == 3:
            iso = v.upper()
            # Natural Earth uses non-ISO codes for some entries (e.g. "KOS"
            # for Kosovo); remap to canonical ISO-3 used by this project.
            return _NE_CODE_REMAP.get(iso, iso)
        # Microstate fallback by name.
        name = _pick_attr(row, "NAME_LONG", "NAME", "ADMIN")
        if isinstance(name, str):
            return _NAME_TO_ISO3.get(name.lower())
        return None

    gdf["__iso_a3"] = gdf.apply(_resolve_iso3, axis=1)
    europe = gdf[gdf["__iso_a3"].isin(EUROPE_ISO_A3)].copy()
    logger.info(
        "Filtered %d -> %d European features", len(gdf), len(europe)
    )

    if europe.empty:
        raise RuntimeError(
            "After filtering, no European features remain. "
            "Source schema may have changed."
        )

    # Sort for deterministic output.
    europe = europe.sort_values("__iso_a3").reset_index(drop=True)

    # ------------------------------------------------------------------
    # Per-country detail files
    # ------------------------------------------------------------------
    countries_dir = processed_dir / "countries"
    countries_dir.mkdir(parents=True, exist_ok=True)

    detail_records: list[tuple[str, str, str, str | None]] = []
    written = 0
    for _, row in europe.iterrows():
        iso3 = row["__iso_a3"]
        if not iso3:
            continue
        iso2 = _pick_attr(row, *iso2_col_candidates)
        if not isinstance(iso2, str) or len(iso2) != 2:
            iso2 = _ISO3_TO_ISO2.get(iso3, "")
        name = _pick_attr(row, "NAME_LONG", "NAME", "ADMIN")
        if not isinstance(name, str):
            name = iso3
        name_local = _pick_attr(row, "NAME_CIAWF", "FORMAL_EN")
        if not isinstance(name_local, str):
            name_local = None

        # Natural Earth doesn't carry a capital field on the admin-0 dataset
        # for v5+ — fall back to the static lookup.
        capital_raw = _pick_attr(row, "CAPITAL", "ADM0CAP_NAME")
        capital = (
            capital_raw
            if isinstance(capital_raw, str) and capital_raw
            else _ISO3_TO_CAPITAL.get(iso3.upper())
        )

        population = _coerce_int(_pick_attr(row, "POP_EST"))

        # Compute area in km^2 from the (un-simplified) geometry.
        try:
            area_km2 = _equal_area_km2(row.geometry)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Area computation failed for %s: %s", iso3, exc)
            area_km2 = 0.0

        # Detail simplification: very light, just dedup vertices.
        detail_geom = row.geometry.simplify(
            DETAIL_TOLERANCE_DEG, preserve_topology=True
        )
        detail_feature: dict[str, Any] = {
            "type": "Feature",
            "geometry": json.loads(
                gpd.GeoSeries([detail_geom], crs="EPSG:4326").to_json()
            )["features"][0]["geometry"],
            "properties": {
                "iso_a3": iso3.upper(),
                "iso_a2": iso2.upper(),
                "name": name,
                "name_local": name_local,
                "area_km2": round(area_km2, 2),
                "population": population,
                "capital": capital,
            },
        }

        # The runtime backend reads per-country files as a single Feature
        # FeatureCollection (per conftest.py); wrap accordingly.
        payload = {"type": "FeatureCollection", "features": [detail_feature]}
        _write_geojson(countries_dir / f"{iso3.upper()}.geojson", payload)
        written += 1
        detail_records.append((iso3.upper(), iso2.upper(), name, capital))

    logger.info("Wrote %d per-country detail files to %s", written, countries_dir)

    # ------------------------------------------------------------------
    # countries_simplified.geojson
    # ------------------------------------------------------------------
    simplified = europe.copy()
    simplified["geometry"] = simplified.geometry.simplify(
        SIMPLIFIED_TOLERANCE_DEG, preserve_topology=True
    )

    simplified_features: list[dict[str, Any]] = []
    for _, row in simplified.iterrows():
        iso3 = row["__iso_a3"].upper()
        iso2 = _pick_attr(row, *iso2_col_candidates)
        if not isinstance(iso2, str) or len(iso2) != 2:
            iso2 = _ISO3_TO_ISO2.get(iso3, "")
        name = _pick_attr(row, "NAME_LONG", "NAME", "ADMIN")
        if not isinstance(name, str):
            name = iso3
        name_local = _pick_attr(row, "NAME_CIAWF", "FORMAL_EN")
        if not isinstance(name_local, str):
            name_local = None

        simplified_features.append(
            {
                "type": "Feature",
                "geometry": json.loads(
                    gpd.GeoSeries([row.geometry], crs="EPSG:4326").to_json()
                )["features"][0]["geometry"],
                "properties": {
                    "iso_a3": iso3,
                    "iso_a2": iso2.upper(),
                    "name": name,
                    "name_local": name_local,
                },
            }
        )

    payload = {"type": "FeatureCollection", "features": simplified_features}
    _write_geojson(processed_dir / "countries_simplified.geojson", payload)
    logger.info(
        "Wrote countries_simplified.geojson with %d features",
        len(simplified_features),
    )


# ---------------------------------------------------------------------------
# Static fallback maps for Natural Earth ``-99`` sentinels (microstates)
# ---------------------------------------------------------------------------

# Lower-case English names → ISO-3.
_NAME_TO_ISO3: dict[str, str] = {
    "andorra": "AND",
    "monaco": "MCO",
    "liechtenstein": "LIE",
    "san marino": "SMR",
    "vatican": "VAT",
    "vatican city": "VAT",
    "kosovo": "XKX",
    "republic of kosovo": "XKX",
}

# Natural Earth uses non-ISO codes for some entities. Remap to canonical ISO-3.
_NE_CODE_REMAP: dict[str, str] = {
    "KOS": "XKX",  # Kosovo
}

_ISO3_TO_ISO2: dict[str, str] = {
    "AUT": "AT", "BEL": "BE", "BGR": "BG", "HRV": "HR", "CYP": "CY",
    "CZE": "CZ", "DNK": "DK", "EST": "EE", "FIN": "FI", "FRA": "FR",
    "DEU": "DE", "GRC": "GR", "HUN": "HU", "IRL": "IE", "ITA": "IT",
    "LVA": "LV", "LTU": "LT", "LUX": "LU", "MLT": "MT", "NLD": "NL",
    "POL": "PL", "PRT": "PT", "ROU": "RO", "SVK": "SK", "SVN": "SI",
    "ESP": "ES", "SWE": "SE", "GBR": "GB", "NOR": "NO", "CHE": "CH",
    "ISL": "IS", "BIH": "BA", "SRB": "RS", "MKD": "MK", "MNE": "ME",
    "ALB": "AL", "XKX": "XK", "MDA": "MD", "UKR": "UA", "BLR": "BY",
    "AND": "AD", "MCO": "MC", "LIE": "LI", "SMR": "SM", "VAT": "VA",
}

# Static capital lookup. Natural Earth's admin-0 countries dataset does not
# carry a `CAPITAL` column, so we hardcode this small, well-known table
# rather than join against populated_places (which is fetched separately by
# build_cities.py for a different purpose).
_ISO3_TO_CAPITAL: dict[str, str] = {
    "AUT": "Vienna", "BEL": "Brussels", "BGR": "Sofia", "HRV": "Zagreb",
    "CYP": "Nicosia", "CZE": "Prague", "DNK": "Copenhagen", "EST": "Tallinn",
    "FIN": "Helsinki", "FRA": "Paris", "DEU": "Berlin", "GRC": "Athens",
    "HUN": "Budapest", "IRL": "Dublin", "ITA": "Rome", "LVA": "Riga",
    "LTU": "Vilnius", "LUX": "Luxembourg", "MLT": "Valletta",
    "NLD": "Amsterdam", "POL": "Warsaw", "PRT": "Lisbon", "ROU": "Bucharest",
    "SVK": "Bratislava", "SVN": "Ljubljana", "ESP": "Madrid",
    "SWE": "Stockholm", "GBR": "London", "NOR": "Oslo", "CHE": "Bern",
    "ISL": "Reykjavik", "BIH": "Sarajevo", "SRB": "Belgrade", "MKD": "Skopje",
    "MNE": "Podgorica", "ALB": "Tirana", "XKX": "Pristina", "MDA": "Chisinau",
    "UKR": "Kyiv", "BLR": "Minsk", "AND": "Andorra la Vella", "MCO": "Monaco",
    "LIE": "Vaduz", "SMR": "San Marino", "VAT": "Vatican City",
}


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    """Entrypoint for ``python backend/scripts/build_countries.py``."""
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
