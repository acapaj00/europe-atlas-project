/**
 * Root Zustand store. Combines view-mode, layer toggles, and selection slices.
 */
import { create } from 'zustand';
import { createViewModeSlice, type ViewModeSlice } from './viewMode';
import { createLayerTogglesSlice } from './layerToggles';
import { createSelectionSlice, type SelectionSlice } from './selection';
import type { LayerTogglesState } from '../types/layers';

export type AppState = ViewModeSlice & LayerTogglesState & SelectionSlice;

export const useStore = create<AppState>()((...args) => ({
  ...createViewModeSlice(...args),
  ...createLayerTogglesSlice(...args),
  ...createSelectionSlice(...args),
}));

// Convenience selectors. Exported as named functions so callers can pass
// them directly to `useStore(selector)` without re-creating closures.

export const selectViewMode = (s: AppState): ViewModeSlice['viewMode'] => s.viewMode;

export const selectSelectedCountryId = (s: AppState): string | null => {
  if (s.viewMode.kind === 'EUROPE') return null;
  return s.viewMode.countryId;
};

export const selectSelectedCityId = (s: AppState): string | null => {
  if (s.viewMode.kind === 'CITY') return s.viewMode.cityId;
  return null;
};
