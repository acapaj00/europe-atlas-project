import { useEffect } from 'react';
import { Marker, Tooltip, useMap } from 'react-leaflet';
import L from 'leaflet';
import { selectSelectedCityId, useStore } from '../../state/store';
import type { CitiesFeatureCollection, CityFeature } from '../../types/api';

export interface CitiesLayerProps {
  cities: CitiesFeatureCollection | null;
}

const ICON_SIZE = 14;
const ICON_HALF = ICON_SIZE / 2;
const CITY_FLY_ZOOM = 11;

function buildIcon(opts: { isCapital: boolean; isSelected: boolean }): L.DivIcon {
  const classes = ['atlas-city-marker'];
  if (opts.isCapital) classes.push('atlas-city-marker--capital');
  if (opts.isSelected) classes.push('atlas-city-marker--selected');
  return L.divIcon({
    className: classes.join(' '),
    iconSize: [ICON_SIZE, ICON_SIZE],
    iconAnchor: [ICON_HALF, ICON_HALF],
  });
}

export function CitiesLayer({ cities }: CitiesLayerProps): JSX.Element | null {
  const selectCity = useStore((s) => s.selectCity);
  const selectedCityId = useStore(selectSelectedCityId);
  const map = useMap();

  useEffect(() => {
    if (selectedCityId === null || cities === null) return;
    const target = cities.features.find((f) => f.properties.city_id === selectedCityId);
    if (target === undefined) return;
    const [lon, lat] = target.geometry.coordinates;
    if (typeof lon === 'number' && typeof lat === 'number') {
      map.flyTo([lat, lon], CITY_FLY_ZOOM, { duration: 0.8 });
    }
  }, [selectedCityId, cities, map]);

  if (cities === null) return null;

  return (
    <>
      {cities.features.map((feature: CityFeature) => {
        const [lon, lat] = feature.geometry.coordinates;
        if (typeof lon !== 'number' || typeof lat !== 'number') return null;
        const isSelected = feature.properties.city_id === selectedCityId;
        const icon = buildIcon({
          isCapital: feature.properties.is_capital,
          isSelected,
        });
        return (
          <Marker
            key={feature.properties.city_id}
            position={[lat, lon]}
            icon={icon}
            eventHandlers={{
              click: () => selectCity(feature.properties.city_id),
            }}
            keyboard
            riseOnHover
          >
            <Tooltip
              direction="top"
              offset={[0, -ICON_HALF]}
              opacity={1}
              className="atlas-city-tooltip"
            >
              {feature.properties.name}
            </Tooltip>
          </Marker>
        );
      })}
    </>
  );
}
