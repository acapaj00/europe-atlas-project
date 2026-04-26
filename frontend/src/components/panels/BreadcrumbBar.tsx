import { selectViewMode, useStore } from '../../state/store';
import type { CitiesFeatureCollection, CountriesFeatureCollection } from '../../types/api';

export interface BreadcrumbBarProps {
  countries: CountriesFeatureCollection | null;
  cities: CitiesFeatureCollection | null;
}

export function BreadcrumbBar({ countries, cities }: BreadcrumbBarProps): JSX.Element {
  const viewMode = useStore(selectViewMode);
  const clearCountry = useStore((s) => s.clearCountry);
  const clearCity = useStore((s) => s.clearCity);

  const countryName =
    viewMode.kind === 'EUROPE'
      ? null
      : (findCountryName(countries, viewMode.countryId) ?? viewMode.countryId);

  const cityName =
    viewMode.kind === 'CITY' ? (findCityName(cities, viewMode.cityId) ?? viewMode.cityId) : null;

  return (
    <nav className="breadcrumb" aria-label="Breadcrumb">
      {viewMode.kind === 'EUROPE' ? (
        <span className="breadcrumb__crumb breadcrumb__crumb--current">Europe</span>
      ) : (
        <button
          type="button"
          className="breadcrumb__crumb"
          onClick={clearCountry}
          aria-label="Back to Europe overview"
        >
          Europe
        </button>
      )}

      {countryName !== null && (
        <>
          <span className="breadcrumb__sep" aria-hidden>
            ›
          </span>
          {viewMode.kind === 'COUNTRY' ? (
            <span className="breadcrumb__crumb breadcrumb__crumb--current">{countryName}</span>
          ) : (
            <button
              type="button"
              className="breadcrumb__crumb"
              onClick={clearCity}
              aria-label={`Back to ${countryName}`}
            >
              {countryName}
            </button>
          )}
        </>
      )}

      {cityName !== null && (
        <>
          <span className="breadcrumb__sep" aria-hidden>
            ›
          </span>
          <span className="breadcrumb__crumb breadcrumb__crumb--current">{cityName}</span>
        </>
      )}
    </nav>
  );
}

function findCountryName(
  countries: CountriesFeatureCollection | null,
  iso3: string,
): string | null {
  if (countries === null) return null;
  const match = countries.features.find((f) => f.properties.iso_a3 === iso3);
  return match?.properties.name ?? null;
}

function findCityName(cities: CitiesFeatureCollection | null, cityId: string): string | null {
  if (cities === null) return null;
  const match = cities.features.find((f) => f.properties.city_id === cityId);
  return match?.properties.name ?? null;
}
