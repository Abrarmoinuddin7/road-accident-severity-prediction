import { Moon, ShieldAlert, Sun } from 'lucide-react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export function PublicLayout() {
  const { theme, toggleTheme } = useTheme();
  const { isAuthenticated } = useAuth();

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <header className="public-header">
        <Link to="/" className="row" style={{ color: 'var(--text)', fontWeight: 700, textDecoration: 'none' }}>
          <ShieldAlert size={22} color="var(--primary)" />
          <span>RoadSafe Hyderabad Pilot</span>
        </Link>
        <nav className="public-nav" aria-label="Primary">
          <NavLink to="/" end>Home</NavLink>
          <NavLink to="/about">About &amp; Limitations</NavLink>
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn btn-primary btn-sm">Dashboard</Link>
          ) : (
            <>
              <NavLink to="/login">Sign In</NavLink>
              <Link to="/register" className="btn btn-primary btn-sm">Register</Link>
            </>
          )}
          <button
            type="button"
            className="btn-icon"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
            title="Toggle theme"
          >
            {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
          </button>
        </nav>
      </header>
      <main className="public-main" style={{ flex: 1, width: '100%' }}>
        <Outlet />
      </main>
      <footer className="app-footer">
        Academic decision-support prototype. Severity model trained on UK DfT STATS19 2022 (Great Britain, OGL v3.0) — NOT validated for India or Hyderabad. Static hospital metadata only; call <strong>108 / 112</strong> in a real emergency.
      </footer>
    </div>
  );
}
