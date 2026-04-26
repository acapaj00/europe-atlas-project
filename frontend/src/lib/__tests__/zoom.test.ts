import { describe, expect, it } from 'vitest';
import { MAX_ZOOM, MIN_ZOOM, clampZoom, isWithinSupportedZoom } from '../zoom';

describe('clampZoom', () => {
  it('returns MIN_ZOOM for NaN input', () => {
    expect(clampZoom(Number.NaN)).toBe(MIN_ZOOM);
  });

  it('rounds fractional zooms to the nearest integer', () => {
    expect(clampZoom(8.4)).toBe(8);
    expect(clampZoom(8.6)).toBe(9);
  });

  it('clamps below MIN_ZOOM', () => {
    expect(clampZoom(-5)).toBe(MIN_ZOOM);
  });

  it('clamps above MAX_ZOOM', () => {
    expect(clampZoom(99)).toBe(MAX_ZOOM);
  });
});

describe('isWithinSupportedZoom', () => {
  it('accepts the boundaries of the supported window', () => {
    expect(isWithinSupportedZoom(MIN_ZOOM)).toBe(true);
    expect(isWithinSupportedZoom(MAX_ZOOM)).toBe(true);
  });

  it('rejects zooms below or above the window', () => {
    expect(isWithinSupportedZoom(-1)).toBe(false);
    expect(isWithinSupportedZoom(MAX_ZOOM + 1)).toBe(false);
  });

  it('rejects non-finite inputs', () => {
    expect(isWithinSupportedZoom(Number.NaN)).toBe(false);
    expect(isWithinSupportedZoom(Number.POSITIVE_INFINITY)).toBe(false);
  });
});
