import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        // Proxy API calls in dev to avoid CORS issues
        proxy: {
            '/auth': 'http://localhost:8000',
            '/documents': 'http://localhost:8000',
            '/query': 'http://localhost:8000',
            '/admin': 'http://localhost:8000',
        },
    },
})
