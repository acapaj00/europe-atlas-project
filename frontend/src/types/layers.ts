/**
 * Layer toggle type definitions. Mirrors §3 of ARCHITECTURE.md exactly.
 */

export type LayerName = 'terrain' | 'hydrology' | 'vegetation' | 'agriculture';

export type LayerGroup =
  | 'Geography'
  | 'Vegetation'
  | 'Agriculture'
  | 'Cities'
  | 'Hydrology'
  | 'Terrain';

export type LayerToggleId = LayerName | 'countries' | 'cities';

export interface LayerToggle {
  id: LayerToggleId;
  enabled: boolean;
  /** 0..1 inclusive. */
  opacity: number;
  displayName: string;
  group: LayerGroup;
}

export interface LayerTogglesState {
  toggles: Record<LayerToggleId, LayerToggle>;
  setEnabled: (id: LayerToggleId, enabled: boolean) => void;
  setOpacity: (id: LayerToggleId, opacity: number) => void;
}

/**
 * Default toggle set — copied verbatim from ARCHITECTURE.md §3.
 */
export const DEFAULT_TOGGLES: Record<LayerToggleId, LayerToggle> = {
  countries: {
    id: 'countries',
    enabled: true,
    opacity: 1.0,
    displayName: 'Country borders',
    group: 'Geography',
  },
  cities: {
    id: 'cities',
    enabled: true,
    opacity: 1.0,
    displayName: 'Cities',
    group: 'Cities',
  },
  terrain: {
    id: 'terrain',
    enabled: false,
    opacity: 0.7,
    displayName: 'Terrain',
    group: 'Terrain',
  },
  hydrology: {
    id: 'hydrology',
    enabled: false,
    opacity: 0.8,
    displayName: 'Rivers & lakes',
    group: 'Hydrology',
  },
  vegetation: {
    id: 'vegetation',
    enabled: false,
    opacity: 0.6,
    displayName: 'Vegetation',
    group: 'Vegetation',
  },
  agriculture: {
    id: 'agriculture',
    enabled: false,
    opacity: 0.6,
    displayName: 'Agriculture',
    group: 'Agriculture',
  },
};

/** Layer toggle ids that are dynamic (bbox-driven). */
export const DYNAMIC_LAYER_IDS: LayerName[] = ['terrain', 'hydrology', 'vegetation', 'agriculture'];

export function isLayerName(id: LayerToggleId): id is LayerName {
  return id === 'terrain' || id === 'hydrology' || id === 'vegetation' || id === 'agriculture';
}
