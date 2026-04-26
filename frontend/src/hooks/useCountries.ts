/**
 * Loads the simplified Europe-overview FeatureCollection once.
 */
import { useEffect, useState } from 'react';
import { getCountries } from '../api/countries';
import { ApiError } from '../api/client';
import type { CountriesFeatureCollection } from '../types/api';

export interface UseCountriesResult {
  data: CountriesFeatureCollection | null;
  isLoading: boolean;
  error: ApiError | null;
}

export function useCountries(): UseCountriesResult {
  const [data, setData] = useState<CountriesFeatureCollection | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    setError(null);
    getCountries(controller.signal)
      .then((fc) => {
        setData(fc);
        setIsLoading(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (err instanceof ApiError) setError(err);
        else setError(new ApiError(0, { error: 'unknown_error', detail: null }));
        setIsLoading(false);
      });
    return () => controller.abort();
  }, []);

  return { data, isLoading, error };
}
