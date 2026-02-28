import api from './client'

/**
 * Upload one or more File objects to the persistent media library.
 * @param {File[]} files
 * @returns {Promise<{uploaded: object[], total: number}>}
 */
export async function uploadToLibrary(files) {
  const form = new FormData()
  for (const file of files) {
    form.append('files', file, file.name)
  }
  const { data } = await api.post('/api/v1/media/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

/**
 * List all files in the media library (newest first).
 * @returns {Promise<{files: object[], total: number}>}
 */
export async function listMedia() {
  const { data } = await api.get('/api/v1/media/list')
  return data
}

/**
 * Fetch a file's base64 content from the library.
 * @param {string} fileId
 * @returns {Promise<{id: string, name: string, mime: string, media_type: string, b64: string}>}
 */
export async function getMediaB64(fileId) {
  const { data } = await api.get(`/api/v1/media/${fileId}/b64`)
  return data
}

/**
 * Build a URL that can be used as <img src> or a link to preview a library file.
 * @param {string} fileId
 * @returns {string}
 */
export function mediaRawUrl(fileId) {
  const backendPort = import.meta.env.VITE_BACKEND_PORT || '2222'
  const base = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? '' : `http://localhost:${backendPort}`)
  return `${base}/api/v1/media/${fileId}/raw`
}

/**
 * Delete a file from the media library.
 * @param {string} fileId
 * @returns {Promise<{deleted: string}>}
 */
export async function deleteMedia(fileId) {
  const { data } = await api.delete(`/api/v1/media/${fileId}`)
  return data
}

/**
 * Get the absolute on-disk path of a library file (for server-side pipeline use).
 * @param {string} fileId
 * @returns {Promise<{id: string, name: string, path: string}>}
 */
export async function getLibraryFilePath(fileId) {
  const { data } = await api.get(`/api/v1/media/${fileId}/path`)
  return data
}
