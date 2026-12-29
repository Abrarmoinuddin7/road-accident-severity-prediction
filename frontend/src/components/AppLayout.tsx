import {
  Activity,
  BarChart3,
  FileText,
  History,
  Hospital,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Shield,
  ShieldAlert,
  Sun,
  User,
  X,
} from 'lucide-react';
import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export function AppLayout() {
  const { user, isAdmin, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const closeSidebar = () => setSidebarOpen(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${sidebarOpen ? 'open' : ''}`}
        onClick={closeSidebar}
        aria-hidden="true"
      />
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} aria-label="Workspace navigation">
        <div className="sidebar-brand">
          <ShieldAlert size={20} color="var(--primary)" />
          <span style={{ flex: 1 }}>RoadSafe Pilot</span>
          <button
            type="button"
            className="btn-icon mobile-menu-btn"
            onClick={closeSidebar}
            aria-label="Close navigation"
          >
            <X size={16} />
          </button>
        </div>
        <nav className="sidebar-nav">
          <div className="sidebar-section">Workspace</div>
          <NavLink to="/dashboard" className="nav-link" onClick={closeSidebar}>
            <LayoutDashboard size={17} /> Dashboard
          </NavLink>
          <NavLink to="/predict" className="nav-link" onClick={closeSidebar}>
            <Activity size={17} /> Predict Severity
          </NavLink>
          <NavLink to="/history" className="nav-link" onClick={closeSidebar}>
            <History size={17} /> History
          </NavLink>
          <NavLink to="/hospitals" className="nav-link" onClick={closeSidebar}>
            <Hospital size={17} /> Hospital Finder
          </NavLink>
          <NavLink to="/analytics" className="nav-link" onClick={closeSidebar}>
            <BarChart3 size={17} /> Analytics
          </NavLink>
          <NavLink to="/reports" className="nav-link" onClick={closeSidebar}>
            <FileText size={17} /> Reports
          </NavLink>

          <div className="sidebar-section">Account</div>
          <NavLink to="/profile" className="nav-link" onClick={closeSidebar}>
            <User size={17} /> Profile &amp; Security
          </NavLink>

          {isAdmin && (
            <>
              <div className="sidebar-section">Administration</div>
              <NavLink to="/admin" className="nav-link" onClick={closeSidebar}>
                <Shield size={17} /> Admin Panel
              </NavLink>
            </>
          )}
        </nav>
      </aside>

      <div className="app-body">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="btn-icon mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <span className="text-muted text-sm">
              Hyderabad Hospital Pilot · UK STATS19 2022 Model
            </span>
          </div>
          <div className="topbar-right">
            {user && (
              <>
                <span className="text-sm" style={{ fontWeight: 600 }}>{user.full_name}</span>
                <span className={`badge ${isAdmin ? 'badge-primary' : 'badge-muted'}`}>
                  {user.role}
                </span>
              </>
            )}
            <button
              type="button"
              className="btn-icon"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
            >
              {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
            </button>
            <button type="button" className="btn btn-outline btn-sm" onClick={handleLogout}>
              <LogOut size={15} /> Logout
            </button>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>

        <footer className="app-footer">
          Static hospital data only (no live bed/ICU/ambulance tracking). Approximate straight-line (Haversine) distances. Real emergency: call <strong>108 / 112</strong>.
        </footer>
      </div>
    </div>
  );
}
