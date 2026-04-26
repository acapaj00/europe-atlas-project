"""Build the four thematic layer GeoJSON files.

Outputs ``data/processed/layers/{terrain,hydrology,vegetation,agriculture}.geojson``.

- ``hydrology``: tries Natural Earth ``ne_50m_rivers_lake_centerlines`` and
  ``ne_50m_lakes`` (free, CC0). Merges into a single FeatureCollection with
  ``class_name`` ∈ {``"river"``, ``"lake"``}. Falls back to deterministic
  synthetic seeds if downloads fail.
- ``terrain``, ``vegetation``, ``agriculture``: synthesized as deterministic
  random seed polygons distributed across Europe's bounding box. The class
  vocabulary matches what ARCHITECTURE.md expects and is documented in
  ``data/README.md``.

Run as ``python -m backend.scripts.build_layers`` or directly.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import random
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable

import geopandas as gpd
import requests
from shapely.geometry import Polygon, mapping

_SCRIPT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _BACKEND_DIR.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.config import get_settings  # noqa: E402

logger = logging.getLogger("build_layers")

# Bounding box covering Europe (lon/lat). Matches ARCHITECTURE.md fitBounds.
EUROPE_BBOX: tuple[float, float, float, float] = (-25.0, 34.0, 45.0, 72.0)

# Deterministic seeds — re-runs produce byte-identical output for synthesized
# layers as long as the source list and counts don't change.
SEED_TERRAIN: int = 1_001
SEED_VEGETATION: int = 1_002
SEED_AGRICULTURE: int = 1_003
SEED_HYDROLOGY_FALLBACK: int = 1_004

NE_HYDRO_DOWNLOADS: tuple[tuple[str, str, str], ...] = (
    (
        "ne_50m_rivers_lake_centerlines",
        "https://naciscdn.org/naturalearth/50m/physical/ne_50m_rivers_lake_centerlines.zip",
        "river",
    ),
    (
        "ne_50m_lakes",
        "https://naciscdn.org/naturalearth/50m/physical/ne_50m_lakes.zip",
        "lake",
    ),
)


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

def _write_geojson(path: Path, payload: dict[str, Any]) -> None:
    """Write a JSON dict as UTF-8 GeoJSON, ensuring the parent dir exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _try_download(url: str, dest: Path, timeout: int = 60) -> bool:
    """Download ``url`` to ``dest`` if not present; return success."""
    if dest.exists():
        return True
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Download failed %s: %s", url, exc)
        return False


def _extract_zip_shp(zip_path: Path, extract_dir: Path, stem: str) -> Path | None:
    """Extract ``zip_path`` and return the first ``.shp`` matching ``stem``."""
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not extract %s: %s", zip_path, exc)
        return None
    direct = extract_dir / f"{stem}.shp"
    if direct.exists():
        return direct
    found = list(extract_dir.rglob(f"{stem}.shp"))
    return found[0] if found else None


def _intersects_europe(geom: Any) -> bool:
    """Return True if the geometry's bounds overlap Europe's bbox."""
    if geom is None or geom.is_empty:
        return False
    minx, miny, maxx, maxy = geom.bounds
    return (
        maxx >= EUROPE_BBOX[0]
        and minx <= EUROPE_BBOX[2]
        and maxy >= EUROPE_BBOX[1]
        and miny <= EUROPE_BBOX[3]
    )


def _shapely_to_geojson_geom(geom: Any) -> dict[str, Any]:
    """Convert a shapely geometry to a plain GeoJSON dict."""
    return json.loads(json.dumps(mapping(geom)))


# ---------------------------------------------------------------------------
# Hydrology
# ---------------------------------------------------------------------------

def build_hydrology(raw_dir: Path, out_path: Path) -> int:
    """Build the hydrology layer; returns feature count.

    Downloads Natural Earth rivers + lakes when possible; otherwise falls
    back to a small synthesized set and logs a clear warning.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    features: list[dict[str, Any]] = []

    for stem, url, class_name in NE_HYDRO_DOWNLOADS:
        zip_path = raw_dir / f"{stem}.zip"
        extract_dir = raw_dir / stem
        # Check for already-extracted shapefile.
        shp_path = extract_dir / f"{stem}.shp"
        if not shp_path.exists():
            if not _try_download(url, zip_path):
                continue
            shp_path = _extract_zip_shp(zip_path, extract_dir, stem) or shp_path
        if not shp_path.exists():
            logger.warning("Hydrology source %s missing after download", stem)
            continue

        try:
            gdf = gpd.read_file(shp_path)
            if gdf.crs is None:
                gdf = gdf.set_crs("EPSG:4326")
            elif str(gdf.crs).upper() not in {"EPSG:4326", "WGS 84"}:
                gdf = gdf.to_crs("EPSG:4326")
            mask = gdf.geometry.apply(_intersects_europe)
            sub = gdf[mask]
            logger.info(
                "Hydrology %s: %d features in Europe bbox",
                class_name,
                len(sub),
            )
            for _, row in sub.iterrows():
                geom = row.geometry
                if geom is None or geom.is_empty:
                    continue
                # Light simplification (~1.5km) — keeps file size sane.
                simplified = geom.simplify(0.02, preserve_topology=True)
                name = None
                for col in ("name", "Name", "NAME"):
                    if col in row.index and isinstance(row[col], str):
                        name = row[col]
                        break
                props: dict[str, Any] = {"class_name": class_name}
                if name:
                    props["name"] = name
                features.append(
                    {
                        "type": "Feature",
                        "geometry": _shapely_to_geojson_geom(simplified),
                        "properties": props,
                    }
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Hydrology source %s read failed: %s", stem, exc)

    if not features:
        logger.warning(
            "No hydrology source data available; falling back to synthetic seeds"
        )
        features = _synthesize_hydrology_seed()

    payload = {"type": "FeatureCollection", "features": features}
    _write_geojson(out_path, payload)
    return len(features)


def _synthesize_hydrology_seed() -> list[dict[str, Any]]:
    """Deterministic synthetic hydrology fallback: a few rivers + a few lakes."""
    rng = random.Random(SEED_HYDROLOGY_FALLBACK)
    features: list[dict[str, Any]] = []
    # Synthetic rivers as LineStrings.
    for i in range(20):
        start_lon = rng.uniform(EUROPE_BBOX[0], EUROPE_BBOX[2] - 4)
        start_lat = rng.uniform(EUROPE_BBOX[1], EUROPE_BBOX[3] - 2)
        coords: list[list[float]] = [[round(start_lon, 4), round(start_lat, 4)]]
        for _ in range(6):
            start_lon += rng.uniform(-1.0, 1.5)
            start_lat += rng.uniform(-0.5, 0.7)
            coords.append([round(start_lon, 4), round(start_lat, 4)])
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": coords},
                "properties": {
                    "class_name": "river",
                    "name": f"Synthetic River {i + 1}",
                },
            }
        )
    # Synthetic lakes as Polygons.
    for i in range(15):
        cx = rng.uniform(EUROPE_BBOX[0] + 1, EUROPE_BBOX[2] - 1)
        cy = rng.uniform(EUROPE_BBOX[1] + 1, EUROPE_BBOX[3] - 1)
        r = rng.uniform(0.1, 0.4)
        ring = [
            [
                round(cx + r * math.cos(2 * math.pi * t / 12), 4),
                round(cy + r * math.sin(2 * math.pi * t / 12), 4),
            ]
            for t in range(12)
        ]
        ring.append(ring[0])
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": {
                    "class_name": "lake",
                    "name": f"Synthetic Lake {i + 1}",
                },
            }
        )
    return features


# ---------------------------------------------------------------------------
# Synthetic polygon layers (terrain, vegetation, agriculture)
# ---------------------------------------------------------------------------

def _generate_polygons(
    seed: int,
    classes: Iterable[tuple[str, float | None]],
    count: int,
    *,
    min_size: float = 0.4,
    max_size: float = 1.6,
) -> list[dict[str, Any]]:
    """Generate ``count`` deterministic polygons distributed across Europe.

    Each ``classes`` tuple is ``(class_name, value_hint)``. ``value_hint`` is
    used as the centre of a small random distribution if non-None; otherwise
    ``properties.value`` is omitted.
    """
    rng = random.Random(seed)
    class_list = list(classes)
    out: list[dict[str, Any]] = []
    minx, miny, maxx, maxy = EUROPE_BBOX
    for i in range(count):
        cls_name, value_hint = class_list[i % len(class_list)]
        cx = rng.uniform(minx + 0.5, maxx - 0.5)
        cy = rng.uniform(miny + 0.5, maxy - 0.5)
        w = rng.uniform(min_size, max_size)
        h = rng.uniform(min_size, max_size)
        # Build a light pseudo-organic polygon (rotated rectangle with jitter).
        base_corners = [
            (-w / 2, -h / 2),
            (w / 2, -h / 2),
            (w / 2, h / 2),
            (-w / 2, h / 2),
        ]
        theta = rng.uniform(0, math.pi)
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        ring: list[list[float]] = []
        for x, y in base_corners:
            jitter_x = rng.uniform(-0.05, 0.05)
            jitter_y = rng.uniform(-0.05, 0.05)
            rx = x * cos_t - y * sin_t + jitter_x
            ry = x * sin_t + y * cos_t + jitter_y
            ring.append([round(cx + rx, 4), round(cy + ry, 4)])
        ring.append(ring[0])
        polygon = Polygon(ring)
        if not polygon.is_valid or polygon.is_empty:
            polygon = polygon.buffer(0)
            if polygon.is_empty:
                continue
        props: dict[str, Any] = {"class_name": cls_name}
        if value_hint is not None:
            props["value"] = round(
                value_hint + rng.uniform(-value_hint * 0.2, value_hint * 0.2), 3
            )
        out.append(
            {
                "type": "Feature",
                "geometry": _shapely_to_geojson_geom(polygon),
                "properties": props,
            }
        )
    return out


def build_terrain(out_path: Path) -> int:
    """Synthesize the terrain layer."""
    features = _generate_polygons(
        SEED_TERRAIN,
        classes=[
            # value_hint roughly encodes typical elevation in metres.
            ("alpine", 2200.0),
            ("mountain", 1100.0),
            ("lowland", 120.0),
            ("coastal", 25.0),
        ],
        count=120,
    )
    payload = {"type": "FeatureCollection", "features": features}
    _write_geojson(out_path, payload)
    return len(features)


def build_vegetation(out_path: Path) -> int:
    """Synthesize the vegetation layer."""
    features = _generate_polygons(
        SEED_VEGETATION,
        classes=[
            ("coniferous_forest", 0.72),
            ("broadleaf_forest", 0.65),
            ("mixed_forest", 0.6),
            ("mediterranean_shrubland", 0.45),
        ],
        count=140,
        min_size=0.3,
        max_size=1.4,
    )
    payload = {"type": "FeatureCollection", "features": features}
    _write_geojson(out_path, payload)
    return len(features)


def build_agriculture(out_path: Path) -> int:
    """Synthesize the agriculture layer."""
    features = _generate_polygons(
        SEED_AGRICULTURE,
        classes=[
            ("crops", 0.8),
            ("vineyards", 0.55),
            ("olive_groves", 0.5),
        ],
        count=110,
        min_size=0.3,
        max_size=1.2,
    )
    payload = {"type": "FeatureCollection", "features": features}
    _write_geojson(out_path, payload)
    return len(features)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def build(raw_dir: Path, processed_dir: Path) -> None:
    """Build all four thematic-layer GeoJSON files."""
    layers_dir = processed_dir / "layers"
    layers_dir.mkdir(parents=True, exist_ok=True)

    n_hydro = build_hydrology(raw_dir, layers_dir / "hydrology.geojson")
    logger.info("hydrology.geojson: %d features", n_hydro)

    n_terrain = build_terrain(layers_dir / "terrain.geojson")
    logger.info("terrain.geojson: %d features (synthetic)", n_terrain)

    n_veg = build_vegetation(layers_dir / "vegetation.geojson")
    logger.info("vegetation.geojson: %d features (synthetic)", n_veg)

    n_ag = build_agriculture(layers_dir / "agriculture.geojson")
    logger.info("agriculture.geojson: %d features (synthetic)", n_ag)


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    """Entrypoint for ``python backend/scripts/build_layers.py``."""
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
