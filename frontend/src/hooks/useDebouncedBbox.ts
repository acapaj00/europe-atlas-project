/**
 * Listens for Leaflet's `moveend` and pushes a debounced (300 ms) bbox + zoom
 * pair into the store. See ARCHITECTURE.md §5.
 */
import { useEffect, useRef } from 'react';
import { useMap, useMapEvent } from 'react-leaflet';
import { leafletBoundsToBboxParam } from '../lib/bbox';
import { clampZoom } from '../lib/zoom';
import { useStore } from '../state/store';

const DEBOUNCE_MS = 300;

export function useDebouncedBbox(): void {
  const map = useMap();
  const setBboxAndZoom = useStore((s) => s.setBboxAndZoom);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Push an initial bbox/zoom on mount so layers can render immediately.
  useEffect(() => {
    const bbox = leafletBoundsToBboxParam(map.getBounds());
    const zoom = clampZoom(map.getZoom());
    setBboxAndZoom(bbox, zoom);
    return () => {
      if (timer.current !== null) clearTimeout(timer.current);
    };
  }, [map, setBboxAndZoom]);

  useMapEvent('moveend', () => {
    if (timer.current !== null) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      const bbox = leafletBoundsToBboxParam(map.getBounds());
      const zoom = clampZoom(map.getZoom());
      setBboxAndZoom(bbox, zoom);
    }, DEBOUNCE_MS);
  });
}
