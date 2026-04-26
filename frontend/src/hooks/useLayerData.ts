/**
 * Loads a dynamic layer's FeatureCollection for the current bbox + zoom.
 *
 * Caching: an in-memory LRU keyed by `${layer}:${bbox}:${zoom}`, capped at
 * 32 entries — see ARCHITECTURE.md §3 / §10.13.
 *
 * Disabled layers must NOT call this hook (the caller is responsible).
 */
import { useEffect, useState } from 'react';
import { getLayer } from '../api/layers';
import { ApiError } from '../api/client';
import type { LayerFeatureCollection } from '../types/api';
import type { LayerName } from '../types/layers';
import type { BBoxParam } from '../lib/bbox';
import { LruCache } from '../lib/lruCache';

const CACHE_LIMIT = 32;

const cache = new LruCache<string, LayerFeatureCollection>(CACHE_LIMIT);

function cacheKey(layer: LayerName, bbox: BBoxParam, zoom: number): string {
  return `${layer}:${bbox}:${zoom}`;
}

export interface UseLayerDataResult {
  data: LayerFeatureCollection | null;
  isLoading: boolean;
  error: ApiError | null;
}

export function useLayerData(
  layer: LayerName,
  bbox: BBoxParam | null,
  zoom: number | null,
  enabled: boolean,
): UseLayerDataResult {
  const [data, setData] = useState<LayerFeatureCollection | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (!enabled || bbox === null || zoom === null) {
      setData(null);
      setError(null);
      setIsLoading(false);
      return;
    }

    const key = cacheKey(layer, bbox, zoom);
    const cached = cache.get(key);
    if (cached !== undefined) {
      setData(cached);
      setError(null);
      setIsLoading(false);
      return;
    }

    const controller = new AbortController();
    setIsLoading(true);
    setError(null);
    getLayer(layer, bbox, zoom, controller.signal)
      .then((fc) => {
        cache.set(key, fc);
        setData(fc);
        setIsLoading(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (err instanceof ApiError) setError(err);
        else setError(new ApiError(0, { error: 'unknown_error', detail: null }));
        setIsLoading(false);
      });

    return () => controller.abort();
  }, [layer, bbox, zoom, enabled]);

  return { data, isLoading, error };
}
