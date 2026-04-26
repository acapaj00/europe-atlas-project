/**
 * View-mode state machine — see ARCHITECTURE.md §2.
 */
import type { StateCreator } from 'zustand';

export type ViewMode =
  | { kind: 'EUROPE' }
  | { kind: 'COUNTRY'; countryId: string }
  | { kind: 'CITY'; countryId: string; cityId: string };

export interface ViewModeSlice {
  viewMode: ViewMode;
  selectCountry: (iso3: string) => void;
  selectCity: (cityId: string) => void;
  clearCountry: () => void;
  clearCity: () => void;
}

function normalizeIso3(id: string): string {
  return id.trim().toUpperCase();
}

export const createViewModeSlice: StateCreator<ViewModeSlice, [], [], ViewModeSlice> = (set) => ({
  viewMode: { kind: 'EUROPE' },

  selectCountry: (iso3) => {
    const normalized = normalizeIso3(iso3);
    if (!/^[A-Z]{3}$/.test(normalized)) {
      console.warn(`selectCountry: ignored invalid ISO-3 "${iso3}"`);
      return;
    }
    set({ viewMode: { kind: 'COUNTRY', countryId: normalized } });
  },

  selectCity: (cityId) => {
    set((prev) => {
      const current = prev.viewMode;
      if (current.kind === 'EUROPE') {
        console.warn('selectCity: ignored — not in COUNTRY/CITY mode');
        return prev;
      }
      // Invariant: CITY.countryId === COUNTRY.countryId
      return {
        viewMode: {
          kind: 'CITY',
          countryId: current.countryId,
          cityId,
        },
      };
    });
  },

  clearCountry: () => {
    set({ viewMode: { kind: 'EUROPE' } });
  },

  clearCity: () => {
    set((prev) => {
      const current = prev.viewMode;
      if (current.kind !== 'CITY') return prev;
      return {
        viewMode: { kind: 'COUNTRY', countryId: current.countryId },
      };
    });
  },
});
