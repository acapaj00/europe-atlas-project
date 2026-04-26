import { useEffect } from 'react';
import { GeoJSON, useMap } from 'react-leaflet';
import L, { type PathOptions } from 'leaflet';
import type { CountryDetailResponse } from '../../types/api';

export interface CountryFocusLayerProps {
  country: CountryDetailResponse | null;
  /** When true, fitBounds to the country on mount/update. */
  fitBounds?: boolean;
}

const focusStyle: PathOptions = {
  color: '#0f6b6f',
  weight: 1.6,
  fillColor: '#7fc7c0',
  fillOpacity: 0.18,
};

export function CountryFocusLayer({
  country,
  fitBounds = true,
}: CountryFocusLayerProps): JSX.Element | null {
  const map = useMap();

  useEffect(() => {
    if (!fitBounds || country === null) return;
    try {
      const layer = L.geoJSON(country);
      const bounds = layer.getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [40, 40] });
      }
    } catch (cause) {
      console.warn('CountryFocusLayer: failed to fitBounds', cause);
    }
  }, [country, fitBounds, map]);

  if (country === null) return null;

  return <GeoJSON key={country.properties.iso_a3} data={country} style={() => focusStyle} />;
}
