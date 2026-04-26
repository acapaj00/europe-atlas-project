import { describe, expect, it, beforeEach } from 'vitest';
import { create } from 'zustand';
import { createLayerTogglesSlice } from '../layerToggles';
import type { LayerTogglesState } from '../../types/layers';

function buildStore() {
  return create<LayerTogglesState>()((...args) => createLayerTogglesSlice(...args));
}

describe('layerToggles slice', () => {
  let store: ReturnType<typeof buildStore>;

  beforeEach(() => {
    store = buildStore();
  });

  it('initializes with the default toggle set', () => {
    const { toggles } = store.getState();
    expect(toggles.countries.enabled).toBe(true);
    expect(toggles.cities.enabled).toBe(true);
    expect(toggles.terrain.enabled).toBe(false);
    expect(toggles.terrain.opacity).toBe(0.7);
  });

  it('setEnabled updates a single toggle without mutating the rest', () => {
    const before = store.getState().toggles;
    store.getState().setEnabled('terrain', true);
    const after = store.getState().toggles;
    expect(after.terrain.enabled).toBe(true);
    // Untouched toggles preserve identity (immutable update).
    expect(after.cities).toBe(before.cities);
  });

  it('setOpacity clamps to [0, 1]', () => {
    store.getState().setOpacity('vegetation', 1.7);
    expect(store.getState().toggles.vegetation.opacity).toBe(1);

    store.getState().setOpacity('vegetation', -0.4);
    expect(store.getState().toggles.vegetation.opacity).toBe(0);
  });

  it('setOpacity coerces NaN to 0', () => {
    store.getState().setOpacity('hydrology', Number.NaN);
    expect(store.getState().toggles.hydrology.opacity).toBe(0);
  });

  it('setOpacity preserves the enabled flag', () => {
    store.getState().setEnabled('agriculture', true);
    store.getState().setOpacity('agriculture', 0.25);
    expect(store.getState().toggles.agriculture.enabled).toBe(true);
    expect(store.getState().toggles.agriculture.opacity).toBe(0.25);
  });
});
