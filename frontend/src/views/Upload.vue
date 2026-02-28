<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex items-start justify-between gap-4">
      <div>
        <h1 class="text-xl font-semibold text-gray-900">Upload Documents</h1>
        <p class="mt-1 text-sm text-gray-500">
          Bring files into the pipeline by uploading from your browser or pointing to a server-side
          directory. Once your source is ready, head to
          <router-link to="/ingest" class="text-primary-600 underline underline-offset-2"
            >Ingest</router-link
          >
          to run a pipeline.
        </p>
      </div>

      <!-- Go to Ingest CTA -->
      <router-link
        v-if="hasSource"
        to="/ingest"
        class="shrink-0 flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-semibold text-white hover:bg-primary-700 transition"
      >
        <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M13 7l5 5-5 5M6 7l5 5-5 5" />
        </svg>
        Run Ingest
      </router-link>
    </div>

    <!-- Source panel -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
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
            d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V7z"
          />
        </svg>
        <h2 class="text-sm font-semibold text-gray-900">Document Source</h2>
      </div>
      <div class="p-4">
        <DocumentSource
          :initial-server-path="serverPath"
          @update:files="onFilesUpdate"
          @update:uploadToken="onTokenUpdate"
          @update:serverPath="onPathUpdate"
        />
      </div>
    </div>

    <!-- Summary card — shown once files are discovered -->
    <div
      v-if="hasSource"
      class="rounded-xl border border-primary-200 bg-primary-50 px-5 py-4 flex items-center justify-between gap-4"
    >
      <div class="flex items-center gap-3">
        <svg
          class="h-8 w-8 text-primary-500 shrink-0"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="1.5"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
        <div>
          <p class="text-sm font-semibold text-primary-800">
            <template v-if="sourceFiles.length">
              {{ sourceFiles.length }} file{{ sourceFiles.length !== 1 ? 's' : '' }} ready
            </template>
            <template v-else-if="serverPath">
              Server path ready: <code class="font-mono">{{ serverPath }}</code>
            </template>
          </p>
          <p class="text-xs text-primary-600 mt-0.5">
            Source is staged. Go to <strong>Ingest</strong> to configure and run a pipeline.
          </p>
        </div>
      </div>
      <router-link
        to="/ingest"
        class="shrink-0 rounded-lg bg-primary-600 px-4 py-2 text-sm font-semibold text-white hover:bg-primary-700 transition"
      >
        Ingest →
      </router-link>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import DocumentSource from '@/components/DocumentSource.vue'

const LS_KEY_PATH = 'director_iscut_upload_server_path'
const LS_KEY_TOKEN = 'director_iscut_upload_token'

const sourceFiles = ref([])
const uploadToken = ref(localStorage.getItem(LS_KEY_TOKEN) || null)
const serverPath = ref(localStorage.getItem(LS_KEY_PATH) || '')

const hasSource = computed(() => sourceFiles.value.length > 0 || serverPath.value.trim())

function onFilesUpdate(files) {
  sourceFiles.value = files
}

function onTokenUpdate(token) {
  uploadToken.value = token
  if (token) {
    localStorage.setItem(LS_KEY_TOKEN, token)
  } else {
    localStorage.removeItem(LS_KEY_TOKEN)
  }
}

function onPathUpdate(path) {
  serverPath.value = path
  if (path) {
    localStorage.setItem(LS_KEY_PATH, path)
  } else {
    localStorage.removeItem(LS_KEY_PATH)
  }
}
</script>
