<template>
  <div class="space-y-4">
    <!-- Mode toggle -->
    <div class="flex rounded-lg border border-gray-200 bg-gray-50 p-1 gap-1">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        type="button"
        :class="[
          'flex-1 rounded-md px-3 py-1.5 text-xs font-medium transition',
          mode === tab.id
            ? 'bg-white shadow text-gray-900'
            : 'text-gray-500 hover:text-gray-700',
        ]"
        @click="switchMode(tab.id)"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- ── Browser upload ───────────────────────────────────────────────── -->
    <div v-if="mode === 'upload'" class="space-y-3">
      <div
        class="relative flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 px-4 py-8 text-center transition hover:border-primary-400 hover:bg-primary-50"
        :class="{ 'border-primary-400 bg-primary-50': dragging, 'opacity-60 pointer-events-none': uploading }"
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="onDrop"
      >
        <template v-if="uploading">
          <svg class="h-8 w-8 animate-spin text-primary-500" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
          </svg>
          <p class="text-sm text-gray-600">Uploading…</p>
        </template>
        <template v-else>
          <svg class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V7z" />
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 11v6M9 14l3-3 3 3" />
          </svg>
          <p class="text-sm text-gray-600">
            Drag &amp; drop a folder here, or
            <label class="cursor-pointer text-primary-600 underline underline-offset-2">
              browse
              <input
                ref="folderInput"
                type="file"
                webkitdirectory
                multiple
                class="sr-only"
                @change="onFolderSelect"
              />
            </label>
          </p>
          <p class="text-xs text-gray-400">Supports txt, md, pdf, code files, images</p>
        </template>
      </div>
      <p v-if="scanError" class="text-xs text-red-500">{{ scanError }}</p>
    </div>

    <!-- ── Server path ──────────────────────────────────────────────────── -->
    <div v-else-if="mode === 'path'" class="space-y-3">
      <div>
        <label class="block text-xs font-medium text-gray-600 mb-1">Absolute directory path</label>
        <div class="flex gap-2">
          <input
            v-model="serverPath"
            type="text"
            placeholder="/data/my-documents"
            class="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
            @keyup.enter="scanServerPath"
          />
          <button
            type="button"
            :disabled="!serverPath || scanning"
            class="rounded-lg bg-gray-700 px-3 py-2 text-xs font-medium text-white hover:bg-gray-800 disabled:opacity-40 transition"
            @click="scanServerPath"
          >
            {{ scanning ? 'Scanning…' : 'Scan' }}
          </button>
        </div>
      </div>
      <p v-if="scanError" class="text-xs text-red-500">{{ scanError }}</p>
    </div>

    <!-- ── From Library ─────────────────────────────────────────────────── -->
    <div v-else class="space-y-3">
      <!-- Search -->
      <div class="relative">
        <svg class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
        </svg>
        <input
          v-model="libSearch"
          type="text"
          placeholder="Search library…"
          class="w-full rounded-lg border border-gray-300 pl-8 pr-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
      </div>

      <!-- File list -->
      <div v-if="libLoading" class="flex justify-center py-6">
        <svg class="h-5 w-5 animate-spin text-gray-400" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
      </div>

      <div
        v-else-if="filteredLibFiles.length > 0"
        class="rounded-lg border border-gray-200 bg-white divide-y divide-gray-50 max-h-64 overflow-y-auto"
      >
        <button
          v-for="file in filteredLibFiles"
          :key="file.id"
          type="button"
          class="w-full flex items-center gap-3 px-3 py-2 text-left transition hover:bg-gray-50"
          :class="selectedLibFileId === file.id ? 'bg-primary-50 ring-1 ring-inset ring-primary-300' : ''"
          @click="selectLibFile(file)"
        >
          <!-- Thumbnail / badge -->
          <div class="shrink-0 w-8 h-8 rounded overflow-hidden flex items-center justify-center bg-gray-100">
            <img
              v-if="file.file_category === 'image'"
              :src="rawUrl(file.id)"
              :alt="file.name"
              class="w-full h-full object-cover"
              loading="lazy"
            />
            <span v-else class="text-[9px] font-bold uppercase text-gray-500">
              {{ file.name.split('.').pop()?.slice(0, 4) || '?' }}
            </span>
          </div>

          <!-- Meta -->
          <div class="flex-1 min-w-0">
            <p class="truncate text-xs font-medium text-gray-800" :title="file.name">{{ file.name }}</p>
            <p class="text-[10px] text-gray-400">{{ formatSize(file.size) }}</p>
          </div>

          <!-- Selected checkmark -->
          <svg
            v-if="selectedLibFileId === file.id"
            class="h-4 w-4 text-primary-600 shrink-0"
            fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"
          >
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </button>
      </div>

      <div v-else-if="!libLoading" class="rounded-lg border border-dashed border-gray-200 bg-gray-50 py-8 text-center">
        <p class="text-sm text-gray-400">
          {{ libSearch ? 'No files match your search' : 'No files in library yet' }}
        </p>
      </div>

      <!-- Selected file pill -->
      <div v-if="selectedLibFileId" class="flex items-center gap-2 rounded-lg border border-primary-200 bg-primary-50 px-3 py-2">
        <svg class="h-4 w-4 text-primary-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <span class="flex-1 truncate text-xs text-primary-800">{{ selectedLibFileName }}</span>
        <button
          type="button"
          class="text-primary-400 hover:text-primary-600 transition"
          @click="clearLibSelection"
        >
          <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <p v-if="scanError" class="text-xs text-red-500">{{ scanError }}</p>
    </div>

    <!-- ── Discovered file tree (upload + path modes) ────────────────────── -->
    <div v-if="files.length > 0 && mode !== 'library'" class="rounded-lg border border-gray-200 bg-white">
      <div class="flex items-center justify-between border-b border-gray-100 px-3 py-2">
        <span class="text-xs font-medium text-gray-700">
          {{ files.length }} file{{ files.length !== 1 ? 's' : '' }} discovered
        </span>
        <button
          type="button"
          class="text-xs text-gray-400 hover:text-gray-600"
          @click="clearFiles"
        >
          Clear
        </button>
      </div>
      <ul class="max-h-48 overflow-y-auto divide-y divide-gray-50">
        <li
          v-for="file in files.slice(0, 200)"
          :key="file.path"
          class="flex items-center gap-2 px-3 py-1.5"
        >
          <span
            :class="extColor(file.extension)"
            class="shrink-0 rounded px-1.5 py-0.5 text-[10px] font-mono font-semibold uppercase"
          >
            {{ file.extension.replace('.', '') || '?' }}
          </span>
          <span class="truncate text-xs text-gray-600" :title="file.path">{{ file.name }}</span>
          <span class="ml-auto shrink-0 text-[10px] text-gray-400">{{ formatSize(file.size_bytes) }}</span>
        </li>
      </ul>
      <p v-if="files.length > 200" class="px-3 py-1.5 text-xs text-gray-400">
        …and {{ files.length - 200 }} more
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { scanPath, uploadFiles } from '@/api/ingest'
import { listMedia, mediaRawUrl } from '@/api/media'

const props = defineProps({
  initialServerPath: {
    type: String,
    default: '',
  },
})

const emit = defineEmits([
  'update:files',
  'update:uploadToken',
  'update:serverPath',
  'update:libraryFileId',
])

const tabs = [
  { id: 'upload',  label: 'Browser Upload' },
  { id: 'path',    label: 'Server Path'    },
  { id: 'library', label: 'From Library'   },
]

// ── Common state ───────────────────────────────────────────────────────────
const mode       = ref(props.initialServerPath ? 'path' : 'upload')
const dragging   = ref(false)
const files      = ref([])
const serverPath = ref(props.initialServerPath || '')
const scanning   = ref(false)
const uploading  = ref(false)
const scanError  = ref('')
const folderInput = ref(null)

// ── Library state ──────────────────────────────────────────────────────────
const libFiles          = ref([])
const libLoading        = ref(false)
const libSearch         = ref('')
const selectedLibFileId = ref(null)
const selectedLibFileName = ref('')

// ── Watchers ───────────────────────────────────────────────────────────────
watch(files,      (val) => emit('update:files', val))
watch(serverPath, (val) => emit('update:serverPath', val))

// ── Mode switching ─────────────────────────────────────────────────────────
function switchMode(id) {
  mode.value = id
  if (id === 'library' && libFiles.value.length === 0) {
    loadLibrary()
  }
}

// ── Library ────────────────────────────────────────────────────────────────
async function loadLibrary() {
  libLoading.value = true
  scanError.value = ''
  try {
    const res = await listMedia()
    libFiles.value = res.files || []
  } catch (err) {
    scanError.value = err.response?.data?.detail || err.message || 'Failed to load library'
  } finally {
    libLoading.value = false
  }
}

const filteredLibFiles = computed(() => {
  const q = libSearch.value.toLowerCase()
  if (!q) return libFiles.value
  return libFiles.value.filter((f) => f.name.toLowerCase().includes(q))
})

function selectLibFile(file) {
  if (selectedLibFileId.value === file.id) {
    clearLibSelection()
    return
  }
  selectedLibFileId.value = file.id
  selectedLibFileName.value = file.name
  emit('update:libraryFileId', file.id)
}

function clearLibSelection() {
  selectedLibFileId.value = null
  selectedLibFileName.value = ''
  emit('update:libraryFileId', null)
}

function rawUrl(fileId) {
  return mediaRawUrl(fileId)
}

// ── Browser upload ─────────────────────────────────────────────────────────
async function onFolderSelect(event) {
  const selected = Array.from(event.target.files || [])
  await handleUpload(selected)
}

async function onDrop(event) {
  dragging.value = false
  const items = Array.from(event.dataTransfer?.items || [])
  const collected = []

  async function readEntry(entry) {
    if (entry.isFile) {
      await new Promise((resolve) => {
        entry.file((f) => {
          Object.defineProperty(f, 'webkitRelativePath', {
            value: entry.fullPath.replace(/^\//, ''),
            writable: false,
          })
          collected.push(f)
          resolve()
        })
      })
    } else if (entry.isDirectory) {
      const reader = entry.createReader()
      await new Promise((resolve) => {
        const readBatch = () => {
          reader.readEntries(async (entries) => {
            if (!entries.length) { resolve(); return }
            await Promise.all(entries.map(readEntry))
            readBatch()
          })
        }
        readBatch()
      })
    }
  }

  await Promise.all(
    items
      .filter((item) => item.kind === 'file')
      .map((item) => {
        const entry = item.webkitGetAsEntry?.()
        return entry ? readEntry(entry) : Promise.resolve()
      }),
  )

  if (collected.length > 0) {
    await handleUpload(collected)
  }
}

async function handleUpload(rawFiles) {
  if (!rawFiles.length) return
  uploading.value = true
  scanError.value = ''
  try {
    const result = await uploadFiles(rawFiles)
    files.value = result.files || []
    emit('update:uploadToken', result.token)
    if (!result.files?.length) {
      scanError.value = 'No supported files found. Accepted: txt, md, pdf, py, js, ts, jpg, png…'
    }
  } catch (err) {
    scanError.value = err.response?.data?.detail || err.message || 'Upload failed'
  } finally {
    uploading.value = false
  }
}

// ── Server path ────────────────────────────────────────────────────────────
async function scanServerPath() {
  if (!serverPath.value) return
  scanning.value = true
  scanError.value = ''
  files.value = []
  try {
    const result = await scanPath(serverPath.value)
    files.value = result.files || []
    emit('update:serverPath', serverPath.value)
  } catch (err) {
    scanError.value = err.response?.data?.detail || err.message || 'Scan failed'
  } finally {
    scanning.value = false
  }
}

function clearFiles() {
  files.value = []
  serverPath.value = ''
  if (folderInput.value) folderInput.value.value = ''
  emit('update:files', [])
  emit('update:uploadToken', null)
  emit('update:serverPath', '')
}

// ── Helpers ────────────────────────────────────────────────────────────────
function formatSize(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1048576).toFixed(1)} MB`
}

function extColor(ext) {
  const map = {
    '.pdf':  'bg-red-100 text-red-700',
    '.py':   'bg-blue-100 text-blue-700',
    '.js':   'bg-yellow-100 text-yellow-700',
    '.ts':   'bg-blue-100 text-blue-700',
    '.md':   'bg-purple-100 text-purple-700',
    '.txt':  'bg-gray-100 text-gray-600',
    '.jpg':  'bg-green-100 text-green-700',
    '.jpeg': 'bg-green-100 text-green-700',
    '.png':  'bg-green-100 text-green-700',
    '.webp': 'bg-green-100 text-green-700',
  }
  return map[ext] ?? 'bg-gray-100 text-gray-500'
}
</script>
