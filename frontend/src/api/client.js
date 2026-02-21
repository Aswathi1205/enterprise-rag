/**
 * api/client.js
 * ─────────────
 * Axios instance with:
 *   - Base URL from env var (VITE_API_URL)
 *   - Request interceptor: inject Authorization header from localStorage
 *   - Response interceptor: auto-redirect on 401 (token expired)
 */
import axios from 'axios'

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || '',
    headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token to every request
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

// Handle expired tokens globally
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            window.location.href = '/login'
        }
        return Promise.reject(error)
    }
)

export default api

// ── Auth ──────────────────────────────────────────────────────
export const authApi = {
    register: (data) => api.post('/auth/register', data),
    login: (data) => api.post('/auth/login', data),
    me: () => api.get('/auth/me'),
}

// ── Documents ─────────────────────────────────────────────────
export const documentsApi = {
    upload: (formData) =>
        api.post('/documents/upload', formData, {
            headers: { 'Content-Type': undefined },  // Let browser set multipart boundary automatically
        }),
    list: (skip = 0, limit = 20) => api.get(`/documents/?skip=${skip}&limit=${limit}`),
    delete: (id) => api.delete(`/documents/${id}`),
}

// ── Query ─────────────────────────────────────────────────────
export const queryApi = {
    ask: (question, top_k = 5) => api.post('/query/', { question, top_k }),
    history: (skip = 0, limit = 20) => api.get(`/query/history?skip=${skip}&limit=${limit}`),
}

// ── Admin ─────────────────────────────────────────────────────
export const adminApi = {
    users: () => api.get('/admin/users'),
    usageStats: () => api.get('/admin/usage-stats'),
}
