export interface SpinnerProps {
  label?: string;
  className?: string;
}

export function Spinner({ label, className }: SpinnerProps): JSX.Element {
  return (
    <span
      className={['spinner-wrap', className].filter(Boolean).join(' ')}
      role="status"
      aria-live="polite"
      aria-label={label ?? 'Loading'}
    >
      <span className="spinner" aria-hidden />
      {label !== undefined && <span className="spinner__label">{label}</span>}
    </span>
  );
}
