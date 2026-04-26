/**
 * API response interfaces. Mirrors §4.1–4.5 of ARCHITECTURE.md exactly.
 */
import type { MultiPolygon, Point, Polygon, Geometry } from './geojson';
import type { LayerName } from './layers';

// 4.1 GET /health
export interface HealthResponse {
  status: 'ok';
  version: string;
}

// 4.2 GET /countries
export interface CountryProperties {
  iso_a3: string;
  iso_a2: string;
  name: string;
  name_local: string | null;
}

export interface CountryFeature {
  type: 'Feature';
  geometry: Polygon | MultiPolygon;
  properties: CountryProperties;
}

export interface CountriesFeatureCollection {
  type: 'FeatureCollection';
  features: CountryFeature[];
}

// 4.3 GET /countries/{country_id}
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
  geometry: Polygon | MultiPolygon;
  properties: CountryMetadata;
}

// 4.4 GET /layers/{layer_name}
export interface LayerFeatureProperties {
  class_name?: string;
  value?: number;
  name?: string;
  [k: string]: string | number | boolean | null | undefined;
}

export interface LayerFeature {
  type: 'Feature';
  geometry: Geometry;
  properties: LayerFeatureProperties;
}

export interface LayerFeatureCollectionMetadata {
  layer: LayerName;
  zoom: number;
  bbox: [number, number, number, number];
  feature_count: number;
  simplified_tolerance: number;
}

export interface LayerFeatureCollection {
  type: 'FeatureCollection';
  features: LayerFeature[];
  metadata: LayerFeatureCollectionMetadata;
}

// 4.5 GET /cities/{country_id}
export interface CityProperties {
  city_id: string;
  name: string;
  population: number | null;
  is_capital: boolean;
}

export interface CityFeature {
  type: 'Feature';
  geometry: Point;
  properties: CityProperties;
}

export interface CitiesFeatureCollection {
  type: 'FeatureCollection';
  features: CityFeature[];
}

// Error envelope (§7)
export interface ErrorEnvelope {
  error: string;
  detail: string | null;
}
