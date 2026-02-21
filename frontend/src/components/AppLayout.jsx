/**
 * components/AppLayout.jsx
 * ─────────────────────────
 * Persistent sidebar navigation for authenticated views.
 */
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { toast } from 'react-toastify'
import { FileText, MessageSquare, Clock, Users, LogOut } from 'lucide-react'

export function AppLayout({ children }) {
    const { user, logout } = useAuth()
    const location = useLocation()
    const navigate = useNavigate()

    const handleLogout = () => {
        logout()
        navigate('/login')
        toast.info('Logged out.')
    }

    const navItems = [
        { to: '/dashboard', label: 'Documents', icon: <FileText size={16} /> },
        { to: '/query', label: 'Ask AI', icon: <MessageSquare size={16} /> },
        { to: '/history', label: 'History', icon: <Clock size={16} /> },
        ...(user?.role === 'admin' ? [{ to: '/admin', label: 'Admin', icon: <Users size={16} /> }] : []),
    ]

    return (
        <div className="app-layout">
            <aside className="sidebar">
                <Link to="/dashboard" className="sidebar-logo">
                    <div className="logo-icon">🧠</div>
                    Enterprise RAG
                </Link>

                <nav className="nav-section">
                    <div className="nav-label">Navigation</div>
                    {navItems.map((item) => (
                        <Link
                            key={item.to}
                            to={item.to}
                            id={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
                            className={`nav-item ${location.pathname === item.to ? 'active' : ''}`}
                        >
                            {item.icon}
                            {item.label}
                        </Link>
                    ))}
                </nav>

                <div className="sidebar-footer">
                    <div className="user-badge">
                        <div className="user-avatar">{user?.email?.[0]?.toUpperCase()}</div>
                        <div style={{ flex: 1, minWidth: 0 }}>
                            <div style={{ fontSize: '0.78rem', fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {user?.email}
                            </div>
                            <span className={`role-badge ${user?.role}`}>{user?.role}</span>
                        </div>
                        <button id="logout-btn" className="btn btn-ghost btn-sm" onClick={handleLogout} title="Logout" style={{ padding: '0.3rem' }}>
                            <LogOut size={14} />
                        </button>
                    </div>
                </div>
            </aside>

            <main className="main-content">
                {children}
            </main>
        </div>
    )
}
