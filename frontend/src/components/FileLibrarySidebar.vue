<template>
  <div class="flex flex-col h-full select-none">

    <!-- ── Header ─────────────────────────────────────────────────────── -->
    <div class="flex items-center justify-between px-3 py-2.5 border-b border-gray-200 bg-gray-50 shrink-0">
      <span class="text-xs font-semibold uppercase tracking-wide text-gray-500">File Library</span>
      <button
        type="button"
        class="flex items-center gap-1 rounded-md bg-primary-600 px-2 py-1 text-xs font-medium text-white hover:bg-primary-700 transition"
        @click="triggerUpload"
      >
        <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M12 12V4m0 0L8 8m4-4l4 4" />
        </svg>
        Upload
      </button>
      <input ref="fileInput" type="file" multiple class="sr-only" @change="onFileInputChange" />
    </div>

    <!-- ── Search ─────────────────────────────────────────────────────── -->
    <div class="px-3 py-2 border-b border-gray-200 shrink-0">
      <div class="relative">
        <svg class="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
        </svg>
        <input
          v-model="search"
          type="text"
          placeholder="Search files…"
          class="w-full rounded-md border border-gray-200 bg-white pl-7 pr-2 py-1.5 text-xs placeholder-gray-400 focus:border-primary-400 focus:outline-none focus:ring-1 focus:ring-primary-400"
        />
      </div>
    </div>

    <!-- ── Drop zone + file list ───────────────────────────────────────── -->
    <div
      class="flex-1 overflow-y-auto"
      :class="{ 'bg-primary-50 ring-2 ring-primary-300 ring-inset': dragging }"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="onDrop"
    >
      <!-- Upload hint when empty -->
      <div
        v-if="!loading && allFiles.length === 0"
        class="flex flex-col items-center justify-center gap-2 py-12 px-4 text-center"
      >
        <svg class="h-10 w-10 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1">
          <path stroke-linecap="round" stroke-linejoin="round" d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V7z" />
        </svg>
        <p class="text-xs text-gray-400">Drop files here or click Upload</p>
      </div>

      <!-- Loading spinner -->
      <div v-if="loading" class="flex justify-center py-8">
        <svg class="h-5 w-5 animate-spin text-gray-400" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
      </div>

      <!-- Upload progress bar -->
      <div v-if="uploading" class="mx-3 my-2 rounded-lg bg-primary-50 border border-primary-200 px-3 py-2">
        <div class="flex items-center justify-between mb-1">
          <span class="text-xs text-primary-700 font-medium">Uploading…</span>
          <span class="text-xs text-primary-500">{{ uploadProgress }}%</span>
        </div>
        <div class="h-1.5 rounded-full bg-primary-200 overflow-hidden">
          <div
            class="h-full rounded-full bg-primary-500 transition-all duration-300"
            :style="{ width: uploadProgress + '%' }"
          />
        </div>
      </div>

      <!-- Category groups -->
      <div v-for="group in filteredGroups" :key="group.key" class="border-b border-gray-100 last:border-b-0">
        <!-- Group header -->
        <button
          type="button"
          class="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-gray-50 transition"
          @click="toggleGroup(group.key)"
        >
          <svg
            class="h-3 w-3 text-gray-400 transition-transform duration-150 shrink-0"
            :class="{ 'rotate-90': expandedGroups[group.key] }"
            fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"
          >
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
          </svg>
          <span class="text-xs font-semibold text-gray-600">{{ group.label }}</span>
          <span class="ml-auto text-[10px] text-gray-400 bg-gray-100 rounded-full px-1.5 py-0.5">{{ group.files.length }}</span>
        </button>

        <!-- File items -->
        <transition name="expand">
          <ul v-if="expandedGroups[group.key]" class="pb-1">
            <li
              v-for="file in group.files"
              :key="file.id"
              class="group flex items-center gap-2 px-3 py-1.5 hover:bg-gray-50 transition"
            >
              <!-- File type icon / thumbnail -->
              <div class="shrink-0 w-7 h-7 rounded overflow-hidden flex items-center justify-center bg-gray-100">
                <img
                  v-if="file.file_category === 'image'"
                  :src="rawUrl(file.id)"
                  :alt="file.name"
                  class="w-full h-full object-cover"
                  loading="lazy"
                  @error="$event.target.style.display='none'"
                />
                <span v-else :class="extBadgeClass(file)" class="text-[9px] font-bold uppercase">
                  {{ extLabel(file) }}
                </span>
              </div>

              <!-- Name + meta -->
              <div class="flex-1 min-w-0">
                <p class="truncate text-xs text-gray-700 leading-tight" :title="file.name">{{ file.name }}</p>
                <p class="text-[10px] text-gray-400 leading-tight mt-0.5">{{ formatSize(file.size) }}</p>
              </div>

              <!-- Delete button (shown on hover) -->
              <button
                type="button"
                class="shrink-0 hidden group-hover:flex items-center justify-center h-5 w-5 rounded text-gray-400 hover:bg-red-50 hover:text-red-500 transition"
                title="Delete file"
                @click.stop="confirmDelete(file)"
              >
                <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </li>
          </ul>
        </transition>
      </div>

      <!-- No results for search -->
      <div v-if="!loading && allFiles.length > 0 && totalFiltered === 0" class="py-6 text-center">
        <p class="text-xs text-gray-400">No files match "{{ search }}"</p>
      </div>
    </div>

    <!-- ── Error toast ─────────────────────────────────────────────────── -->
    <div
      v-if="errorMsg"
      class="mx-3 mb-3 rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700 flex items-start gap-2"
    >
      <svg class="h-4 w-4 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
      <span>{{ errorMsg }}</span>
      <button type="button" class="ml-auto text-red-400 hover:text-red-600" @click="errorMsg = ''">×</button>
    </div>

    <!-- ── Delete confirmation modal ──────────────────────────────────── -->
    <teleport to="body">
      <div
        v-if="pendingDelete"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
        @click.self="pendingDelete = null"
      >
        <div class="bg-white rounded-xl shadow-xl p-5 w-80">
          <h3 class="text-sm font-semibold text-gray-900 mb-1">Delete file?</h3>
          <p class="text-xs text-gray-500 mb-4 break-all">{{ pendingDelete.name }}</p>
          <div class="flex gap-2 justify-end">
            <button
              type="button"
              class="px-3 py-1.5 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition"
              @click="pendingDelete = null"
            >
              Cancel
            </button>
            <button
              type="button"
              class="px-3 py-1.5 rounded-lg text-xs bg-red-600 text-white hover:bg-red-700 transition"
              @click="executeDelete"
            >
              Delete
            </button>
          </div>
        </div>
      </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { uploadToLibrary, listMedia, deleteMedia, mediaRawUrl } from '@/api/media'

// ── State ──────────────────────────────────────────────────────────────────

const allFiles    = ref([])
const loading     = ref(false)
const uploading   = ref(false)
const uploadProgress = ref(0)
const search      = ref('')
const dragging    = ref(false)
const errorMsg    = ref('')
const pendingDelete = ref(null)
const fileInput   = ref(null)

const expandedGroups = ref({
  document: true,
  image: true,
  video: true,
  other: false,
})

// ── Groups ─────────────────────────────────────────────────────────────────

const GROUPS = [
  { key: 'document', label: 'Documents' },
  { key: 'image',    label: 'Images'    },
  { key: 'video',    label: 'Videos'    },
  { key: 'other',    label: 'Other'     },
]

const filteredGroups = computed(() => {
  const q = search.value.toLowerCase()
  return GROUPS.map((g) => ({
    ...g,
    files: allFiles.value.filter(
      (f) =>
        f.file_category === g.key &&
        (!q || f.name.toLowerCase().includes(q)),
    ),
  })).filter((g) => g.files.length > 0)
})

const totalFiltered = computed(() =>
  filteredGroups.value.reduce((acc, g) => acc + g.files.length, 0),
)

// ── Lifecycle ──────────────────────────────────────────────────────────────

onMounted(fetchFiles)

async function fetchFiles() {
  loading.value = true
  try {
    const res = await listMedia()
    allFiles.value = res.files || []
  } catch (err) {
    errorMsg.value = err.response?.data?.detail || err.message || 'Failed to load files'
  } finally {
    loading.value = false
  }
}

// ── Upload ─────────────────────────────────────────────────────────────────

function triggerUpload() {
  fileInput.value?.click()
}

async function onFileInputChange(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  await handleUpload(files)
}

async function onDrop(event) {
  dragging.value = false
  const items = Array.from(event.dataTransfer?.items || [])
  const collected = []

  async function readEntry(entry) {
    if (entry.isFile) {
      await new Promise((resolve) => {
        entry.file((f) => { collected.push(f); resolve() })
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
      .filter((i) => i.kind === 'file')
      .map((i) => { const e = i.webkitGetAsEntry?.(); return e ? readEntry(e) : Promise.resolve() }),
  )

  if (collected.length) await handleUpload(collected)
}

async function handleUpload(files) {
  if (!files.length) return
  uploading.value = true
  uploadProgress.value = 10
  errorMsg.value = ''

  try {
    // Simulate incremental progress while waiting
    const tick = setInterval(() => {
      if (uploadProgress.value < 85) uploadProgress.value += 5
    }, 200)

    await uploadToLibrary(files)
    clearInterval(tick)
    uploadProgress.value = 100
    await fetchFiles()
  } catch (err) {
    errorMsg.value = err.response?.data?.detail || err.message || 'Upload failed'
  } finally {
    setTimeout(() => {
      uploading.value = false
      uploadProgress.value = 0
    }, 600)
  }
}

// ── Delete ─────────────────────────────────────────────────────────────────

function confirmDelete(file) {
  pendingDelete.value = file
}

async function executeDelete() {
  if (!pendingDelete.value) return
  const file = pendingDelete.value
  pendingDelete.value = null
  try {
    await deleteMedia(file.id)
    allFiles.value = allFiles.value.filter((f) => f.id !== file.id)
  } catch (err) {
    errorMsg.value = err.response?.data?.detail || err.message || 'Delete failed'
  }
}

// ── UI helpers ─────────────────────────────────────────────────────────────

function toggleGroup(key) {
  expandedGroups.value[key] = !expandedGroups.value[key]
}

function rawUrl(fileId) {
  return mediaRawUrl(fileId)
}

function formatSize(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1048576).toFixed(1)} MB`
}

function extLabel(file) {
  const ext = file.name.split('.').pop() || '?'
  return ext.slice(0, 4).toUpperCase()
}

const EXT_COLORS = {
  pdf:  'text-red-700',
  doc:  'text-blue-700',
  docx: 'text-blue-700',
  xls:  'text-green-700',
  xlsx: 'text-green-700',
  ppt:  'text-orange-700',
  pptx: 'text-orange-700',
  txt:  'text-gray-600',
  md:   'text-purple-700',
  json: 'text-yellow-700',
  py:   'text-blue-700',
  js:   'text-yellow-600',
  ts:   'text-blue-600',
  csv:  'text-teal-700',
  mp4:  'text-pink-700',
  mov:  'text-pink-700',
}

function extBadgeClass(file) {
  const ext = file.name.split('.').pop()?.toLowerCase() || ''
  return EXT_COLORS[ext] || 'text-gray-500'
}
</script>

<style scoped>
.expand-enter-active,
.expand-leave-active {
  transition: max-height 0.18s ease, opacity 0.18s ease;
  overflow: hidden;
  max-height: 600px;
}
.expand-enter-from,
.expand-leave-to {
  max-height: 0;
  opacity: 0;
}
</style>
