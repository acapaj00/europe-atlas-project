import { describe, expect, it } from 'vitest';
import { LruCache } from '../lruCache';

describe('LruCache', () => {
  it('returns undefined for a missing key', () => {
    const cache = new LruCache<string, number>(2);
    expect(cache.get('missing')).toBeUndefined();
  });

  it('stores values and returns them via get', () => {
    const cache = new LruCache<string, number>(2);
    cache.set('a', 1);
    expect(cache.get('a')).toBe(1);
    expect(cache.has('a')).toBe(true);
  });

  it('evicts the least-recently-used entry on overflow', () => {
    const cache = new LruCache<string, number>(2);
    cache.set('a', 1);
    cache.set('b', 2);
    cache.set('c', 3); // evicts 'a'
    expect(cache.has('a')).toBe(false);
    expect(cache.has('b')).toBe(true);
    expect(cache.has('c')).toBe(true);
  });

  it('refreshes insertion order on get', () => {
    const cache = new LruCache<string, number>(2);
    cache.set('a', 1);
    cache.set('b', 2);
    // Touch 'a' so 'b' becomes the LRU candidate.
    expect(cache.get('a')).toBe(1);
    cache.set('c', 3);
    expect(cache.has('a')).toBe(true);
    expect(cache.has('b')).toBe(false);
    expect(cache.has('c')).toBe(true);
  });

  it('updates the value and order when setting an existing key', () => {
    const cache = new LruCache<string, number>(2);
    cache.set('a', 1);
    cache.set('b', 2);
    cache.set('a', 10); // refresh + update
    cache.set('c', 3); // should evict 'b' now
    expect(cache.get('a')).toBe(10);
    expect(cache.has('b')).toBe(false);
    expect(cache.has('c')).toBe(true);
  });

  it('handles the spec-mandated 32-entry useLayerData cap', () => {
    const cache = new LruCache<string, number>(32);
    for (let i = 0; i < 32; i += 1) {
      cache.set(`k${i}`, i);
    }
    expect(cache.size).toBe(32);
    cache.set('k32', 32); // forces eviction
    expect(cache.size).toBe(32);
    expect(cache.has('k0')).toBe(false);
    expect(cache.has('k32')).toBe(true);
    expect(cache.has('k31')).toBe(true);
  });

  it('rejects a non-positive limit', () => {
    expect(() => new LruCache<string, number>(0)).toThrow();
    expect(() => new LruCache<string, number>(-3)).toThrow();
  });
});
