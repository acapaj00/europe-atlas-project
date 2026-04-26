import { useCountries } from './hooks/useCountries';
import { useCountry } from './hooks/useCountry';
import { useCities } from './hooks/useCities';
import { selectSelectedCountryId, selectViewMode, useStore } from './state/store';
import { AtlasMap } from './components/map/AtlasMap';
import { LayerTogglePanel } from './components/panels/LayerTogglePanel';
import { BreadcrumbBar } from './components/panels/BreadcrumbBar';
import { CountryInfoPanel } from './components/panels/CountryInfoPanel';
import { Spinner } from './components/ui/Spinner';

export function App(): JSX.Element {
  const viewMode = useStore(selectViewMode);
  const selectedCountryId = useStore(selectSelectedCountryId);

  const { data: countries, isLoading: countriesLoading, error: countriesError } = useCountries();

  // GET /countries/{id} fires whenever a country is selected (COUNTRY or CITY mode).
  // Lifted once at the App level (rather than independently in CountryInfoPanel)
  // so a single network round-trip is shared by all consumers.
  const {
    data: countryDetail,
    isLoading: isLoadingCountry,
    error: countryError,
  } = useCountry(selectedCountryId);

  // GET /cities/{id} fires whenever a country is selected.
  const { data: cities } = useCities(selectedCountryId);

  const showRightPanel = viewMode.kind !== 'EUROPE';

  return (
    <div className={`app-shell${showRightPanel ? '' : ' app-shell--no-right'}`}>
      <header className="app-shell__header">
        <BreadcrumbBar countries={countries} cities={cities} />
        <span className="app-shell__header-meta">European Geo-Ecological Atlas</span>
      </header>

      <div className="app-shell__left">
        <LayerTogglePanel />
      </div>

      <div className="app-shell__map">
        {countriesLoading && countries === null ? (
          <div className="app-shell__map-loading">
            <Spinner label="Loading Europe…" />
          </div>
        ) : countriesError !== null ? (
          <div className="panel-error" style={{ margin: 'var(--space-5)' }}>
            Failed to load countries:{' '}
            {countriesError.envelope.detail ?? countriesError.envelope.error}
          </div>
        ) : (
          <AtlasMap countries={countries} countryDetail={countryDetail} cities={cities} />
        )}
      </div>

      {showRightPanel && (
        <div className="app-shell__right">
          <CountryInfoPanel
            countryId={selectedCountryId}
            countryDetail={countryDetail}
            isLoading={isLoadingCountry}
            error={countryError}
          />
        </div>
      )}
    </div>
  );
}
