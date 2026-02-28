import api from '@/api/client'

const V1 = '/api/v1'

export async function getEndpoints() {
  const { data } = await api.get(`${V1}/endpoints`)
  return data
}

export async function getEndpoint(id) {
  const { data } = await api.get(`${V1}/endpoints/${id}`)
  return data
}

export async function createEndpoint(body) {
  const { data } = await api.post(`${V1}/endpoints`, body)
  return data
}

export async function updateEndpoint(id, body) {
  const { data } = await api.put(`${V1}/endpoints/${id}`, body)
  return data
}

export async function deleteEndpoint(id) {
  const { data } = await api.delete(`${V1}/endpoints/${id}`)
  return data
}

export async function getHealthEndpoints() {
  const { data } = await api.get(`${V1}/health/endpoints`)
  return data
}

export async function chat(payload) {
  const { data } = await api.post(`${V1}/chat`, payload)
  return data
}

export async function embedding(payload) {
  const { data } = await api.post(`${V1}/embedding`, payload)
  return data
}

export async function rerank(payload) {
  const { data } = await api.post(`${V1}/rerank`, payload)
  return data
}
