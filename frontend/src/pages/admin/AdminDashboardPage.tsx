import { FileDown, Plus } from 'lucide-react';
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { PlotlyChart } from '../../components/PlotlyChart';
import {
  ConfirmDialog,
  EmptyState,
  ErrorAlert,
  FlagBadge,
  InfoBanner,
  LoadingState,
  SuccessBanner,
} from '../../components/States';
import { adminApi, analyticsApi, hospitalApi, reportApi } from '../../services/api';
import type {
  AdminOverview,
  AuditLogResponse,
  DatasetResponse,
  HospitalResponse,
  ModelRunResponse,
  NormalizedApiError,
  UserResponse,
} from '../../types/api';
import { formatDateTime, triggerBlobDownload } from '../../utils/constants';

type AdminTab = 'overview' | 'users' | 'datasets' | 'models' | 'hospitals' | 'audit';

interface ConfirmState {
  title: string;
  message: string;
  confirmLabel: string;
  danger: boolean;
  action: () => Promise<void>;
}

export function AdminDashboardPage() {
  const [tab, setTab] = useState<AdminTab>('overview');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<NormalizedApiError | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [confirmState, setConfirmState] = useState<ConfirmState | null>(null);
  const [confirmBusy, setConfirmBusy] = useState(false);

  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<UserResponse[]>([]);
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [models, setModels] = useState<ModelRunResponse[]>([]);
  const [hospitals, setHospitals] = useState<HospitalResponse[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogResponse[]>([]);
  const [auditPage, setAuditPage] = useState(1);
  const [auditTotalPages, setAuditTotalPages] = useState(1);
  const [auditActionFilter, setAuditActionFilter] = useState('');

  const [showDatasetModal, setShowDatasetModal] = useState(false);
  const [dsForm, setDsForm] = useState({
    name: '',
    description: '',
    source_region: 'Great Britain (UK STATS19)',
    original_filename: '',
    stored_file_path: '',
    file_size_bytes: 0,
    row_count: '',
    column_count: '',
  });

  const [showHospitalModal, setShowHospitalModal] = useState(false);
  const [hospForm, setHospForm] = useState({
    hospital_slug: '',
    name: '',
    hospital_type: 'Private',
    address: '',
    locality: '',
    latitude: '17.4065',
    longitude: '78.4772',
    phone: '',
    has_emergency_flag: 'unknown',
    has_trauma_flag: 'unknown',
    data_source: 'Admin manual entry',
  });

  const loadTab = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (tab === 'overview') {
        setOverview(await analyticsApi.adminOverview());
      } else if (tab === 'users') {
        setUsers((await adminApi.listUsers({ page: 1, page_size: 50 })).items);
      } else if (tab === 'datasets') {
        setDatasets((await adminApi.listDatasets({ page: 1, page_size: 50 })).items);
      } else if (tab === 'models') {
        setModels((await adminApi.listModels({ page: 1, page_size: 50 })).items);
      } else if (tab === 'hospitals') {
        setHospitals((await hospitalApi.list({ page: 1, page_size: 100 })).items);
      } else if (tab === 'audit') {
        const res = await adminApi.listAuditLogs({
          page: auditPage,
          page_size: 20,
          action_type: auditActionFilter.trim() || undefined,
        });
        setAuditLogs(res.items);
        setAuditTotalPages(Math.max(1, res.total_pages));
      }
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setLoading(false);
    }
  }, [tab, auditPage, auditActionFilter]);

  useEffect(() => {
    void loadTab();
  }, [loadTab]);

  const executeConfirm = async () => {
    if (!confirmState) return;
    setConfirmBusy(true);
    setError(null);
    setSuccess(null);
    try {
      await confirmState.action();
      setConfirmState(null);
      await loadTab();
    } catch (err) {
      setError(err as NormalizedApiError);
      setConfirmState(null);
    } finally {
      setConfirmBusy(false);
    }
  };

  const handleCreateDataset = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await adminApi.createDataset({
        name: dsForm.name.trim(),
        description: dsForm.description.trim() || null,
        source_region: dsForm.source_region.trim() || null,
        original_filename: dsForm.original_filename.trim(),
        stored_file_path: dsForm.stored_file_path.trim(),
        file_size_bytes: Number(dsForm.file_size_bytes),
        row_count: dsForm.row_count ? Number(dsForm.row_count) : null,
        column_count: dsForm.column_count ? Number(dsForm.column_count) : null,
      });
      setShowDatasetModal(false);
      setSuccess('Dataset metadata registered.');
      await loadTab();
    } catch (err) {
      setError(err as NormalizedApiError);
    }
  };

  const parseTriFlag = (val: string): boolean | null => {
    if (val === 'true') return true;
    if (val === 'false') return false;
    return null;
  };

  const handleCreateHospital = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await adminApi.createHospital({
        hospital_slug: hospForm.hospital_slug.trim(),
        name: hospForm.name.trim(),
        hospital_type: hospForm.hospital_type || null,
        address: hospForm.address.trim() || null,
        locality: hospForm.locality.trim() || null,
        latitude: Number(hospForm.latitude),
        longitude: Number(hospForm.longitude),
        phone: hospForm.phone.trim() || null,
        has_emergency_flag: parseTriFlag(hospForm.has_emergency_flag),
        has_trauma_flag: parseTriFlag(hospForm.has_trauma_flag),
        data_source: hospForm.data_source.trim(),
      });
      setShowHospitalModal(false);
      setSuccess('Hospital record added.');
      await loadTab();
    } catch (err) {
      setError(err as NormalizedApiError);
    }
  };

  const handleExportModelComparison = async (format: 'csv' | 'pdf') => {
    setError(null);
    setSuccess(null);
    try {
      const blob =
        format === 'csv'
          ? await reportApi.downloadModelComparisonCsv()
          : await reportApi.downloadModelComparisonPdf();
      triggerBlobDownload(blob, `model_comparison.${format}`);
      setSuccess(`Model comparison ${format.toUpperCase()} downloaded.`);
    } catch (err) {
      setError(err as NormalizedApiError);
    }
  };

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Administration Panel</h1>
          <p className="page-subtitle">
            Role-restricted governance tools for users, datasets, ML model runs, hospitals, and audit logs.
          </p>
        </div>
      </div>

      <InfoBanner variant="info">
        All administrative actions are enforced server-side by FastAPI (never relying on frontend hiding or Supabase RLS alone) and recorded in <code>audit_logs</code>.
      </InfoBanner>

      <div className="tabs" role="tablist" aria-label="Admin sections">
        {(
          [
            ['overview', 'Overview'],
            ['users', 'Users'],
            ['datasets', 'Datasets'],
            ['models', 'Model Runs'],
            ['hospitals', 'Hospitals'],
            ['audit', 'Audit Logs'],
          ] as [AdminTab, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={tab === key}
            className={`tab-btn ${tab === key ? 'active' : ''}`}
            onClick={() => {
              setTab(key);
              setSuccess(null);
              setError(null);
            }}
          >
            {label}
          </button>
        ))}
      </div>

      <ErrorAlert error={error} />
      <SuccessBanner message={success} />

      {loading ? (
        <LoadingState message={`Loading ${tab}…`} />
      ) : tab === 'overview' && overview ? (
        <div className="stack">
          <div className="grid grid-4">
            <div className="stat-card">
              <div className="stat-label">Users (Active / Total)</div>
              <div className="stat-value">
                {overview.users_active} / {overview.users_total}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Active Hospitals</div>
              <div className="stat-value">{overview.hospitals_active}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Datasets / Models</div>
              <div className="stat-value">
                {overview.datasets_total} / {overview.model_runs_total}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Predictions / Reports</div>
              <div className="stat-value">
                {overview.predictions_total} / {overview.reports_total}
              </div>
            </div>
          </div>

          <section className="card">
            <h3>Platform Entity Counts (Live DB)</h3>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: ['Active Users', 'Active Hospitals', 'Datasets', 'Model Runs', 'Predictions', 'Reports'],
                  y: [
                    overview.users_active,
                    overview.hospitals_active,
                    overview.datasets_total,
                    overview.model_runs_total,
                    overview.predictions_total,
                    overview.reports_total,
                  ],
                  marker: { color: '#1d4ed8' },
                },
              ]}
              layout={{
                yaxis: { title: { text: 'Count' }, dtick: 5 },
              }}
              height={300}
            />
          </section>
        </div>
      ) : tab === 'users' ? (
        <section className="card">
          {users.length === 0 ? (
            <EmptyState title="No users found" description="No user accounts returned by the backend." />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>{u.full_name}</td>
                      <td>{u.email}</td>
                      <td>
                        <span className={`badge ${u.role === 'admin' ? 'badge-primary' : 'badge-muted'}`}>
                          {u.role}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${u.is_active ? 'badge-success' : 'badge-danger'}`}>
                          {u.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td>{formatDateTime(u.created_at)}</td>
                      <td>
                        <div className="row" style={{ gap: '0.35rem' }}>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() =>
                              setConfirmState({
                                title: u.is_active ? 'Deactivate User' : 'Reactivate User',
                                message: `${u.is_active ? 'Deactivate' : 'Reactivate'} account for ${u.email}?`,
                                confirmLabel: u.is_active ? 'Deactivate' : 'Reactivate',
                                danger: u.is_active,
                                action: async () => {
                                  await adminApi.updateUser(u.id, { is_active: !u.is_active });
                                  setSuccess(`User ${u.email} updated.`);
                                },
                              })
                            }
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() =>
                              setConfirmState({
                                title: 'Change User Role',
                                message: `Change role for ${u.email} from ${u.role} to ${u.role === 'admin' ? 'user' : 'admin'}?`,
                                confirmLabel: 'Change Role',
                                danger: false,
                                action: async () => {
                                  await adminApi.updateUser(u.id, {
                                    role: u.role === 'admin' ? 'user' : 'admin',
                                  });
                                  setSuccess(`Role updated for ${u.email}.`);
                                },
                              })
                            }
                          >
                            Make {u.role === 'admin' ? 'User' : 'Admin'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : tab === 'datasets' ? (
        <section className="card">
          <div className="card-header">
            <h3 style={{ margin: 0 }}>Registered Datasets ({datasets.length})</h3>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowDatasetModal(true)}>
              <Plus size={14} /> Register Dataset
            </button>
          </div>
          {datasets.length === 0 ? (
            <EmptyState
              title="No datasets registered in Supabase"
              description="No dataset rows exist yet. Phase 4 UK STATS19 training artifacts remain local until explicitly registered."
            />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Region</th>
                    <th>Rows × Cols</th>
                    <th>Status</th>
                    <th>Active</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {datasets.map((d) => (
                    <tr key={d.id}>
                      <td><strong>{d.name}</strong><div className="text-sm text-muted">{d.original_filename}</div></td>
                      <td>{d.source_region ?? '—'}</td>
                      <td>{d.row_count ?? '—'} × {d.column_count ?? '—'}</td>
                      <td><span className="badge badge-muted">{d.status}</span></td>
                      <td>
                        <span className={`badge ${d.is_active ? 'badge-success' : 'badge-muted'}`}>
                          {d.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td>
                        <div className="row" style={{ gap: '0.35rem' }}>
                          {!d.is_active && (
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() =>
                                setConfirmState({
                                  title: 'Activate Dataset',
                                  message: `Set "${d.name}" as the active dataset?`,
                                  confirmLabel: 'Activate',
                                  danger: false,
                                  action: async () => {
                                    await adminApi.activateDataset(d.id);
                                    setSuccess(`Dataset "${d.name}" activated.`);
                                  },
                                })
                              }
                            >
                              Activate
                            </button>
                          )}
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() =>
                              setConfirmState({
                                title: 'Archive Dataset',
                                message: `Archive dataset "${d.name}"?`,
                                confirmLabel: 'Archive',
                                danger: true,
                                action: async () => {
                                  await adminApi.archiveDataset(d.id);
                                  setSuccess(`Dataset "${d.name}" archived.`);
                                },
                              })
                            }
                          >
                            Archive
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : tab === 'models' ? (
        <section className="card">
          <div className="card-header">
            <h3 style={{ margin: 0 }}>Model Runs ({models.length})</h3>
            <div className="row">
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleExportModelComparison('csv')}
              >
                <FileDown size={14} /> Comparison CSV
              </button>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleExportModelComparison('pdf')}
              >
                <FileDown size={14} /> Comparison PDF
              </button>
            </div>
          </div>
          {models.length === 0 ? (
            <EmptyState
              title="No model runs registered in Supabase"
              description="Phase 4 artifacts are stored locally under storage/models/v1/ and have not been activated in Supabase yet, so /predictions returns 503 MODEL_NOT_READY."
            />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Version</th>
                    <th>Status</th>
                    <th>Active</th>
                    <th>Metrics</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {models.map((m) => (
                    <tr key={m.id}>
                      <td><strong>{m.model_name}</strong><div className="text-sm text-muted">{m.model_family}</div></td>
                      <td><code>{m.version_label}</code></td>
                      <td><span className="badge badge-info">{m.status}</span></td>
                      <td>
                        <span className={`badge ${m.is_active_model ? 'badge-success' : 'badge-muted'}`}>
                          {m.is_active_model ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="text-sm">
                        {m.evaluation_metrics ? JSON.stringify(m.evaluation_metrics).slice(0, 70) : '—'}
                      </td>
                      <td>
                        {m.status === 'completed' && !m.is_active_model && (
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() =>
                              setConfirmState({
                                title: 'Activate Model Run',
                                message: `Activate "${m.model_name}" (${m.version_label}) for live /predictions inference?`,
                                confirmLabel: 'Activate Model',
                                danger: false,
                                action: async () => {
                                  await adminApi.activateModel(m.id);
                                  setSuccess(`Model "${m.model_name}" activated.`);
                                },
                              })
                            }
                          >
                            Activate
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : tab === 'hospitals' ? (
        <section className="card">
          <div className="card-header">
            <h3 style={{ margin: 0 }}>Managed Hospitals ({hospitals.length})</h3>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowHospitalModal(true)}>
              <Plus size={14} /> Add Hospital
            </button>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name / Slug</th>
                  <th>Type</th>
                  <th>Locality</th>
                  <th>Flags</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {hospitals.map((h) => (
                  <tr key={h.id}>
                    <td>
                      <strong>{h.name}</strong>
                      <div className="text-sm text-muted"><code>{h.hospital_slug}</code></div>
                    </td>
                    <td>{h.hospital_type ?? '—'}</td>
                    <td>{h.locality ?? '—'}</td>
                    <td>
                      <div className="row" style={{ gap: '0.25rem' }}>
                        <FlagBadge label="ER" value={h.has_emergency_flag} />
                        <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                      </div>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() =>
                          setConfirmState({
                            title: 'Archive Hospital',
                            message: `Archive "${h.name}"? It will no longer appear in active recommendations.`,
                            confirmLabel: 'Archive',
                            danger: true,
                            action: async () => {
                              await adminApi.archiveHospital(h.id);
                              setSuccess(`Hospital "${h.name}" archived.`);
                            },
                          })
                        }
                      >
                        Archive
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        <section className="card">
          <div className="card-header">
            <h3 style={{ margin: 0 }}>Audit Logs</h3>
            <input
              type="search"
              aria-label="Filter by action type"
              placeholder="Filter action_type…"
              style={{ width: 220 }}
              value={auditActionFilter}
              onChange={(e) => {
                setAuditActionFilter(e.target.value);
                setAuditPage(1);
              }}
            />
          </div>
          {auditLogs.length === 0 ? (
            <EmptyState title="No audit logs found" description="No matching entries in audit_logs." />
          ) : (
            <>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>Action</th>
                      <th>Target Entity</th>
                      <th>Actor</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td>{formatDateTime(log.created_at)}</td>
                        <td><code>{log.action_type}</code></td>
                        <td>{log.target_entity}</td>
                        <td>{log.actor_user_id ? <code>{log.actor_user_id.slice(0, 8)}</code> : '—'}</td>
                        <td className="text-sm text-muted">
                          {log.details ? JSON.stringify(log.details) : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pagination">
                <span>Page {auditPage} of {auditTotalPages}</span>
                <div className="row">
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={auditPage <= 1}
                    onClick={() => setAuditPage((p) => p - 1)}
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={auditPage >= auditTotalPages}
                    onClick={() => setAuditPage((p) => p + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </section>
      )}

      {showDatasetModal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="ds-modal-title">
          <div className="modal-card">
            <h3 id="ds-modal-title">Register Dataset Metadata</h3>
            <form onSubmit={handleCreateDataset} className="stack">
              <div className="form-field">
                <label htmlFor="ds-name">Name</label>
                <input id="ds-name" required value={dsForm.name} onChange={(e) => setDsForm({ ...dsForm, name: e.target.value })} />
              </div>
              <div className="form-field">
                <label htmlFor="ds-desc">Description</label>
                <textarea id="ds-desc" rows={2} value={dsForm.description} onChange={(e) => setDsForm({ ...dsForm, description: e.target.value })} />
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="ds-file">Original Filename</label>
                  <input id="ds-file" required value={dsForm.original_filename} onChange={(e) => setDsForm({ ...dsForm, original_filename: e.target.value })} />
                </div>
                <div className="form-field">
                  <label htmlFor="ds-path">Stored File Path</label>
                  <input id="ds-path" required value={dsForm.stored_file_path} onChange={(e) => setDsForm({ ...dsForm, stored_file_path: e.target.value })} />
                </div>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="ds-bytes">File Size (bytes)</label>
                  <input id="ds-bytes" type="number" min={1} required value={dsForm.file_size_bytes} onChange={(e) => setDsForm({ ...dsForm, file_size_bytes: Number(e.target.value) })} />
                </div>
                <div className="form-field">
                  <label htmlFor="ds-region">Source Region</label>
                  <input id="ds-region" value={dsForm.source_region} onChange={(e) => setDsForm({ ...dsForm, source_region: e.target.value })} />
                </div>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-outline" onClick={() => setShowDatasetModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Register</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showHospitalModal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="hosp-modal-title">
          <div className="modal-card">
            <h3 id="hosp-modal-title">Add Hospital</h3>
            <form onSubmit={handleCreateHospital} className="stack">
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="nh-slug">Slug (unique, lowercase + hyphens)</label>
                  <input
                    id="nh-slug"
                    required
                    minLength={2}
                    maxLength={100}
                    pattern="^[a-z0-9-]+$"
                    placeholder="e.g., example-hospital-hyderabad"
                    value={hospForm.hospital_slug}
                    onChange={(e) => setHospForm({ ...hospForm, hospital_slug: e.target.value })}
                  />
                  <span className="form-hint">Only lowercase letters, numbers, and hyphens (a-z, 0-9, -).</span>
                </div>
                <div className="form-field">
                  <label htmlFor="nh-name">Hospital Name</label>
                  <input id="nh-name" required value={hospForm.name} onChange={(e) => setHospForm({ ...hospForm, name: e.target.value })} />
                </div>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="nh-type">Type</label>
                  <select id="nh-type" value={hospForm.hospital_type} onChange={(e) => setHospForm({ ...hospForm, hospital_type: e.target.value })}>
                    <option value="Government">Government</option>
                    <option value="Private">Private</option>
                  </select>
                </div>
                <div className="form-field">
                  <label htmlFor="nh-locality">Locality</label>
                  <input id="nh-locality" value={hospForm.locality} onChange={(e) => setHospForm({ ...hospForm, locality: e.target.value })} />
                </div>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="nh-lat">Latitude</label>
                  <input id="nh-lat" type="number" step="0.000001" required value={hospForm.latitude} onChange={(e) => setHospForm({ ...hospForm, latitude: e.target.value })} />
                </div>
                <div className="form-field">
                  <label htmlFor="nh-lng">Longitude</label>
                  <input id="nh-lng" type="number" step="0.000001" required value={hospForm.longitude} onChange={(e) => setHospForm({ ...hospForm, longitude: e.target.value })} />
                </div>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="nh-er">Emergency Flag</label>
                  <select id="nh-er" value={hospForm.has_emergency_flag} onChange={(e) => setHospForm({ ...hospForm, has_emergency_flag: e.target.value })}>
                    <option value="unknown">Unknown (NULL)</option>
                    <option value="true">Verified (true)</option>
                    <option value="false">Unavailable (false)</option>
                  </select>
                </div>
                <div className="form-field">
                  <label htmlFor="nh-trauma">Trauma Flag</label>
                  <select id="nh-trauma" value={hospForm.has_trauma_flag} onChange={(e) => setHospForm({ ...hospForm, has_trauma_flag: e.target.value })}>
                    <option value="unknown">Unknown (NULL)</option>
                    <option value="true">Verified (true)</option>
                    <option value="false">Unavailable (false)</option>
                  </select>
                </div>
              </div>
              <div className="form-field">
                <label htmlFor="nh-source">Data Source (required)</label>
                <input id="nh-source" required value={hospForm.data_source} onChange={(e) => setHospForm({ ...hospForm, data_source: e.target.value })} />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-outline" onClick={() => setShowHospitalModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Hospital</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(confirmState)}
        title={confirmState?.title ?? ''}
        message={confirmState?.message ?? ''}
        confirmLabel={confirmState?.confirmLabel}
        danger={confirmState?.danger}
        busy={confirmBusy}
        onConfirm={executeConfirm}
        onCancel={() => setConfirmState(null)}
      />
    </div>
  );
}
