/**
 * Re-export of GeoJSON namespace types.
 *
 * The `geojson` package (transitive dep of @types/leaflet) provides the
 * GeoJSON namespace globally via the "geojson" types reference in tsconfig.
 * We surface a small set of aliases here so application code never has to
 * touch the global namespace directly.
 */
import type {
  Feature,
  FeatureCollection,
  Geometry,
  GeometryCollection,
  LineString,
  MultiLineString,
  MultiPoint,
  MultiPolygon,
  Point,
  Polygon,
  Position,
} from 'geojson';

export type {
  Feature,
  FeatureCollection,
  Geometry,
  GeometryCollection,
  LineString,
  MultiLineString,
  MultiPoint,
  MultiPolygon,
  Point,
  Polygon,
  Position,
};
