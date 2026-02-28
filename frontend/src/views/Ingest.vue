<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex items-start justify-between gap-4">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">Ingest · RAG Pipeline</h1>
        <p class="mt-1 text-sm text-gray-500">
          Select a document source, choose an ingestion method, configure it, then run the pipeline.
          Need to upload files first?
          <router-link to="/upload" class="text-primary-600 underline underline-offset-2"
            >Go to Upload</router-link
          >.
        </p>
      </div>

      <!-- Autosave indicator -->
      <div class="flex items-center gap-1.5 text-xs text-gray-400 mt-1 shrink-0">
        <svg
          v-if="autosaving"
          class="h-3.5 w-3.5 animate-spin text-primary-500"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
        >
          <path
            d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"
          />
        </svg>
        <svg
          v-else
          class="h-3.5 w-3.5 text-green-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="2.5"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
        </svg>
        {{ autosaving ? 'Saving…' : 'Auto-saved' }}
      </div>
    </div>

    <!-- Saved pipelines -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div
        class="flex items-center justify-between gap-2 border-b border-gray-100 px-4 py-3 cursor-pointer select-none"
        @click="presetsOpen = !presetsOpen"
      >
        <div class="flex items-center gap-2">
          <svg
            class="h-4 w-4 text-gray-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            stroke-width="2"
          >
            <path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 10h16M4 14h8M4 18h8" />
          </svg>
          <h2 class="text-sm font-semibold text-gray-900">Saved Pipelines</h2>
          <span
            v-if="presets.length"
            class="rounded-full bg-primary-100 px-2 py-0.5 text-[10px] font-semibold text-primary-700"
          >
            {{ presets.length }}
          </span>
        </div>
        <svg
          class="h-4 w-4 text-gray-400 transition-transform duration-200"
          :class="presetsOpen ? 'rotate-180' : ''"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="2"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </div>

      <div v-if="presetsOpen" class="p-4">
        <p v-if="loadingPresets" class="text-xs text-gray-400">Loading…</p>
        <p v-else-if="presets.length === 0" class="text-xs text-gray-400">
          No saved pipelines yet. Configure the pipeline below and click
          <strong>Save Pipeline</strong>.
        </p>
        <ul v-else class="space-y-2">
          <li
            v-for="preset in presets"
            :key="preset.id"
            class="flex items-center justify-between gap-3 rounded-lg border border-gray-100 bg-gray-50 px-3 py-2 hover:border-primary-200 hover:bg-primary-50 transition group"
          >
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-gray-800 truncate">{{ preset.name }}</p>
              <p class="text-[10px] text-gray-400 mt-0.5">
                {{ formatDate(preset.updated_at) }}
                <template v-if="preset.config.strategy">
                  · {{ preset.config.strategy }}
                </template>
                <template v-if="preset.config.embedding_endpoint_id">
                  · {{ preset.config.embedding_endpoint_id }}
                </template>
                <template v-if="preset.config.milvus_endpoint_id">
                  → {{ preset.config.milvus_endpoint_id }}
                </template>
                <template v-if="preset.config.milvus_collection">
                  / {{ preset.config.milvus_collection }}
                </template>
              </p>
            </div>
            <div class="flex items-center gap-1 shrink-0">
              <button
                type="button"
                class="rounded px-2.5 py-1 text-xs font-medium text-primary-600 hover:bg-primary-100 transition"
                @click="loadPreset(preset)"
              >
                Load
              </button>
              <button
                type="button"
                class="rounded p-1 text-gray-400 hover:text-red-500 transition"
                title="Delete preset"
                @click="confirmDeletePreset(preset)"
              >
                <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                  />
                </svg>
              </button>
            </div>
          </li>
        </ul>
      </div>
    </div>

    <!-- Step 1: Document source -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
        <span
          class="flex h-6 w-6 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white"
          >1</span
        >
        <h2 class="text-sm font-semibold text-gray-900">Document Source</h2>
        <router-link
          to="/upload"
          class="ml-auto text-xs text-primary-600 hover:underline"
        >
          Upload files
        </router-link>
      </div>
      <div class="p-4">
        <DocumentSource
          :initial-server-path="serverPath"
          @update:files="sourceFiles = $event"
          @update:uploadToken="uploadToken = $event"
          @update:serverPath="serverPath = $event"
        />
      </div>
    </div>

    <!-- Steps 2+: Method selector + method-specific config -->
    <IngestMethodConfig
      :selected-method="selectedMethod"
      :method-config="methodConfig"
      :all-endpoints="allEndpoints"
      :loading-endpoints="loadingEndpoints"
      @update:method="selectedMethod = $event"
      @update:methodConfig="methodConfig = $event"
    />

    <!-- Validation errors -->
    <div
      v-if="validationErrors.length > 0"
      class="rounded-lg bg-amber-50 border border-amber-200 px-4 py-3"
    >
      <ul class="list-disc list-inside space-y-1">
        <li v-for="err in validationErrors" :key="err" class="text-xs text-amber-700">
          {{ err }}
        </li>
      </ul>
    </div>

    <!-- Run / Save bar -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm p-4 space-y-3">
      <div class="flex items-center justify-between gap-4 flex-wrap">
        <div class="flex items-center gap-3 flex-wrap">
          <!-- Run button -->
          <button
            type="button"
            :disabled="!canRun || running"
            class="flex items-center gap-2 rounded-lg bg-primary-600 px-5 py-2 text-sm font-semibold text-white hover:bg-primary-700 disabled:opacity-40 transition"
            @click="runPipeline"
          >
            <svg
              v-if="running"
              class="h-4 w-4 animate-spin"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path
                d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"
              />
            </svg>
            {{ running ? 'Running…' : 'Run Pipeline' }}
          </button>

          <!-- Save pipeline button -->
          <button
            type="button"
            class="flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:border-primary-400 hover:text-primary-600 transition"
            @click="openSaveModal"
          >
            <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"
              />
            </svg>
            Save Pipeline
          </button>

          <button
            v-if="logs.length > 0 && !running"
            type="button"
            class="text-xs text-gray-400 hover:text-gray-600"
            @click="logs = []"
          >
            Clear log
          </button>
        </div>

        <!-- Progress bar -->
        <div v-if="running || progress.total > 0" class="flex-1 max-w-xs">
          <div class="flex justify-between text-[10px] text-gray-500 mb-1">
            <span>{{ progress.stage }}</span>
            <span>{{ progress.current }}/{{ progress.total }}</span>
          </div>
          <div class="h-2 rounded-full bg-gray-100 overflow-hidden">
            <div
              class="h-full bg-primary-500 transition-all duration-300"
              :style="{ width: progressPct + '%' }"
            />
          </div>
        </div>

        <!-- Done / error badges -->
        <span
          v-if="pipelineDone"
          class="text-sm font-medium text-green-600 flex items-center gap-1"
        >
          <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
          </svg>
          Done
        </span>
        <span v-if="pipelineError" class="text-sm font-medium text-red-500">
          Pipeline error — check log
        </span>
      </div>

      <!-- Log panel -->
      <div
        v-if="logs.length > 0"
        ref="logPanel"
        class="max-h-48 overflow-y-auto rounded-lg bg-gray-900 px-4 py-3 font-mono text-xs leading-relaxed"
      >
        <p
          v-for="(entry, i) in logs"
          :key="i"
          :class="{
            'text-red-400': entry.stage === 'error',
            'text-green-400': entry.stage === 'done',
            'text-yellow-300': entry.stage === 'embed',
            'text-blue-300': entry.stage === 'insert',
            'text-gray-300': !['error', 'done', 'embed', 'insert'].includes(entry.stage),
          }"
        >
          <span class="opacity-50">[{{ entry.stage }}]</span> {{ entry.message }}
        </p>
      </div>
    </div>
  </div>

  <!-- Save pipeline modal -->
  <Teleport to="body">
    <div
      v-if="saveModalOpen"
      class="fixed inset-0 z-50 flex items-center justify-center"
      @click.self="saveModalOpen = false"
    >
      <div class="absolute inset-0 bg-black/40 backdrop-blur-sm" />
      <div class="relative w-full max-w-sm rounded-2xl bg-white shadow-xl p-6 space-y-5">
        <h3 class="text-base font-semibold text-gray-900">Save Pipeline</h3>
        <div>
          <label class="block text-xs font-medium text-gray-600 mb-1">Pipeline name</label>
          <input
            ref="presetNameInput"
            v-model="presetName"
            type="text"
            placeholder="e.g. My RAG pipeline"
            maxlength="120"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none"
            @keyup.enter="doSavePreset"
          />
          <p v-if="saveError" class="mt-1 text-xs text-red-500">{{ saveError }}</p>
        </div>
        <div class="flex justify-end gap-2">
          <button
            type="button"
            class="rounded-lg border border-gray-200 px-4 py-2 text-sm text-gray-600 hover:bg-gray-50 transition"
            @click="saveModalOpen = false"
          >
            Cancel
          </button>
          <button
            type="button"
            :disabled="saving"
            class="flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-semibold text-white hover:bg-primary-700 disabled:opacity-40 transition"
            @click="doSavePreset"
          >
            <svg
              v-if="saving"
              class="h-4 w-4 animate-spin"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path
                d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"
              />
            </svg>
            Save
          </button>
        </div>
      </div>
    </div>
  </Teleport>

  <!-- Delete confirmation modal -->
  <Teleport to="body">
    <div
      v-if="deleteTarget"
      class="fixed inset-0 z-50 flex items-center justify-center"
      @click.self="deleteTarget = null"
    >
      <div class="absolute inset-0 bg-black/40 backdrop-blur-sm" />
      <div class="relative w-full max-w-sm rounded-2xl bg-white shadow-xl p-6 space-y-5">
        <h3 class="text-base font-semibold text-gray-900">Delete Pipeline</h3>
        <p class="text-sm text-gray-600">
          Delete <strong>{{ deleteTarget.name }}</strong>? This cannot be undone.
        </p>
        <div class="flex justify-end gap-2">
          <button
            type="button"
            class="rounded-lg border border-gray-200 px-4 py-2 text-sm text-gray-600 hover:bg-gray-50 transition"
            @click="deleteTarget = null"
          >
            Cancel
          </button>
          <button
            type="button"
            :disabled="deleting"
            class="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-40 transition"
            @click="doDeletePreset"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import DocumentSource from '@/components/DocumentSource.vue'
import IngestMethodConfig from '@/components/IngestMethodConfig.vue'
import { getEndpoints } from '@/api/endpoints'
import { runPipeline as apiRunPipeline, listPresets, savePreset, deletePreset } from '@/api/ingest'

// ---- Constants ---------------------------------------------------------------
const LS_KEY = 'director_iscut_ingest_draft'
const AUTOSAVE_DELAY = 800

// ---- State -------------------------------------------------------------------
const loadingEndpoints = ref(true)
const allEndpoints = ref([])

const sourceFiles = ref([])
const uploadToken = ref(null)
const serverPath = ref('')

// Selected strategy key
const selectedMethod = ref('embed_milvus')

// Flat config object passed into / updated by the selected method component
const methodConfig = ref({
  embedding_endpoint_id: '',
  chunk_size: 512,
  chunk_overlap: 64,
  milvus_endpoint_id: '',
  milvus: { host: 'localhost', port: 19530, collection: '' },
})

const running = ref(false)
const logs = ref([])
const progress = ref({ stage: '', current: 0, total: 0 })
const pipelineDone = ref(false)
const pipelineError = ref(false)
const logPanel = ref(null)

// ---- Autosave ----------------------------------------------------------------
const autosaving = ref(false)
let autosaveTimer = null

function buildDraft() {
  return {
    serverPath: serverPath.value,
    selectedMethod: selectedMethod.value,
    methodConfig: { ...methodConfig.value },
  }
}

function scheduleSave() {
  autosaving.value = true
  clearTimeout(autosaveTimer)
  autosaveTimer = setTimeout(() => {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(buildDraft()))
    } catch {
      // quota exceeded
    }
    autosaving.value = false
  }, AUTOSAVE_DELAY)
}

function restoreDraft() {
  try {
    const raw = localStorage.getItem(LS_KEY)
    if (!raw) return
    const d = JSON.parse(raw)
    if (d.serverPath !== undefined) serverPath.value = d.serverPath
    if (d.selectedMethod) selectedMethod.value = d.selectedMethod
    if (d.methodConfig) methodConfig.value = { ...methodConfig.value, ...d.methodConfig }
  } catch {
    // malformed
  }
}

watch([serverPath, selectedMethod, methodConfig], scheduleSave, { deep: true })

// ---- Presets -----------------------------------------------------------------
const presets = ref([])
const loadingPresets = ref(true)
const presetsOpen = ref(true)

const saveModalOpen = ref(false)
const presetName = ref('')
const presetNameInput = ref(null)
const saving = ref(false)
const saveError = ref('')

const deleteTarget = ref(null)
const deleting = ref(false)

async function fetchPresets() {
  loadingPresets.value = true
  try {
    presets.value = await listPresets()
  } catch {
    // non-fatal
  } finally {
    loadingPresets.value = false
  }
}

function openSaveModal() {
  presetName.value = ''
  saveError.value = ''
  saveModalOpen.value = true
  nextTick(() => presetNameInput.value?.focus())
}

async function doSavePreset() {
  if (!presetName.value.trim()) {
    saveError.value = 'Please enter a name.'
    return
  }
  saving.value = true
  saveError.value = ''
  try {
    const config = {
      server_path: serverPath.value || null,
      strategy: selectedMethod.value,
      embedding_endpoint_id: methodConfig.value.embedding_endpoint_id || null,
      milvus_endpoint_id: methodConfig.value.milvus_endpoint_id || null,
      milvus_collection: methodConfig.value.milvus?.collection || null,
      milvus: { ...methodConfig.value.milvus },
      chunk_config: {
        chunk_size: methodConfig.value.chunk_size,
        overlap: methodConfig.value.chunk_overlap,
      },
    }
    await savePreset(presetName.value.trim(), config)
    saveModalOpen.value = false
    await fetchPresets()
  } catch (err) {
    saveError.value = err.response?.data?.detail || 'Failed to save.'
  } finally {
    saving.value = false
  }
}

function loadPreset(preset) {
  const c = preset.config
  if (c.server_path !== undefined) serverPath.value = c.server_path ?? ''
  if (c.strategy) selectedMethod.value = c.strategy
  methodConfig.value = {
    embedding_endpoint_id: c.embedding_endpoint_id ?? '',
    chunk_size: c.chunk_config?.chunk_size ?? 512,
    chunk_overlap: c.chunk_config?.overlap ?? 64,
    milvus_endpoint_id: c.milvus_endpoint_id ?? '',
    milvus: {
      host: c.milvus?.host ?? 'localhost',
      port: c.milvus?.port ?? 19530,
      collection: c.milvus_collection ?? c.milvus?.collection ?? '',
    },
  }
  presetsOpen.value = false
}

function confirmDeletePreset(preset) {
  deleteTarget.value = preset
}

async function doDeletePreset() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await deletePreset(deleteTarget.value.id)
    deleteTarget.value = null
    await fetchPresets()
  } catch {
    // non-fatal
  } finally {
    deleting.value = false
  }
}

function formatDate(iso) {
  try {
    return new Intl.DateTimeFormat(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(iso))
  } catch {
    return iso
  }
}

// ---- Validation --------------------------------------------------------------
const hasSource = computed(() => sourceFiles.value.length > 0 || serverPath.value.trim())

const validationErrors = computed(() => {
  const errors = []
  if (!hasSource.value)
    errors.push('Select a document source (upload files or enter a server path).')
  if (!methodConfig.value.embedding_endpoint_id)
    errors.push('Choose an embedding endpoint.')
  if (selectedMethod.value === 'embed_milvus') {
    if (!methodConfig.value.milvus_endpoint_id)
      errors.push('Choose a Milvus endpoint.')
    if (!methodConfig.value.milvus?.collection?.trim())
      errors.push('Enter a Milvus collection name.')
  }
  return errors
})

const canRun = computed(() => validationErrors.value.length === 0)

const progressPct = computed(() => {
  if (!progress.value.total) return 0
  return Math.round((progress.value.current / progress.value.total) * 100)
})

// ---- Lifecycle ---------------------------------------------------------------
onMounted(async () => {
  restoreDraft()
  await Promise.all([
    getEndpoints()
      .then((data) => (allEndpoints.value = data.endpoints || []))
      .catch(() => {})
      .finally(() => (loadingEndpoints.value = false)),
    fetchPresets(),
  ])
})

// ---- Pipeline ----------------------------------------------------------------
async function runPipeline() {
  if (!canRun.value || running.value) return

  running.value = true
  pipelineDone.value = false
  pipelineError.value = false
  logs.value = []
  progress.value = { stage: '', current: 0, total: 0 }

  const config = {
    strategy: selectedMethod.value,
    embedding_endpoint_id: methodConfig.value.embedding_endpoint_id,
    milvus_endpoint_id: methodConfig.value.milvus_endpoint_id || undefined,
    milvus_collection: methodConfig.value.milvus?.collection || undefined,
    milvus: methodConfig.value.milvus_endpoint_id ? undefined : { ...methodConfig.value.milvus },
    chunk_config: {
      chunk_size: methodConfig.value.chunk_size,
      overlap: methodConfig.value.chunk_overlap,
    },
  }

  if (serverPath.value.trim()) {
    config.server_path = serverPath.value.trim()
  } else {
    config.file_names = sourceFiles.value.map((f) => f.name)
  }

  try {
    await apiRunPipeline(config, (event) => {
      logs.value.push(event)
      progress.value = { stage: event.stage, current: event.current, total: event.total }
      if (event.stage === 'done') {
        pipelineDone.value = true
        running.value = false
      } else if (event.stage === 'error') {
        pipelineError.value = true
        running.value = false
      }
      nextTick(() => {
        if (logPanel.value) logPanel.value.scrollTop = logPanel.value.scrollHeight
      })
    })
  } catch (err) {
    logs.value.push({ stage: 'error', message: err.message })
    pipelineError.value = true
  } finally {
    running.value = false
  }
}
</script>
