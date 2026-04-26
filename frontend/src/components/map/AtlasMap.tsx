import { MapContainer, TileLayer } from 'react-leaflet';
import type { LatLngBoundsExpression } from 'leaflet';
import { BboxWatcher } from './BboxWatcher';
import { CountriesLayer } from './CountriesLayer';
import { CountryFocusLayer } from './CountryFocusLayer';
import { CitiesLayer } from './CitiesLayer';
import { DynamicLayer } from './DynamicLayer';
import { selectViewMode, useStore } from '../../state/store';
import { DYNAMIC_LAYER_IDS } from '../../types/layers';
import type {
  CitiesFeatureCollection,
  CountriesFeatureCollection,
  CountryDetailResponse,
} from '../../types/api';

const EUROPE_BOUNDS: LatLngBoundsExpression = [
  [34, -25],
  [72, 45],
];

const OSM_TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

export interface AtlasMapProps {
  countries: CountriesFeatureCollection | null;
  countryDetail: CountryDetailResponse | null;
  cities: CitiesFeatureCollection | null;
}

export function AtlasMap({ countries, countryDetail, cities }: AtlasMapProps): JSX.Element {
  const viewMode = useStore(selectViewMode);
  const toggles = useStore((s) => s.toggles);

  const showCountries = toggles.countries.enabled;
  const showCities =
    toggles.cities.enabled && (viewMode.kind === 'COUNTRY' || viewMode.kind === 'CITY');
  const showFocus = viewMode.kind === 'COUNTRY' || viewMode.kind === 'CITY';

  return (
    <MapContainer
      bounds={EUROPE_BOUNDS}
      className="atlas-map"
      zoomControl
      worldCopyJump
      minZoom={3}
      maxZoom={18}
    >
      <TileLayer url={OSM_TILE_URL} attribution={OSM_ATTRIBUTION} />
      <BboxWatcher />

      {showCountries && <CountriesLayer countries={countries} />}
      {showFocus && <CountryFocusLayer country={countryDetail} fitBounds />}
      {showCities && <CitiesLayer cities={cities} />}

      {DYNAMIC_LAYER_IDS.map((id) =>
        toggles[id].enabled ? <DynamicLayer key={id} layer={id} /> : null,
      )}
    </MapContainer>
  );
}
