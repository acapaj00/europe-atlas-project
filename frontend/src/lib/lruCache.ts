/**
 * Insertion-order (least-recently-used) cache, capped at ``limit`` entries.
 *
 * Used by ``useLayerData`` to memoize ``${layer}:${bbox}:${zoom}`` payloads
 * (ARCHITECTURE.md §10.13).
 */
export class LruCache<K, V> {
  private readonly limit: number;
  private readonly map = new Map<K, V>();

  constructor(limit: number) {
    if (!Number.isInteger(limit) || limit <= 0) {
      throw new Error(`LruCache limit must be a positive integer, got ${limit}`);
    }
    this.limit = limit;
  }

  get(key: K): V | undefined {
    if (!this.map.has(key)) return undefined;
    const value = this.map.get(key) as V;
    // Refresh insertion order so this becomes the most-recently-used entry.
    this.map.delete(key);
    this.map.set(key, value);
    return value;
  }

  set(key: K, value: V): void {
    if (this.map.has(key)) {
      this.map.delete(key);
    } else if (this.map.size >= this.limit) {
      const oldestKey = this.map.keys().next().value as K | undefined;
      if (oldestKey !== undefined) this.map.delete(oldestKey);
    }
    this.map.set(key, value);
  }

  has(key: K): boolean {
    return this.map.has(key);
  }

  get size(): number {
    return this.map.size;
  }
}
