/**
 * Layer endpoint — see ARCHITECTURE.md §4.4.
 */
import { fetchJson } from './client';
import type { LayerFeatureCollection } from '../types/api';
import type { LayerName } from '../types/layers';
import type { BBoxParam } from '../lib/bbox';

export function getLayer(
  name: LayerName,
  bbox: BBoxParam,
  zoom: number,
  signal?: AbortSignal,
): Promise<LayerFeatureCollection> {
  const params = new URLSearchParams({ bbox, zoom: String(zoom) });
  return fetchJson<LayerFeatureCollection>(`/layers/${name}?${params.toString()}`, { signal });
}
