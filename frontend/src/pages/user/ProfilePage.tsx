import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { ConfirmDialog, ErrorAlert, SuccessBanner } from '../../components/States';
import { useAuth } from '../../context/AuthContext';
import { authApi } from '../../services/api';
import type { NormalizedApiError } from '../../types/api';
import { formatDateTime } from '../../utils/constants';

export function ProfilePage() {
  const { user, refreshUser, clearLocalSession } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileError, setProfileError] = useState<NormalizedApiError | null>(null);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwBusy, setPwBusy] = useState(false);
  const [pwError, setPwError] = useState<NormalizedApiError | string | null>(null);

  const [deactivateOpen, setDeactivateOpen] = useState(false);
  const [deactivating, setDeactivating] = useState(false);
  const [deactError, setDeactError] = useState<NormalizedApiError | null>(null);

  const handleUpdateProfile = async (e: FormEvent) => {
    e.preventDefault();
    setProfileError(null);
    setProfileMsg(null);
    setProfileBusy(true);
    try {
      await authApi.updateProfile({ full_name: fullName.trim() });
      await refreshUser();
      setProfileMsg('Profile updated successfully.');
    } catch (err) {
      setProfileError(err as NormalizedApiError);
    } finally {
      setProfileBusy(false);
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setPwError(null);
    if (newPassword.length < 12) {
      setPwError('New password must be at least 12 characters long.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwError('New password and confirmation do not match.');
      return;
    }
    setPwBusy(true);
    try {
      const res = await authApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      // Backend revokes the active JWT jti on password change — clear session cleanly.
      clearLocalSession();
      navigate('/login', {
        replace: true,
        state: { notice: res.message || 'Password updated. Please sign in with your new password.' },
      });
    } catch (err) {
      setPwError(err as NormalizedApiError);
    } finally {
      setPwBusy(false);
    }
  };

  const handleDeactivate = async () => {
    setDeactivating(true);
    setDeactError(null);
    try {
      await authApi.deactivate();
      clearLocalSession();
      navigate('/login');
    } catch (err) {
      setDeactError(err as NormalizedApiError);
      setDeactivateOpen(false);
    } finally {
      setDeactivating(false);
    }
  };

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Profile &amp; Security</h1>
          <p className="page-subtitle">Manage your account details, password, and active status.</p>
        </div>
      </div>

      <section className="card">
        <h3>Account Details</h3>
        <ErrorAlert error={profileError} />
        <SuccessBanner message={profileMsg} />
        <form onSubmit={handleUpdateProfile} className="stack" style={{ maxWidth: 520 }}>
          <div className="form-field">
            <label htmlFor="prof-name">Full Name</label>
            <input
              id="prof-name"
              type="text"
              required
              maxLength={120}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="prof-email">Email</label>
            <input id="prof-email" type="email" value={user?.email ?? ''} disabled />
          </div>
          <div className="row text-sm text-muted">
            <span>Role: <strong>{user?.role}</strong></span>
            <span>·</span>
            <span>Joined: {formatDateTime(user?.created_at)}</span>
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={profileBusy}>
              {profileBusy ? 'Saving…' : 'Save Changes'}
            </button>
          </div>
        </form>
      </section>

      <section className="card">
        <h3>Change Password</h3>
        <ErrorAlert error={pwError} />
        <form onSubmit={handleChangePassword} className="stack" style={{ maxWidth: 520 }}>
          <div className="form-field">
            <label htmlFor="pw-current">Current Password</label>
            <input
              id="pw-current"
              type="password"
              required
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="pw-new">New Password (min 12 characters)</label>
            <input
              id="pw-new"
              type="password"
              required
              minLength={12}
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="pw-confirm">Confirm New Password</label>
            <input
              id="pw-confirm"
              type="password"
              required
              minLength={12}
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={pwBusy}>
              {pwBusy ? 'Updating…' : 'Update Password'}
            </button>
          </div>
        </form>
      </section>

      <section className="card" style={{ borderColor: 'var(--danger)' }}>
        <h3 style={{ color: 'var(--danger)' }}>Deactivate Account</h3>
        <p className="text-sm text-muted">
          Deactivating your account sets <code>is_active = false</code> and signs you out immediately. You will not be able to log in again unless an administrator reactivates your account.
        </p>
        <ErrorAlert error={deactError} />
        <button
          type="button"
          className="btn btn-danger"
          onClick={() => setDeactivateOpen(true)}
        >
          Deactivate My Account
        </button>
      </section>

      <ConfirmDialog
        open={deactivateOpen}
        title="Confirm Account Deactivation"
        message="Are you sure you want to deactivate your account? Your active session will end immediately."
        confirmLabel="Deactivate Account"
        busy={deactivating}
        onConfirm={handleDeactivate}
        onCancel={() => setDeactivateOpen(false)}
      />
    </div>
  );
}
