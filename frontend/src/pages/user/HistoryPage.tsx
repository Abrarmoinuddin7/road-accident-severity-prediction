import { Eye, FileDown, Trash2 } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ConfirmDialog,
  EmptyState,
  ErrorAlert,
  FlagBadge,
  InfoBanner,
  LoadingState,
  SeverityBadge,
  SuccessBanner,
} from '../../components/States';
import { predictionApi, reportApi } from '../../services/api';
import type { NormalizedApiError, PaginatedResponse, PredictionResponse } from '../../types/api';
import { formatDateTime, HOSPITAL_DISCLAIMER, MODEL_DISCLAIMER, triggerBlobDownload } from '../../utils/constants';

export function HistoryPage() {
  const [data, setData] = useState<PaginatedResponse<PredictionResponse> | null>(null);
  const [page, setPage] = useState(1);
  const [severityFilter, setSeverityFilter] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<NormalizedApiError | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [selected, setSelected] = useState<PredictionResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<PredictionResponse | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const openDetail = async (item: PredictionResponse) => {
    setSelected(item);
    setDetailLoading(true);
    setError(null);
    try {
      // GET /predictions list omits linked hospitals; fetch full detail record.
      const full = await predictionApi.detail(item.id);
      setSelected(full);
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setDetailLoading(false);
    }
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await predictionApi.list({
        page,
        page_size: 10,
        severity: severityFilter || undefined,
      });
      setData(res);
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setLoading(false);
    }
  }, [page, severityFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError(null);
    setSuccess(null);
    try {
      await predictionApi.remove(deleteTarget.id);
      setSuccess('Prediction deleted permanently. Existing linked reports retain null prediction reference per OD-05.');
      setDeleteTarget(null);
      if (selected?.id === deleteTarget.id) setSelected(null);
      await load();
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setDeleting(false);
    }
  };

  const handleDownloadPdf = async (prediction: PredictionResponse) => {
    setDownloadingId(prediction.id);
    setError(null);
    try {
      const blob = await reportApi.downloadPredictionPdf(prediction.id);
      triggerBlobDownload(blob, `prediction_${prediction.id.slice(0, 8)}.pdf`);
      setSuccess('PDF report downloaded.');
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Prediction History</h1>
          <p className="page-subtitle">
            View, export as PDF, or permanently delete your own prediction records (OD-05).
          </p>
        </div>
        <select
          aria-label="Filter by severity"
          style={{ width: 180 }}
          value={severityFilter}
          onChange={(e) => {
            setSeverityFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All severities</option>
          <option value="Fatal">Fatal</option>
          <option value="Serious">Serious</option>
          <option value="Slight">Slight</option>
        </select>
      </div>

      <InfoBanner variant="warning">{MODEL_DISCLAIMER}</InfoBanner>
      <ErrorAlert error={error} />
      <SuccessBanner message={success} />

      <section className="card">
        {loading ? (
          <LoadingState message="Loading prediction history…" />
        ) : !data || data.items.length === 0 ? (
          <EmptyState
            title="No predictions found"
            description="Predictions you create will appear here with hospital recommendations and PDF export."
            action={
              <Link to="/predict" className="btn btn-primary btn-sm">
                Make a Prediction
              </Link>
            }
          />
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Created</th>
                    <th>Severity</th>
                    <th>Location</th>
                    <th>Model Run</th>
                    <th>Pilot Bounds</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((p) => (
                    <tr key={p.id}>
                      <td>{formatDateTime(p.created_at)}</td>
                      <td><SeverityBadge severity={p.predicted_severity} /></td>
                      <td>{p.location_label ?? `${p.latitude.toFixed(4)}, ${p.longitude.toFixed(4)}`}</td>
                      <td><code>{p.model_run_id.slice(0, 8)}</code></td>
                      <td>
                        <span className={`badge ${p.within_pilot_bounds ? 'badge-success' : 'badge-warning'}`}>
                          {p.within_pilot_bounds ? 'Inside OD-08' : 'Outside OD-08'}
                        </span>
                      </td>
                      <td>
                        <div className="row" style={{ gap: '0.35rem' }}>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => openDetail(p)}
                          >
                            <Eye size={14} /> Details
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            disabled={downloadingId === p.id}
                            onClick={() => handleDownloadPdf(p)}
                          >
                            <FileDown size={14} /> PDF
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => setDeleteTarget(p)}
                          >
                            <Trash2 size={14} /> Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="pagination">
              <span>
                Page {data.page} of {Math.max(1, data.total_pages)} ({data.total} total)
              </span>
              <div className="row">
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      {selected && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="pred-detail-title">
          <div className="modal-card">
            <div className="card-header">
              <div className="row">
                <h3 id="pred-detail-title" style={{ margin: 0 }}>Prediction Details</h3>
                <SeverityBadge severity={selected.predicted_severity} />
              </div>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setSelected(null)}>
                Close
              </button>
            </div>
            <p className="text-sm text-muted">
              <strong>ID:</strong> <code>{selected.id}</code> · <strong>Model Run:</strong> <code>{selected.model_run_id}</code>
            </p>
            <p className="text-sm">
              <strong>Created:</strong> {formatDateTime(selected.created_at)}
            </p>
            <p className="text-sm">
              <strong>Location:</strong> {selected.location_label ?? 'Custom pin'} ({selected.latitude.toFixed(5)}, {selected.longitude.toFixed(5)}) —{' '}
              {selected.within_pilot_bounds ? 'Inside OD-08' : 'Outside OD-08'}
            </p>
            {selected.explanation_summary && (
              <p className="text-sm"><strong>Explanation:</strong> {selected.explanation_summary}</p>
            )}
            <h4 className="mt-2">Input Features</h4>
            <pre
              className="text-sm"
              style={{
                background: 'var(--bg-muted)',
                padding: '0.75rem',
                borderRadius: 6,
                overflowX: 'auto',
                margin: 0,
              }}
            >
              {JSON.stringify(selected.input_features, null, 2)}
            </pre>
            <h4 className="mt-2">Matched Hospitals {detailLoading ? '' : `(${selected.recommended_hospitals.length})`}</h4>
            <InfoBanner variant="info">{HOSPITAL_DISCLAIMER}</InfoBanner>
            {detailLoading ? (
              <LoadingState message="Loading linked hospital recommendations…" />
            ) : selected.recommended_hospitals.length === 0 ? (
              <p className="text-sm text-muted">No linked hospital recommendations stored for this prediction.</p>
            ) : (
              <div className="stack">
                {selected.recommended_hospitals.map((h) => (
                  <div key={h.hospital_id} className="hospital-item">
                    <div className="row" style={{ justifyContent: 'space-between' }}>
                      <strong>#{h.rank_order} · {h.name}</strong>
                      <span className="badge badge-primary">{h.distance_km.toFixed(2)} km</span>
                    </div>
                    <div className="row mt-1">
                      <FlagBadge label="ER" value={h.has_emergency_flag} />
                      <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                    </div>
                  </div>
                ))}
              </div>
            )}
            <div className="modal-actions">
              <button type="button" className="btn btn-outline" onClick={() => handleDownloadPdf(selected)}>
                <FileDown size={14} /> Download PDF
              </button>
              <button type="button" className="btn btn-primary" onClick={() => setSelected(null)}>
                Done
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Prediction Record"
        message="This will permanently delete this prediction and its linked hospital recommendations (OD-05). Existing reports remain in the audit trail without this prediction reference. Continue?"
        confirmLabel="Delete Permanently"
        busy={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
