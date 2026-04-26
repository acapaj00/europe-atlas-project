import { useStore } from '../../state/store';
import { LayerToggleRow } from './LayerToggleRow';
import type { LayerGroup, LayerToggle, LayerToggleId } from '../../types/layers';

const GROUP_ORDER: LayerGroup[] = [
  'Geography',
  'Cities',
  'Terrain',
  'Hydrology',
  'Vegetation',
  'Agriculture',
];

export interface LayerTogglePanelProps {
  className?: string;
}

export function LayerTogglePanel({ className }: LayerTogglePanelProps): JSX.Element {
  const toggles = useStore((s) => s.toggles);
  const setEnabled = useStore((s) => s.setEnabled);
  const setOpacity = useStore((s) => s.setOpacity);

  const grouped = groupToggles(toggles);

  return (
    <aside className={['layer-panel', className].filter(Boolean).join(' ')}>
      <h2 className="layer-panel__title">Layers</h2>
      {GROUP_ORDER.map((group) => {
        const items = grouped.get(group);
        if (items === undefined || items.length === 0) return null;
        return (
          <div key={group} className="layer-panel__group">
            <h3 className="layer-panel__group-label">{group}</h3>
            {items.map((toggle) => (
              <LayerToggleRow
                key={toggle.id}
                toggle={toggle}
                onEnabledChange={setEnabled}
                onOpacityChange={setOpacity}
              />
            ))}
          </div>
        );
      })}
    </aside>
  );
}

function groupToggles(toggles: Record<LayerToggleId, LayerToggle>): Map<LayerGroup, LayerToggle[]> {
  const map = new Map<LayerGroup, LayerToggle[]>();
  for (const toggle of Object.values(toggles)) {
    const list = map.get(toggle.group) ?? [];
    list.push(toggle);
    map.set(toggle.group, list);
  }
  return map;
}
