import { describe, expect, it } from 'vitest';
import { latLngBounds } from 'leaflet';
import { leafletBoundsToBboxParam } from '../bbox';

describe('leafletBoundsToBboxParam', () => {
  it('emits west,south,east,north order', () => {
    const bounds = latLngBounds([10.1234, -1.532], [51.089, 4.0]);
    expect(leafletBoundsToBboxParam(bounds)).toBe('-1.532,10.1234,4,51.089');
  });

  it('rounds each coordinate to 4 decimal places', () => {
    const bounds = latLngBounds([48.123456789, 2.345678901], [49.987654321, 5.111111111]);
    const out = leafletBoundsToBboxParam(bounds);
    out
      .split(',')
      .map((piece) => piece.split('.')[1] ?? '')
      .forEach((decimals) => {
        expect(decimals.length).toBeLessThanOrEqual(4);
      });
    expect(out).toBe('2.3457,48.1235,5.1111,49.9877');
  });

  it('preserves negative longitudes and latitudes', () => {
    const bounds = latLngBounds([-12.5, -45.0], [-1.0, -10.0]);
    expect(leafletBoundsToBboxParam(bounds)).toBe('-45,-12.5,-10,-1');
  });
});
