<template>
  <div class="space-y-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <h1 class="text-2xl font-bold text-gray-900">Endpoints</h1>
      <button
        v-if="!showForm"
        type="button"
        class="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
        @click="openCreateForm"
      >
        Add endpoint
      </button>
    </div>

    <div v-if="errorMessage" class="rounded-lg bg-red-50 p-4 text-sm text-red-700">
      {{ errorMessage }}
    </div>

    <div v-if="showForm" class="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <h2 class="mb-4 text-lg font-semibold text-gray-900">
        {{ editingId ? 'Edit endpoint' : 'New endpoint' }}
      </h2>
      <EndpointForm
        :edit-id="editingId"
        :initial="formInitial"
        @submit="onFormSubmit"
        @cancel="closeForm"
      />
    </div>

    <div v-if="loading" class="rounded-xl border border-gray-200 bg-white p-8 text-center text-gray-500">
      Loading endpoints…
    </div>
    <div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <EndpointCard
        v-for="ep in endpoints"
        :key="ep.id"
        :endpoint="ep"
        :health="healthMap[ep.id]"
        :health-loading="healthLoading"
        @edit="openEditForm(ep)"
        @test="onTest(ep)"
        @delete="onDelete(ep)"
      />
    </div>

    <div v-if="!loading && endpoints.length === 0 && !showForm" class="rounded-xl border border-dashed border-gray-300 bg-gray-50 p-8 text-center text-gray-500">
      No endpoints yet. Click "Add endpoint" to create one.
    </div>

    <!-- Test modal -->
    <EndpointTestModal
      v-if="testingEndpoint"
      :endpoint="testingEndpoint"
      @close="testingEndpoint = null"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getEndpoints, getHealthEndpoints, createEndpoint, updateEndpoint, deleteEndpoint } from '@/api/endpoints'
import EndpointCard from '@/components/EndpointCard.vue'
import EndpointForm from '@/components/EndpointForm.vue'
import EndpointTestModal from '@/components/EndpointTestModal.vue'

const endpoints = ref([])
const healthMap = ref({})
const loading = ref(true)
const healthLoading = ref(false)
const showForm = ref(false)
const editingId = ref(null)
const formInitial = ref(null)
const errorMessage = ref('')
const testingEndpoint = ref(null)

async function loadEndpoints() {
  try {
    const data = await getEndpoints()
    endpoints.value = data.endpoints || []
  } catch (e) {
    console.error('Failed to load endpoints:', e)
    errorMessage.value = e.response?.data?.detail || 'Failed to load endpoints'
    endpoints.value = []
  }
}

async function loadHealth() {
  healthLoading.value = true
  try {
    const data = await getHealthEndpoints()
    healthMap.value = data.endpoints || {}
  } catch {
    healthMap.value = {}
  } finally {
    healthLoading.value = false
  }
}

function openCreateForm() {
  editingId.value = null
  formInitial.value = null
  showForm.value = true
  errorMessage.value = ''
}

function openEditForm(ep) {
  editingId.value = ep.id
  formInitial.value = { ...ep }
  showForm.value = true
  errorMessage.value = ''
}

function closeForm() {
  showForm.value = false
  editingId.value = null
  formInitial.value = null
  errorMessage.value = ''
}

async function onFormSubmit(payload) {
  errorMessage.value = ''
  try {
    if (editingId.value) {
      await updateEndpoint(editingId.value, {
        url: payload.url,
        capabilities: payload.capabilities,
        modalities: payload.modalities,
        source: payload.source,
        model_name: payload.model_name || null,
        tags: payload.tags || [],
      })
    } else {
      await createEndpoint({
        id: payload.id,
        url: payload.url,
        capabilities: payload.capabilities,
        modalities: payload.modalities,
        source: payload.source,
        model_name: payload.model_name || undefined,
        tags: payload.tags || [],
      })
    }
    closeForm()
    await loadEndpoints()
    await loadHealth()
  } catch (e) {
    errorMessage.value = e.response?.data?.detail || e.message || 'Request failed'
  }
}

async function onDelete(ep) {
  if (!confirm(`Delete endpoint "${ep.id}"?`)) return
  errorMessage.value = ''
  try {
    await deleteEndpoint(ep.id)
    await loadEndpoints()
    await loadHealth()
  } catch (e) {
    errorMessage.value = e.response?.data?.detail || e.message || 'Delete failed'
  }
}

function onTest(ep) {
  testingEndpoint.value = ep
}

onMounted(async () => {
  loading.value = true
  await loadEndpoints()
  await loadHealth()
  loading.value = false
})
</script>
