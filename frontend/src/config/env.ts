/**
 * Environment configuration. The dev fallback is the only place a localhost
 * URL is permitted in this codebase.
 */

const FALLBACK_API_BASE_URL = 'http://localhost:8000';

const fromEnv = (import.meta.env.VITE_API_BASE_URL ?? '').trim();

export const API_BASE_URL: string = fromEnv.length > 0 ? fromEnv : FALLBACK_API_BASE_URL;
