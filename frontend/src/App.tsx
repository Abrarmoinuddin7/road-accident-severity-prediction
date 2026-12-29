import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from './components/AppLayout';
import { ProtectedRoute } from './components/ProtectedRoute';
import { PublicLayout } from './components/PublicLayout';
import { LoadingState } from './components/States';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { AboutPage } from './pages/public/AboutPage';
import { LandingPage } from './pages/public/LandingPage';
import { LoginPage } from './pages/public/LoginPage';
import { RegisterPage } from './pages/public/RegisterPage';
import { DashboardPage } from './pages/user/DashboardPage';
import { HistoryPage } from './pages/user/HistoryPage';
import { ProfilePage } from './pages/user/ProfilePage';
import { ReportsPage } from './pages/user/ReportsPage';

const PredictPage = lazy(() =>
  import('./pages/user/PredictPage').then((m) => ({ default: m.PredictPage })),
);
const HospitalsPage = lazy(() =>
  import('./pages/user/HospitalsPage').then((m) => ({ default: m.HospitalsPage })),
);
const AnalyticsPage = lazy(() =>
  import('./pages/user/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })),
);
const AdminDashboardPage = lazy(() =>
  import('./pages/admin/AdminDashboardPage').then((m) => ({ default: m.AdminDashboardPage })),
);

function RouteFallback() {
  return <LoadingState message="Loading page…" />;
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<PublicLayout />}>
              <Route path="/" element={<LandingPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
            </Route>

            <Route
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route
                path="/predict"
                element={
                  <Suspense fallback={<RouteFallback />}>
                    <PredictPage />
                  </Suspense>
                }
              />
              <Route path="/history" element={<HistoryPage />} />
              <Route
                path="/hospitals"
                element={
                  <Suspense fallback={<RouteFallback />}>
                    <HospitalsPage />
                  </Suspense>
                }
              />
              <Route
                path="/analytics"
                element={
                  <Suspense fallback={<RouteFallback />}>
                    <AnalyticsPage />
                  </Suspense>
                }
              />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute requireAdmin>
                    <Suspense fallback={<RouteFallback />}>
                      <AdminDashboardPage />
                    </Suspense>
                  </ProtectedRoute>
                }
              />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
