import { FileDown } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState, ErrorAlert, InfoBanner, LoadingState, SuccessBanner } from '../../components/States';
import { reportApi } from '../../services/api';
import type { NormalizedApiError, PaginatedResponse, ReportResponse } from '../../types/api';
import { formatDateTime, triggerBlobDownload } from '../../utils/constants';

export function ReportsPage() {
  const [reports, setReports] = useState<PaginatedResponse<ReportResponse> | null>(null);
  const [page, setPage] = useState(1);
  const [csvSeverity, setCsvSeverity] = useState('');
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<NormalizedApiError | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await reportApi.list({ page, page_size: 10 });
      setReports(res);
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleExportCsv = async () => {
    setExporting(true);
    setError(null);
    setSuccess(null);
    try {
      const blob = await reportApi.downloadPredictionsCsv(csvSeverity || undefined);
      triggerBlobDownload(blob, csvSeverity ? `predictions_${csvSeverity.toLowerCase()}.csv` : 'predictions.csv');
      setSuccess('CSV export generated and downloaded. Audit list refreshed.');
      await load();
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Reports &amp; Exports</h1>
          <p className="page-subtitle">
            Backend-streamed CSV/PDF exports with formula-injection protection and persisted report audit records.
          </p>
        </div>
      </div>

      <ErrorAlert error={error} />
      <SuccessBanner message={success} />

      <section className="card">
        <div className="card-header">
          <h3 style={{ margin: 0 }}>Export Predictions CSV</h3>
        </div>
        <div className="row">
          <select
            aria-label="CSV severity filter"
            style={{ width: 200 }}
            value={csvSeverity}
            onChange={(e) => setCsvSeverity(e.target.value)}
          >
            <option value="">All severities</option>
            <option value="Fatal">Fatal</option>
            <option value="Serious">Serious</option>
            <option value="Slight">Slight</option>
          </select>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleExportCsv}
            disabled={exporting}
          >
            <FileDown size={16} /> {exporting ? 'Generating CSV…' : 'Download Predictions CSV'}
          </button>
        </div>
        <p className="text-sm text-muted mt-1" style={{ marginBottom: 0 }}>
          Individual prediction PDF reports can be downloaded from any item in{' '}
          <Link to="/history">Prediction History</Link>.
        </p>
      </section>

      <InfoBanner variant="info">
        Reports are generated dynamically in memory on request (no stale cached files left on disk) and logged here for auditability. If a linked prediction is later deleted (OD-05), its report audit row remains with <code>prediction_id = null</code>.
      </InfoBanner>

      <section className="card">
        <div className="card-header">
          <h3 style={{ margin: 0 }}>Report Generation History</h3>
        </div>
        {loading ? (
          <LoadingState message="Loading report audit log…" />
        ) : !reports || reports.items.length === 0 ? (
          <EmptyState
            title="No reports generated yet"
            description="Download a CSV export above or a PDF report from Prediction History to record it here."
          />
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Generated At</th>
                    <th>Report Type</th>
                    <th>Format</th>
                    <th>Prediction Ref</th>
                    <th>Filters</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.items.map((r) => (
                    <tr key={r.id}>
                      <td>{formatDateTime(r.created_at)}</td>
                      <td><code>{r.report_type}</code></td>
                      <td>
                        <span className="badge badge-info">{r.format.toUpperCase()}</span>
                      </td>
                      <td>{r.prediction_id ? <code>{r.prediction_id.slice(0, 8)}</code> : '—'}</td>
                      <td className="text-sm text-muted">
                        {r.filter_params ? JSON.stringify(r.filter_params) : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>
                Page {reports.page} of {Math.max(1, reports.total_pages)} ({reports.total} total)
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
                  disabled={page >= reports.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
