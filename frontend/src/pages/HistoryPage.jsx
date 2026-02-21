/**
 * pages/HistoryPage.jsx
 * ─────────────────────
 * Paginated query history for the authenticated user.
 */
import { useCallback, useEffect, useState } from 'react'
import { toast } from 'react-toastify'
import { queryApi } from '../api/client'

function HistoryItem({ item }) {
    const [expanded, setExpanded] = useState(false)

    return (
        <div className="card" style={{ marginBottom: '0.75rem', cursor: 'pointer' }} onClick={() => setExpanded(!expanded)}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '1rem' }}>
                <div style={{ flex: 1 }}>
                    <p style={{ fontWeight: 500, color: 'var(--text-primary)', marginBottom: '0.25rem' }}>
                        💬 {item.question}
                    </p>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                        {new Date(item.created_at).toLocaleString()}
                    </p>
                </div>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem', flexShrink: 0 }}>
                    {expanded ? '▲' : '▼'}
                </span>
            </div>
            {expanded && (
                <div style={{
                    marginTop: '1rem',
                    paddingTop: '1rem',
                    borderTop: '1px solid var(--border)',
                    color: 'var(--text-secondary)',
                    fontSize: '0.875rem',
                    lineHeight: 1.7,
                    whiteSpace: 'pre-wrap',
                }}>
                    {item.answer}
                </div>
            )}
        </div>
    )
}

export function HistoryPage() {
    const [items, setItems] = useState([])
    const [total, setTotal] = useState(0)
    const [loading, setLoading] = useState(true)
    const [page, setPage] = useState(0)
    const limit = 10

    const fetchHistory = useCallback(async () => {
        setLoading(true)
        try {
            const { data } = await queryApi.history(page * limit, limit)
            setItems(data.items)
            setTotal(data.total)
        } catch {
            toast.error('Failed to load query history.')
        } finally {
            setLoading(false)
        }
    }, [page])

    useEffect(() => { fetchHistory() }, [fetchHistory])

    return (
        <div>
            <div className="page-header">
                <h1>Query History</h1>
                <p>{total} past queries — click any to expand the answer</p>
            </div>

            {loading ? (
                <div className="empty-state">
                    <span className="spinner" style={{ width: 32, height: 32, borderTopColor: 'var(--accent)', margin: '0 auto' }} />
                </div>
            ) : items.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-icon">🕰️</div>
                    <p>No queries yet. Ask your first question from the Query page.</p>
                </div>
            ) : (
                <>
                    {items.map((item) => <HistoryItem key={item.id} item={item} />)}
                    <div style={{ display: 'flex', justifyContent: 'center', gap: '0.75rem', marginTop: '1.5rem' }}>
                        <button id="history-prev" className="btn btn-ghost btn-sm" onClick={() => setPage((p) => p - 1)} disabled={page === 0}>← Previous</button>
                        <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem', display: 'flex', alignItems: 'center' }}>
                            Page {page + 1} of {Math.ceil(total / limit) || 1}
                        </span>
                        <button id="history-next" className="btn btn-ghost btn-sm" onClick={() => setPage((p) => p + 1)} disabled={(page + 1) * limit >= total}>Next →</button>
                    </div>
                </>
            )}
        </div>
    )
}
