/**
 * Country endpoints — see ARCHITECTURE.md §4.2 / §4.3.
 */
import { fetchJson } from './client';
import type { CountriesFeatureCollection, CountryDetailResponse } from '../types/api';

export function getCountries(signal?: AbortSignal): Promise<CountriesFeatureCollection> {
  return fetchJson<CountriesFeatureCollection>('/countries', { signal });
}

export function getCountry(id: string, signal?: AbortSignal): Promise<CountryDetailResponse> {
  const normalized = id.trim().toUpperCase();
  if (!/^[A-Z]{3}$/.test(normalized)) {
    return Promise.reject(new Error(`getCountry: invalid ISO-3 country id "${id}"`));
  }
  return fetchJson<CountryDetailResponse>(`/countries/${normalized}`, { signal });
}
