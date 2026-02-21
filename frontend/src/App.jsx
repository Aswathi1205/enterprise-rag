/**
 * App.jsx
 * ────────
 * Root router with protected routes and auth guard.
 *
 * Route structure:
 *   /login        → LoginPage     (public)
 *   /register     → RegisterPage  (public)
 *   /dashboard    → DashboardPage (protected)
 *   /query        → QueryPage     (protected)
 *   /history      → HistoryPage   (protected)
 *   /admin        → AdminPage     (protected + admin only)
 *   /             → redirect to /dashboard
 */
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import { AppLayout } from './components/AppLayout'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { DashboardPage } from './pages/DashboardPage'
import { QueryPage } from './pages/QueryPage'
import { HistoryPage } from './pages/HistoryPage'

function ProtectedRoute({ children, adminOnly = false }) {
    const { user, loading } = useAuth()

    if (loading) {
        return (
            <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <span className="spinner" style={{ width: 36, height: 36, border: '3px solid rgba(255,255,255,0.15)', borderTopColor: 'var(--accent)' }} />
            </div>
        )
    }

    if (!user) return <Navigate to="/login" replace />
    if (adminOnly && user.role !== 'admin') return <Navigate to="/dashboard" replace />
    return <AppLayout>{children}</AppLayout>
}

function AdminPage() {
    return (
        <div>
            <div className="page-header"><h1>Admin Panel</h1><p>Manage users and view LLM usage stats.</p></div>
            <div className="card"><p style={{ color: 'var(--text-secondary)' }}>Connect to <code>/admin/users</code> and <code>/admin/usage-stats</code> endpoints via the API. Full admin dashboard can be extended here.</p></div>
        </div>
    )
}

export default function App() {
    return (
        <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/query" element={<ProtectedRoute><QueryPage /></ProtectedRoute>} />
            <Route path="/history" element={<ProtectedRoute><HistoryPage /></ProtectedRoute>} />
            <Route path="/admin" element={<ProtectedRoute adminOnly><AdminPage /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
    )
}
