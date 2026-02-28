import api from '@/api/client'

/**
 * Upload files (from browser folder picker) and return a session token + file list.
 * @param {FileList|File[]} files
 * @returns {Promise<{token: string, files: Array, total: number}>}
 */
export async function uploadFiles(files) {
  const form = new FormData()
  for (const file of files) {
    form.append('files', file, file.webkitRelativePath || file.name)
  }
  const resp = await api.post('/api/v1/ingest/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return resp.data
}

/**
 * Ask the backend to scan a server-side directory recursively.
 * @param {string} path  Absolute path on the server
 * @returns {Promise<{files: Array, total: number}>}
 */
export async function scanPath(path) {
  const resp = await api.post('/api/v1/ingest/scan-path', { path })
  return resp.data
}

/**
 * Run the full ingestion pipeline and stream SSE progress events.
 *
 * @param {Object} config
 * @param {string|null} config.server_path
 * @param {string[]|null} config.file_names
 * @param {string} config.embedding_endpoint_id
 * @param {Object} config.milvus  { host, port, collection, dimension? }
 * @param {Object} [config.chunk_config]  { chunk_size, overlap }
 * @param {function(Object): void} onProgress  Called with each IngestProgress event
 * @returns {Promise<void>}
 */
export async function runPipeline(config, onProgress) {
  const backendPort = import.meta.env.VITE_BACKEND_PORT || '2222'
  const base = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? '' : `http://localhost:${backendPort}`)
  const url = `${base}/api/v1/ingest/run`

  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  })

  if (!response.ok) {
    const text = await response.text()
    throw new Error(`Pipeline request failed: ${response.status} ${text}`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // SSE lines are separated by double newlines
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''

    for (const part of parts) {
      const line = part.trim()
      if (line.startsWith('data: ')) {
        try {
          const event = JSON.parse(line.slice(6))
          onProgress(event)
        } catch {
          // ignore malformed events
        }
      }
    }
  }
}

/**
 * Test Milvus connectivity.
 * @param {string|null} host  Ignored when endpointId is provided
 * @param {number|null} port  Ignored when endpointId is provided
 * @param {string|null} [endpointId]  Registered endpoint ID tagged as "milvus"
 * @returns {Promise<{ok: boolean}>}
 */
export async function getMilvusStatus(host, port, endpointId = null) {
  const params = endpointId ? { endpoint_id: endpointId } : { host, port }
  const resp = await api.get('/api/v1/ingest/milvus/status', { params })
  return resp.data
}

/**
 * List all Milvus collections.
 * @param {string|null} host  Ignored when endpointId is provided
 * @param {number|null} port  Ignored when endpointId is provided
 * @param {string|null} [endpointId]  Registered endpoint ID tagged as "milvus"
 * @returns {Promise<{collections: string[]}>}
 */
export async function getMilvusCollections(host, port, endpointId = null) {
  const params = endpointId ? { endpoint_id: endpointId } : { host, port }
  const resp = await api.get('/api/v1/ingest/milvus/collections', { params })
  return resp.data
}

// ---------------------------------------------------------------------------
// Ingestion strategies
// ---------------------------------------------------------------------------

/**
 * List all registered ingestion strategy keys from the backend.
 * @returns {Promise<string[]>}
 */
export async function listStrategies() {
  const resp = await api.get('/api/v1/ingest/strategies')
  return resp.data.strategies || []
}

// ---------------------------------------------------------------------------
// Pipeline presets
// ---------------------------------------------------------------------------

/**
 * List all saved pipeline presets.
 * @returns {Promise<Array>}
 */
export async function listPresets() {
  const resp = await api.get('/api/v1/ingest/presets')
  return resp.data
}

/**
 * Save a new pipeline preset.
 * @param {string} name
 * @param {Object} config
 * @returns {Promise<Object>}
 */
export async function savePreset(name, config) {
  const resp = await api.post('/api/v1/ingest/presets', { name, config })
  return resp.data
}

/**
 * Update an existing preset.
 * @param {string} id
 * @param {{ name?: string, config?: Object }} patch
 * @returns {Promise<Object>}
 */
export async function updatePreset(id, patch) {
  const resp = await api.put(`/api/v1/ingest/presets/${id}`, patch)
  return resp.data
}

/**
 * Delete a saved preset.
 * @param {string} id
 * @returns {Promise<void>}
 */
export async function deletePreset(id) {
  await api.delete(`/api/v1/ingest/presets/${id}`)
}
