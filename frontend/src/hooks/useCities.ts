/**
 * Loads the cities FeatureCollection for a given country (ISO-3).
 */
import { useEffect, useState } from 'react';
import { getCities } from '../api/cities';
import { ApiError } from '../api/client';
import type { CitiesFeatureCollection } from '../types/api';

export interface UseCitiesResult {
  data: CitiesFeatureCollection | null;
  isLoading: boolean;
  error: ApiError | null;
}

export function useCities(countryId: string | null): UseCitiesResult {
  const [data, setData] = useState<CitiesFeatureCollection | null>(null);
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
    getCities(countryId, controller.signal)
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
  }, [countryId]);

  return { data, isLoading, error };
}
