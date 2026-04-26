/**
 * Loads detail GeoJSON + metadata for a single country (ISO-3 keyed).
 */
import { useEffect, useState } from 'react';
import { getCountry } from '../api/countries';
import { ApiError } from '../api/client';
import type { CountryDetailResponse } from '../types/api';

export interface UseCountryResult {
  data: CountryDetailResponse | null;
  isLoading: boolean;
  error: ApiError | null;
}

export function useCountry(countryId: string | null): UseCountryResult {
  const [data, setData] = useState<CountryDetailResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (countryId === null) {
      setData(null);
      setError(null);
      setIsLoading(false);
      return;
    }
    const controller = new AbortController();
    setIsLoading(true);
    setError(null);
    getCountry(countryId, controller.signal)
      .then((feature) => {
        setData(feature);
        setIsLoading(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (err instanceof ApiError) setError(err);
        else setError(new ApiError(0, { error: 'unknown_error', detail: null }));
        setIsLoading(false);
      });
    return () => controller.abort();
  }, [countryId]);

  return { data, isLoading, error };
}
