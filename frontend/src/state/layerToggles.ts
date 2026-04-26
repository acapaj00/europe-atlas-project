/**
 * Layer toggle state slice — see ARCHITECTURE.md §3.
 */
import type { StateCreator } from 'zustand';
import {
  DEFAULT_TOGGLES,
  type LayerToggle,
  type LayerToggleId,
  type LayerTogglesState,
} from '../types/layers';

function clampOpacity(value: number): number {
  if (Number.isNaN(value)) return 0;
  return Math.min(1, Math.max(0, value));
}

export const createLayerTogglesSlice: StateCreator<LayerTogglesState, [], [], LayerTogglesState> = (
  set,
) => ({
  toggles: { ...DEFAULT_TOGGLES },

  setEnabled: (id, enabled) => {
    set((prev) => updateToggle(prev, id, (t) => ({ ...t, enabled })));
  },

  setOpacity: (id, opacity) => {
    set((prev) => updateToggle(prev, id, (t) => ({ ...t, opacity: clampOpacity(opacity) })));
  },
});

function updateToggle(
  state: Pick<LayerTogglesState, 'toggles'>,
  id: LayerToggleId,
  update: (current: LayerToggle) => LayerToggle,
): Pick<LayerTogglesState, 'toggles'> {
  const current = state.toggles[id];
  if (!current) return state;
  return {
    toggles: {
      ...state.toggles,
      [id]: update(current),
    },
  };
}
