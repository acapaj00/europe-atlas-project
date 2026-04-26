/**
 * Selection slice: live bbox + zoom pushed by the BboxWatcher hook.
 *
 * Selected country/city ids are derived from the view-mode slice in
 * `store.ts`; we expose convenience accessors there.
 */
import type { StateCreator } from 'zustand';
import type { BBoxParam } from '../lib/bbox';

export interface SelectionSlice {
  bbox: BBoxParam | null;
  zoom: number | null;
  setBboxAndZoom: (bbox: BBoxParam, zoom: number) => void;
}

export const createSelectionSlice: StateCreator<SelectionSlice, [], [], SelectionSlice> = (
  set,
) => ({
  bbox: null,
  zoom: null,

  setBboxAndZoom: (bbox, zoom) => {
    set({ bbox, zoom });
  },
});
