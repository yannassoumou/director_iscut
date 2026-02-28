import axios from 'axios'

// In dev we use the proxy (same origin). Otherwise use VITE_API_URL or http://localhost:VITE_BACKEND_PORT.
const backendPort = import.meta.env.VITE_BACKEND_PORT || '2222'
const baseURL = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? '' : `http://localhost:${backendPort}`)

const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error?.config?.url, error?.response?.data || error.message)
    if (error.response?.status === 503) {
      console.warn('Endpoint unavailable - may need restart')
    }
    return Promise.reject(error)
  }
)

export default api
