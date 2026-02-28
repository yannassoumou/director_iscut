<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex items-start justify-between gap-4">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">Documents · RAG Pipeline</h1>
        <p class="mt-1 text-sm text-gray-500">
          Connect a document source to an embedding endpoint and a Milvus collection to build a
          retrieval-augmented generation index.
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

    <!-- Saved pipelines list -->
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
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M4 6h16M4 10h16M4 14h8M4 18h8"
            />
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
                <template v-if="preset.config.embedding_endpoint_id">
                  · {{ preset.config.embedding_endpoint_id }}
                </template>
                <template v-if="preset.config.milvus_endpoint_id">
                  → {{ preset.config.milvus_endpoint_id }}
                </template>
                <template v-else-if="preset.config.milvus?.collection">
                  → {{ preset.config.milvus.collection }}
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
                <svg
                  class="h-4 w-4"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                >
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

    <!-- Pipeline diagram row -->
    <div class="flex items-start gap-3">
      <!-- Panel 1: Document Source -->
      <div class="flex-1 rounded-xl border border-gray-200 bg-white shadow-sm">
        <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
          <span
            class="flex h-6 w-6 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white"
            >1</span
          >
          <h2 class="text-sm font-semibold text-gray-900">Document Source</h2>
        </div>
        <div class="p-4">
          <DocumentSource
            :initial-server-path="serverPath"
            @update:files="sourceFiles = $event"
            @update:uploadToken="uploadToken = $event"
            @update:serverPath="serverPath = $event"
            @update:libraryFileId="libraryFileId = $event"
          />
        </div>
      </div>

      <!-- Connector -->
      <div class="mt-12 flex flex-col items-center gap-1 text-gray-300">
        <svg
          class="h-5 w-5"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="2"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M13 7l5 5-5 5M6 7l5 5-5 5" />
        </svg>
      </div>

      <!-- Panel 2: Embedding Endpoint -->
      <div class="flex-1 rounded-xl border border-gray-200 bg-white shadow-sm">
        <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
          <span
            class="flex h-6 w-6 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white"
            >2</span
          >
          <h2 class="text-sm font-semibold text-gray-900">Embedding Endpoint</h2>
        </div>
        <div class="p-4 space-y-3">
          <p v-if="loadingEndpoints" class="text-xs text-gray-400">Loading endpoints…</p>
          <p v-else-if="embeddingEndpoints.length === 0" class="text-xs text-amber-600">
            No embedding endpoints configured.
            <router-link to="/endpoints" class="underline">Add one</router-link>.
          </p>
          <template v-else>
            <label class="block text-xs font-medium text-gray-600 mb-1">Select endpoint</label>
            <select
              v-model="selectedEndpointId"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none"
            >
              <option value="">— choose —</option>
              <option v-for="ep in embeddingEndpoints" :key="ep.id" :value="ep.id">
                {{ ep.id }}
                <template v-if="ep.modalities?.length"> · {{ ep.modalities.join(', ') }}</template>
              </option>
            </select>

            <div v-if="selectedEndpoint" class="rounded-lg bg-gray-50 p-3 space-y-1">
              <p class="text-xs text-gray-500">
                <span class="font-medium text-gray-700">URL:</span> {{ selectedEndpoint.url }}
              </p>
              <p class="text-xs text-gray-500">
                <span class="font-medium text-gray-700">Modalities:</span>
                {{ (selectedEndpoint.modalities || ['text']).join(', ') }}
              </p>
            </div>
          </template>

          <!-- Chunk settings -->
          <div class="pt-2 border-t border-gray-100 space-y-3">
            <p class="text-xs font-medium text-gray-600">Chunking</p>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-[10px] text-gray-500 mb-1">Chunk size (chars)</label>
                <input
                  v-model.number="chunkSize"
                  type="number"
                  min="64"
                  max="8192"
                  step="64"
                  class="w-full rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none"
                />
              </div>
              <div>
                <label class="block text-[10px] text-gray-500 mb-1">Overlap (chars)</label>
                <input
                  v-model.number="chunkOverlap"
                  type="number"
                  min="0"
                  max="1024"
                  step="32"
                  class="w-full rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none"
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Connector -->
      <div class="mt-12 flex flex-col items-center gap-1 text-gray-300">
        <svg
          class="h-5 w-5"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="2"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M13 7l5 5-5 5M6 7l5 5-5 5" />
        </svg>
      </div>

      <!-- Panel 3: Milvus Target -->
      <div class="flex-1 rounded-xl border border-gray-200 bg-white shadow-sm">
        <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
          <span
            class="flex h-6 w-6 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white"
            >3</span
          >
          <h2 class="text-sm font-semibold text-gray-900">Milvus Target</h2>
        </div>
        <div class="p-4 space-y-4">
          <p v-if="loadingEndpoints" class="text-xs text-gray-400">Loading endpoints…</p>
          <template v-else>
            <!-- No endpoints warning -->
            <div v-if="milvusEndpoints.length === 0" class="rounded-lg border border-amber-200 bg-amber-50 px-3 py-3 text-xs text-amber-700">
              No Milvus endpoints configured.
              <router-link to="/endpoints" class="underline font-medium">Add one</router-link>
              and tag it <code class="rounded bg-amber-100 px-1 font-mono">milvus</code>.
            </div>
            <template v-else>
              <!-- Endpoint picker -->
              <div>
                <label class="block text-xs font-medium text-gray-600 mb-1">Select Milvus endpoint</label>
                <select
                  v-model="selectedMilvusEndpointId"
                  class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none"
                >
                  <option value="">— choose —</option>
                  <option v-for="ep in milvusEndpoints" :key="ep.id" :value="ep.id">
                    {{ ep.id }} · {{ ep.url }}
                  </option>
                </select>
              </div>

              <!-- Placeholder when nothing selected -->
              <div
                v-if="!selectedMilvusEndpointId"
                class="rounded-lg border border-dashed border-gray-200 bg-gray-50 px-4 py-6 text-center"
              >
                <svg class="mx-auto mb-2 h-8 w-8 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round"
                    d="M4 7c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V7z" />
                  <path stroke-linecap="round" stroke-linejoin="round"
                    d="M4 13c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2z" />
                </svg>
                <p class="text-xs text-gray-400">Select an endpoint above to configure the vector store collection.</p>
              </div>

              <!-- MilvusConfig — only when endpoint is selected -->
              <MilvusConfig
                v-if="selectedMilvusEndpointId"
                :endpoint-id="selectedMilvusEndpointId"
                :model-value="milvusConfig"
                @update:model-value="milvusConfig = $event"
              />
            </template>
          </template>
        </div>
      </div>
    </div>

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
            <svg
              class="h-4 w-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              stroke-width="2"
            >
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

        <!-- Done badge -->
        <span
          v-if="pipelineDone"
          class="text-sm font-medium text-green-600 flex items-center gap-1"
        >
          <svg
            class="h-4 w-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            stroke-width="2"
          >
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
      <!-- Backdrop -->
      <div class="absolute inset-0 bg-black/40 backdrop-blur-sm" />

      <!-- Dialog -->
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
import MilvusConfig from '@/components/MilvusConfig.vue'
import { getEndpoints } from '@/api/endpoints'
import { runPipeline as apiRunPipeline, listPresets, savePreset, deletePreset } from '@/api/ingest'

// ---- Constants ------------------------------------------------------------
const LS_KEY = 'director_iscut_pipeline_draft'
const AUTOSAVE_DELAY = 800 // ms

// ---- State ----------------------------------------------------------------
const loadingEndpoints = ref(true)
const allEndpoints = ref([])

const sourceFiles  = ref([])
const uploadToken  = ref(null)
const serverPath   = ref('')
const libraryFileId = ref(null)

const selectedEndpointId = ref('')
const selectedMilvusEndpointId = ref('')
const chunkSize = ref(512)
const chunkOverlap = ref(64)

const milvusConfig = ref({ host: 'localhost', port: 19530, collection: '' })

const running = ref(false)
const logs = ref([])
const progress = ref({ stage: '', current: 0, total: 0 })
const pipelineDone = ref(false)
const pipelineError = ref(false)
const logPanel = ref(null)

// ---- Autosave -------------------------------------------------------------
const autosaving = ref(false)
let autosaveTimer = null

function buildDraft() {
  return {
    serverPath: serverPath.value,
    selectedEndpointId: selectedEndpointId.value,
    selectedMilvusEndpointId: selectedMilvusEndpointId.value,
    chunkSize: chunkSize.value,
    chunkOverlap: chunkOverlap.value,
    milvusConfig: { ...milvusConfig.value },
  }
}

function scheduleSave() {
  autosaving.value = true
  clearTimeout(autosaveTimer)
  autosaveTimer = setTimeout(() => {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(buildDraft()))
    } catch {
      // quota exceeded – ignore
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
    if (d.selectedEndpointId) selectedEndpointId.value = d.selectedEndpointId
    if (d.selectedMilvusEndpointId) selectedMilvusEndpointId.value = d.selectedMilvusEndpointId
    if (d.chunkSize) chunkSize.value = d.chunkSize
    if (d.chunkOverlap !== undefined) chunkOverlap.value = d.chunkOverlap
    if (d.milvusConfig) milvusConfig.value = { ...milvusConfig.value, ...d.milvusConfig }
  } catch {
    // malformed localStorage – ignore
  }
}

watch(
  [serverPath, selectedEndpointId, selectedMilvusEndpointId, chunkSize, chunkOverlap, milvusConfig],
  scheduleSave,
  { deep: true },
)

// ---- Presets --------------------------------------------------------------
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
      embedding_endpoint_id: selectedEndpointId.value || null,
      milvus_endpoint_id: selectedMilvusEndpointId.value || null,
      milvus_collection: milvusConfig.value.collection || null,
      milvus: { ...milvusConfig.value },
      chunk_config: { chunk_size: chunkSize.value, overlap: chunkOverlap.value },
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
  if (c.embedding_endpoint_id) selectedEndpointId.value = c.embedding_endpoint_id
  if (c.milvus_endpoint_id) selectedMilvusEndpointId.value = c.milvus_endpoint_id
  if (c.chunk_config) {
    chunkSize.value = c.chunk_config.chunk_size ?? 512
    chunkOverlap.value = c.chunk_config.overlap ?? 64
  }
  const collection = c.milvus_collection ?? c.milvus?.collection ?? ''
  milvusConfig.value = {
    host: c.milvus?.host ?? 'localhost',
    port: c.milvus?.port ?? 19530,
    collection,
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

// ---- Derived ----------------------------------------------------------------
const embeddingEndpoints = computed(() =>
  allEndpoints.value.filter((ep) => ep.capabilities?.includes('embedding')),
)

const milvusEndpoints = computed(() =>
  allEndpoints.value.filter((ep) => ep.tags?.includes('milvus')),
)

const selectedEndpoint = computed(
  () => embeddingEndpoints.value.find((ep) => ep.id === selectedEndpointId.value) ?? null,
)

const selectedMilvusEndpoint = computed(
  () => milvusEndpoints.value.find((ep) => ep.id === selectedMilvusEndpointId.value) ?? null,
)

const hasSource = computed(
  () => sourceFiles.value.length > 0 || serverPath.value.trim() || !!libraryFileId.value,
)

const validationErrors = computed(() => {
  const errors = []
  if (!hasSource.value)
    errors.push('Select a document source (upload files, enter a server path, or pick a library file).')
  if (!selectedEndpointId.value) errors.push('Choose an embedding endpoint.')
  if (!selectedMilvusEndpointId.value) errors.push('Choose a Milvus endpoint.')
  if (!milvusConfig.value.collection?.trim()) errors.push('Enter a Milvus collection name.')
  return errors
})

const canRun = computed(() => validationErrors.value.length === 0)

const progressPct = computed(() => {
  if (!progress.value.total) return 0
  return Math.round((progress.value.current / progress.value.total) * 100)
})

// ---- Lifecycle ----------------------------------------------------------------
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
    embedding_endpoint_id: selectedEndpointId.value,
    milvus_endpoint_id: selectedMilvusEndpointId.value || undefined,
    milvus_collection: milvusConfig.value.collection || undefined,
    milvus: selectedMilvusEndpointId.value ? undefined : { ...milvusConfig.value },
    chunk_config: { chunk_size: chunkSize.value, overlap: chunkOverlap.value },
  }

  if (serverPath.value.trim()) {
    config.server_path = serverPath.value.trim()
  } else if (libraryFileId.value) {
    config.library_file_ids = [libraryFileId.value]
  } else {
    config.file_names = sourceFiles.value.map((f) => f.name)
  }

  try {
    await apiRunPipeline(config, (event) => {
      logs.value.push(event)
      progress.value = {
        stage: event.stage,
        current: event.current,
        total: event.total,
      }
      if (event.stage === 'done') {
        pipelineDone.value = true
        running.value = false
      } else if (event.stage === 'error') {
        pipelineError.value = true
        running.value = false
      }
      nextTick(() => {
        if (logPanel.value) {
          logPanel.value.scrollTop = logPanel.value.scrollHeight
        }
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
