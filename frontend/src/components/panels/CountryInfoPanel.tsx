import type { ApiError } from '../../api/client';
import type { CountryDetailResponse } from '../../types/api';
import { formatAreaKm2, formatPopulation } from '../../lib/format';
import { Spinner } from '../ui/Spinner';

export interface CountryInfoPanelProps {
  countryId: string | null;
  countryDetail: CountryDetailResponse | null;
  isLoading: boolean;
  error: ApiError | null;
}

export function CountryInfoPanel({
  countryId,
  countryDetail,
  isLoading,
  error,
}: CountryInfoPanelProps): JSX.Element | null {
  if (countryId === null) return null;

  if (isLoading && countryDetail === null) {
    return (
      <aside className="info-panel">
        <Spinner label="Loading country" />
      </aside>
    );
  }

  if (error !== null) {
    return (
      <aside className="info-panel">
        <p className="panel-error">
          Could not load country: {error.envelope.detail ?? error.envelope.error}
        </p>
      </aside>
    );
  }

  if (countryDetail === null) return null;

  const meta = countryDetail.properties;

  return (
    <aside className="info-panel" aria-labelledby="country-name">
      <header>
        <h2 id="country-name" className="info-panel__title">
          {meta.name}
        </h2>
        {meta.name_local !== null && meta.name_local !== meta.name && (
          <p className="info-panel__subtitle">{meta.name_local}</p>
        )}
        <p className="info-panel__subtitle">
          {meta.iso_a3} · {meta.iso_a2}
        </p>
      </header>

      <dl className="info-panel__stats">
        <div className="info-panel__stat">
          <dt>Capital</dt>
          <dd>{meta.capital ?? '—'}</dd>
        </div>
        <div className="info-panel__stat">
          <dt>Population</dt>
          <dd>{formatPopulation(meta.population)}</dd>
        </div>
        <div className="info-panel__stat">
          <dt>Area</dt>
          <dd>{formatAreaKm2(meta.area_km2)}</dd>
        </div>
        <div className="info-panel__stat">
          <dt>ISO codes</dt>
          <dd>
            {meta.iso_a3} / {meta.iso_a2}
          </dd>
        </div>
      </dl>
    </aside>
  );
}
