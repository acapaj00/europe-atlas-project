import { useMemo } from 'react';
import { GeoJSON } from 'react-leaflet';
import type { Layer, PathOptions, LeafletMouseEvent, Path } from 'leaflet';
import type { Feature as GFeature, Geometry } from 'geojson';
import { selectViewMode, useStore } from '../../state/store';
import type { CountriesFeatureCollection, CountryProperties } from '../../types/api';

export interface CountriesLayerProps {
  countries: CountriesFeatureCollection | null;
}

// Real color values — Leaflet renders into SVG attributes, which cannot
// resolve CSS custom properties. Keep these synced with `tokens.css`.
const COLOR_STROKE = '#3a4a58';
const COLOR_FILL = '#dfe6e1';
const COLOR_HOVER = '#7fc7c0';
const COLOR_DIM_STROKE = '#6a7480';
const COLOR_DIM_FILL = '#eef0ee';

const baseStyle: PathOptions = {
  color: COLOR_STROKE,
  weight: 0.9,
  fillColor: COLOR_FILL,
  fillOpacity: 0.45,
};

const dimStyle: PathOptions = {
  color: COLOR_DIM_STROKE,
  weight: 0.6,
  fillColor: COLOR_DIM_FILL,
  fillOpacity: 0.18,
};

export function CountriesLayer({ countries }: CountriesLayerProps): JSX.Element | null {
  const viewMode = useStore(selectViewMode);
  const selectCountry = useStore((s) => s.selectCountry);

  const selectedCountryId = viewMode.kind === 'EUROPE' ? null : viewMode.countryId;

  const styleFor = useMemo(() => {
    return (feature: GFeature<Geometry, CountryProperties> | undefined): PathOptions => {
      if (feature === undefined) return baseStyle;
      const iso3 = feature.properties.iso_a3;
      if (selectedCountryId !== null && iso3 !== selectedCountryId) {
        return dimStyle;
      }
      return baseStyle;
    };
  }, [selectedCountryId]);

  if (countries === null) return null;

  const onEachFeature = (feature: GFeature<Geometry, CountryProperties>, layer: Layer): void => {
    const iso3 = feature.properties.iso_a3;
    layer.on({
      click: (_e: LeafletMouseEvent) => {
        selectCountry(iso3);
      },
      mouseover: (e: LeafletMouseEvent) => {
        const target = e.target as Path;
        target.setStyle({ fillColor: COLOR_HOVER, fillOpacity: 0.55 });
      },
      mouseout: (e: LeafletMouseEvent) => {
        const target = e.target as Path;
        target.setStyle(styleFor(feature));
      },
    });
    layer.bindTooltip(feature.properties.name, {
      sticky: true,
      direction: 'auto',
    });
  };

  return (
    <GeoJSON
      key={selectedCountryId ?? 'EUROPE'}
      data={countries}
      style={(feature) => styleFor(feature as GFeature<Geometry, CountryProperties> | undefined)}
      onEachFeature={(feature, layer) =>
        onEachFeature(feature as GFeature<Geometry, CountryProperties>, layer)
      }
    />
  );
}
