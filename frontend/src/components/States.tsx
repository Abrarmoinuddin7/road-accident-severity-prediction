import { AlertCircle, CheckCircle2, Info, AlertTriangle } from 'lucide-react';
import type { ReactNode } from 'react';
import type { NormalizedApiError } from '../types/api';

export function LoadingState({ message = 'Loading…' }: { message?: string }) {
  return (
    <div className="state-box" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="state-box">
      <h3>{title}</h3>
      <p className="text-sm">{description}</p>
      {action}
    </div>
  );
}

export function ErrorAlert({ error }: { error: NormalizedApiError | string | null }) {
  if (!error) return null;
  const msg = typeof error === 'string' ? error : error.message;
  const details = typeof error === 'string' ? [] : error.details;
  return (
    <div className="alert alert-danger" role="alert">
      <AlertCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
      <div>
        <div>{msg}</div>
        {details.length > 0 && (
          <ul style={{ margin: '0.35rem 0 0', paddingLeft: '1.1rem' }}>
            {details.map((d, i) => (
              <li key={`${d.field}-${i}`}>
                <strong>{d.field}:</strong> {d.issue}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export function InfoBanner({ children, variant = 'info' }: { children: ReactNode; variant?: 'info' | 'warning' }) {
  const Icon = variant === 'warning' ? AlertTriangle : Info;
  return (
    <div className={`alert alert-${variant}`} role="note">
      <Icon size={18} style={{ flexShrink: 0, marginTop: 2 }} />
      <div>{children}</div>
    </div>
  );
}

export function SuccessBanner({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div className="alert alert-success" role="status">
      <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2 }} />
      <div>{message}</div>
    </div>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const cls =
    severity === 'Fatal'
      ? 'badge-danger'
      : severity === 'Serious'
        ? 'badge-warning'
        : 'badge-info';
  return <span className={`badge ${cls}`}>{severity}</span>;
}

export function FlagBadge({ label, value }: { label: string; value: boolean | null }) {
  if (value === true) return <span className="badge badge-success">{label}: Verified</span>;
  if (value === false) return <span className="badge badge-danger">{label}: Unavailable</span>;
  return <span className="badge badge-muted">{label}: Unknown</span>;
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel = 'Confirm',
  danger = true,
  busy = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
      <div className="modal-card" style={{ maxWidth: 440 }}>
        <h3 id="confirm-title">{title}</h3>
        <p className="text-muted">{message}</p>
        <div className="modal-actions">
          <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button
            type="button"
            className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`}
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? 'Processing…' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
