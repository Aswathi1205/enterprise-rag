/**
 * pages/QueryPage.jsx
 * ─────────────────────
 * Chat-style interface for the RAG query pipeline.
 * Shows answer + source document references per message.
 */
import { useRef, useState } from 'react'
import { toast } from 'react-toastify'
import { queryApi } from '../api/client'
import { Send } from 'lucide-react'

function Message({ msg }) {
    if (msg.role === 'user') {
        return (
            <div className="message user">
                <div className="message-bubble">{msg.content}</div>
            </div>
        )
    }

    return (
        <div className="message bot">
            <div className="message-bubble">
                <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                {msg.sources?.length > 0 && (
                    <div className="source-tags" style={{ marginTop: '0.75rem' }}>
                        {msg.sources.map((s, i) => (
                            <span key={i} className="source-tag" title={s.content}>
                                📄 {s.filename} · chunk {s.chunk_index}
                            </span>
                        ))}
                    </div>
                )}
                {msg.tokens && (
                    <div style={{ marginTop: '0.5rem', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                        {msg.tokens} tokens · {msg.model}
                    </div>
                )}
            </div>
        </div>
    )
}

export function QueryPage() {
    const [messages, setMessages] = useState([
        { id: 0, role: 'bot', content: 'Hello! Upload some PDFs from the Dashboard, then ask me anything about them.' }
    ])
    const [question, setQuestion] = useState('')
    const [loading, setLoading] = useState(false)
    const [topK, setTopK] = useState(5)
    const bottomRef = useRef()

    const sendMessage = async () => {
        if (!question.trim() || loading) return

        const userMsg = { id: Date.now(), role: 'user', content: question }
        setMessages((m) => [...m, userMsg])
        setQuestion('')
        setLoading(true)

        try {
            const { data } = await queryApi.ask(question, topK)
            const botMsg = {
                id: Date.now() + 1,
                role: 'bot',
                content: data.answer,
                sources: data.sources,
                tokens: data.tokens_used,
                model: data.model,
            }
            setMessages((m) => [...m, botMsg])
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Query failed. Please try again.')
            setMessages((m) => [...m, { id: Date.now() + 1, role: 'bot', content: '⚠️ Failed to get a response. Please try again.' }])
        } finally {
            setLoading(false)
            setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 100)
        }
    }

    const handleKey = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            sendMessage()
        }
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 4rem)', maxHeight: '900px' }}>
            <div className="page-header">
                <h1>Ask Your Documents</h1>
                <p>Semantic search + LLM answer generation with source references</p>
            </div>

            {/* Message list */}
            <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '1rem', paddingBottom: '1rem' }}>
                <div className="chat-container">
                    {messages.map((msg) => <Message key={msg.id} msg={msg} />)}
                    {loading && (
                        <div className="message bot">
                            <div className="message-bubble" style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', color: 'var(--text-muted)' }}>
                                <span className="spinner" style={{ width: 14, height: 14, borderTopColor: 'var(--accent)' }} />
                                Searching documents and generating answer...
                            </div>
                        </div>
                    )}
                    <div ref={bottomRef} />
                </div>
            </div>

            {/* Controls */}
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: '0.5rem' }}>
                <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Retrieve top</label>
                <select
                    id="topk-select"
                    className="input"
                    style={{ width: 70, padding: '0.3rem 0.5rem', fontSize: '0.8rem' }}
                    value={topK}
                    onChange={(e) => setTopK(Number(e.target.value))}
                >
                    {[3, 5, 8, 10].map(k => <option key={k} value={k}>{k}</option>)}
                </select>
                <label style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>chunks</label>
            </div>

            {/* Input row */}
            <div className="query-input-row">
                <textarea
                    id="query-input"
                    placeholder="Ask anything about your documents... (Enter to send, Shift+Enter for new line)"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={handleKey}
                    rows={1}
                />
                <button
                    id="send-query"
                    className="btn btn-primary"
                    onClick={sendMessage}
                    disabled={loading || !question.trim()}
                    style={{ flexShrink: 0 }}
                >
                    {loading ? <span className="spinner" /> : <Send size={16} />}
                </button>
            </div>
        </div>
    )
}
