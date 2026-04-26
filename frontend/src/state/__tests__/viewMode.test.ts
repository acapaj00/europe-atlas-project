import { describe, expect, it, beforeEach } from 'vitest';
import { create } from 'zustand';
import { createViewModeSlice, type ViewModeSlice } from '../viewMode';

function buildStore() {
  return create<ViewModeSlice>()((...args) => createViewModeSlice(...args));
}

describe('viewMode slice', () => {
  let store: ReturnType<typeof buildStore>;

  beforeEach(() => {
    store = buildStore();
  });

  it('starts in EUROPE mode', () => {
    expect(store.getState().viewMode).toEqual({ kind: 'EUROPE' });
  });

  it('transitions EUROPE -> COUNTRY on selectCountry', () => {
    store.getState().selectCountry('fra');
    expect(store.getState().viewMode).toEqual({
      kind: 'COUNTRY',
      countryId: 'FRA',
    });
  });

  it('transitions COUNTRY -> CITY on selectCity, preserving countryId', () => {
    store.getState().selectCountry('FRA');
    store.getState().selectCity('fra-paris');
    const state = store.getState().viewMode;
    expect(state).toEqual({
      kind: 'CITY',
      countryId: 'FRA',
      cityId: 'fra-paris',
    });
  });

  it('rejects selectCity from EUROPE without changing state', () => {
    store.getState().selectCity('fra-paris');
    expect(store.getState().viewMode).toEqual({ kind: 'EUROPE' });
  });

  it('clearCity returns to COUNTRY with the same countryId', () => {
    store.getState().selectCountry('DEU');
    store.getState().selectCity('deu-berlin');
    store.getState().clearCity();
    expect(store.getState().viewMode).toEqual({
      kind: 'COUNTRY',
      countryId: 'DEU',
    });
  });

  it('clearCountry resets to EUROPE from any deeper mode', () => {
    store.getState().selectCountry('ESP');
    store.getState().clearCountry();
    expect(store.getState().viewMode).toEqual({ kind: 'EUROPE' });

    store.getState().selectCountry('ITA');
    store.getState().selectCity('ita-rome');
    store.getState().clearCountry();
    expect(store.getState().viewMode).toEqual({ kind: 'EUROPE' });
  });

  it('rejects invalid ISO-3 input on selectCountry', () => {
    store.getState().selectCountry('xx');
    expect(store.getState().viewMode).toEqual({ kind: 'EUROPE' });
  });

  it('preserves the CITY.countryId === COUNTRY.countryId invariant', () => {
    store.getState().selectCountry('FRA');
    store.getState().selectCity('fra-paris');
    const state = store.getState().viewMode;
    if (state.kind !== 'CITY') throw new Error('expected CITY mode');
    expect(state.countryId).toBe('FRA');
  });
});
