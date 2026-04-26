import { useMemo } from 'react';
import { GeoJSON } from 'react-leaflet';
import type { PathOptions } from 'leaflet';
import { useStore } from '../../state/store';
import { useLayerData } from '../../hooks/useLayerData';
import type { LayerName } from '../../types/layers';

export interface DynamicLayerProps {
  layer: LayerName;
}

const COLOR_BY_LAYER: Record<LayerName, string> = {
  terrain: '#a07b3a',
  hydrology: '#2c6fb1',
  vegetation: '#3a8a4a',
  agriculture: '#c39b3a',
};

function styleFor(layer: LayerName, opacity: number): PathOptions {
  const fill = COLOR_BY_LAYER[layer];
  return {
    color: fill,
    weight: 0.6,
    fillColor: fill,
    fillOpacity: opacity * 0.5,
    opacity: opacity,
  };
}

export function DynamicLayer({ layer }: DynamicLayerProps): JSX.Element | null {
  const toggle = useStore((s) => s.toggles[layer]);
  const bbox = useStore((s) => s.bbox);
  const zoom = useStore((s) => s.zoom);

  const { data } = useLayerData(layer, bbox, zoom, toggle.enabled);

  const computedStyle = useMemo<PathOptions>(
    () => styleFor(layer, toggle.opacity),
    [layer, toggle.opacity],
  );

  if (!toggle.enabled || data === null) return null;

  // Re-key on bbox/zoom/opacity so Leaflet rebuilds the GeoJSON layer
  // rather than carrying stale features.
  const key = `${layer}:${data.metadata.bbox.join(',')}:${data.metadata.zoom}:${toggle.opacity.toFixed(2)}`;

  return <GeoJSON key={key} data={data} style={() => computedStyle} />;
}
