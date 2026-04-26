/**
 * Cities endpoint — see ARCHITECTURE.md §4.5.
 */
import { fetchJson } from './client';
import type { CitiesFeatureCollection } from '../types/api';

export function getCities(
  countryId: string,
  signal?: AbortSignal,
): Promise<CitiesFeatureCollection> {
  const normalized = countryId.trim().toUpperCase();
  if (!/^[A-Z]{3}$/.test(normalized)) {
    return Promise.reject(new Error(`getCities: invalid ISO-3 country id "${countryId}"`));
  }
  return fetchJson<CitiesFeatureCollection>(`/cities/${normalized}`, { signal });
}
