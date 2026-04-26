import { useDebouncedBbox } from '../../hooks/useDebouncedBbox';

export interface BboxWatcherProps {}

/**
 * Renders nothing. Sits inside <MapContainer> so it can use the map ref.
 */
export function BboxWatcher(_: BboxWatcherProps): null {
  useDebouncedBbox();
  return null;
}
