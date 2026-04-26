import type { ChangeEvent } from 'react';

export interface SliderProps {
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (next: number) => void;
  disabled?: boolean;
  ariaLabel: string;
  id?: string;
}

export function Slider({
  value,
  min,
  max,
  step,
  onChange,
  disabled,
  ariaLabel,
  id,
}: SliderProps): JSX.Element {
  const handleChange = (e: ChangeEvent<HTMLInputElement>): void => {
    const next = Number(e.target.value);
    if (Number.isFinite(next)) onChange(next);
  };
  return (
    <input
      id={id}
      type="range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={handleChange}
      disabled={disabled}
      aria-label={ariaLabel}
    />
  );
}
