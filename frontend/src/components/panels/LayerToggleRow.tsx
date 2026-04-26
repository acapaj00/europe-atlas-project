import { Checkbox } from '../ui/Checkbox';
import { Slider } from '../ui/Slider';
import type { LayerToggle } from '../../types/layers';

export interface LayerToggleRowProps {
  toggle: LayerToggle;
  onEnabledChange: (id: LayerToggle['id'], enabled: boolean) => void;
  onOpacityChange: (id: LayerToggle['id'], opacity: number) => void;
}

export function LayerToggleRow({
  toggle,
  onEnabledChange,
  onOpacityChange,
}: LayerToggleRowProps): JSX.Element {
  const id = `layer-${toggle.id}`;
  return (
    <div className="layer-row" data-enabled={String(toggle.enabled)}>
      <div className="layer-row__head">
        <Checkbox
          id={id}
          checked={toggle.enabled}
          onChange={(next) => onEnabledChange(toggle.id, next)}
          label={<span className="layer-row__name">{toggle.displayName}</span>}
        />
      </div>
      <label className="layer-row__opacity" htmlFor={`${id}-opacity`}>
        <span aria-hidden>{Math.round(toggle.opacity * 100)}%</span>
        <Slider
          id={`${id}-opacity`}
          value={toggle.opacity}
          min={0}
          max={1}
          step={0.05}
          disabled={!toggle.enabled}
          onChange={(next) => onOpacityChange(toggle.id, next)}
          ariaLabel={`${toggle.displayName} opacity`}
        />
      </label>
    </div>
  );
}
