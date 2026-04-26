/**
 * Typed fetch wrapper. Throws ApiError on non-2xx with the parsed
 * ErrorEnvelope when available, otherwise a synthesized envelope.
 */
import { API_BASE_URL } from '../config/env';
import type { ErrorEnvelope } from '../types/api';

export class ApiError extends Error {
  public readonly status: number;
  public readonly envelope: ErrorEnvelope;

  constructor(status: number, envelope: ErrorEnvelope) {
    super(envelope.detail ?? envelope.error);
    this.name = 'ApiError';
    this.status = status;
    this.envelope = envelope;
  }
}

function joinUrl(base: string, path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }
  const trimmedBase = base.endsWith('/') ? base.slice(0, -1) : base;
  const trimmedPath = path.startsWith('/') ? path : `/${path}`;
  return `${trimmedBase}${trimmedPath}`;
}

function isErrorEnvelope(value: unknown): value is ErrorEnvelope {
  if (typeof value !== 'object' || value === null) return false;
  const candidate = value as Record<string, unknown>;
  if (typeof candidate.error !== 'string') return false;
  // detail is required (string | null); coerce missing to null on parse below.
  return true;
}

function normalizeEnvelope(raw: ErrorEnvelope): ErrorEnvelope {
  return {
    error: raw.error,
    detail: raw.detail ?? null,
  };
}

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = joinUrl(API_BASE_URL, path);
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.headers ?? {}),
      },
    });
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') {
      throw cause;
    }
    throw new ApiError(0, {
      error: 'network_error',
      detail: cause instanceof Error ? cause.message : 'Network request failed',
    });
  }

  if (!response.ok) {
    let envelope: ErrorEnvelope;
    try {
      const body: unknown = await response.json();
      envelope = isErrorEnvelope(body)
        ? normalizeEnvelope(body)
        : { error: `http_${response.status}`, detail: response.statusText || null };
    } catch {
      envelope = {
        error: `http_${response.status}`,
        detail: response.statusText || null,
      };
    }
    throw new ApiError(response.status, envelope);
  }

  try {
    return (await response.json()) as T;
  } catch (cause) {
    throw new ApiError(response.status, {
      error: 'invalid_json',
      detail: cause instanceof Error ? cause.message : 'Could not parse JSON response',
    });
  }
}
