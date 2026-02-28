<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="flex items-center justify-between">
      <div class="flex items-center gap-3">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-600 text-white shadow-sm">
          <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round"
              d="M4 7c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V7z" />
            <path stroke-linecap="round" stroke-linejoin="round"
              d="M4 13c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2z" />
          </svg>
        </div>
        <div>
          <h1 class="text-xl font-semibold text-gray-900">Milvus</h1>
          <p class="text-xs text-gray-500">Vector store management</p>
        </div>
      </div>

      <!-- Open in new tab -->
      <a
        v-if="uiUrl"
        :href="uiUrl"
        target="_blank"
        rel="noopener"
        class="flex items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 shadow-sm hover:bg-gray-50 transition"
      >
        <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
        </svg>
        Open in new tab
      </a>
    </div>

    <!-- Config summary bar -->
    <div v-if="endpoint" class="flex flex-wrap items-center gap-3 rounded-xl border border-violet-100 bg-violet-50 px-4 py-3">
      <div class="flex items-center gap-2 text-xs text-violet-800">
        <span class="font-semibold">ID:</span>
        <code class="rounded bg-violet-100 px-1.5 py-0.5 font-mono text-violet-700">{{ endpoint.id }}</code>
      </div>
      <div class="h-3.5 w-px bg-violet-200" />
      <div class="flex items-center gap-2 text-xs text-violet-800">
        <span class="font-semibold">Service:</span>
        <code class="rounded bg-violet-100 px-1.5 py-0.5 font-mono text-violet-700">{{ endpoint.url }}</code>
      </div>
      <div class="h-3.5 w-px bg-violet-200" />
      <div class="flex items-center gap-2 text-xs text-violet-800">
        <span class="font-semibold">UI:</span>
        <code class="rounded bg-violet-100 px-1.5 py-0.5 font-mono text-violet-700">{{ uiUrl }}</code>
      </div>
      <div v-if="endpoint.tags?.length" class="ml-auto flex gap-1">
        <span
          v-for="tag in endpoint.tags"
          :key="tag"
          class="rounded-full bg-violet-200 px-2 py-0.5 text-[11px] font-medium text-violet-800"
        >{{ tag }}</span>
      </div>
    </div>

    <!-- Loading state -->
    <div v-if="loading" class="flex items-center justify-center py-20 text-sm text-gray-400">
      <svg class="mr-2 h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
      </svg>
      Loading Milvus endpoint…
    </div>

    <!-- No Milvus endpoint configured -->
    <div
      v-else-if="!endpoint"
      class="rounded-xl border border-dashed border-gray-300 bg-white px-6 py-16 text-center"
    >
      <div class="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-gray-100 text-gray-400">
        <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M4 7c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V7z" />
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M4 13c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2z" />
        </svg>
      </div>
      <p class="text-sm font-medium text-gray-700">No Milvus endpoint configured</p>
      <p class="mt-1 text-xs text-gray-400">
        Go to <router-link to="/endpoints" class="text-violet-600 hover:underline">Endpoints</router-link>
        and create one with the <code class="rounded bg-gray-100 px-1 font-mono">milvus</code> tag.
      </p>
    </div>

    <!-- No ui_url set -->
    <div
      v-else-if="!uiUrl"
      class="rounded-xl border border-dashed border-amber-300 bg-amber-50 px-6 py-12 text-center"
    >
      <p class="text-sm font-medium text-amber-800">No management UI URL configured</p>
      <p class="mt-1 text-xs text-amber-600">
        Edit the <code class="rounded bg-amber-100 px-1 font-mono">{{ endpoint.id }}</code> endpoint and set
        a <code class="rounded bg-amber-100 px-1 font-mono">ui_url</code> pointing to your Milvus UI
        (e.g. <code class="rounded bg-amber-100 px-1 font-mono">http://lenovo.tailfe1a8c.ts.net:8000</code>).
      </p>
    </div>

    <!-- Iframe (loads via same-origin proxy to bypass X-Frame-Options) -->
    <div v-else class="overflow-hidden rounded-xl border border-gray-200 shadow-sm" :style="{ height: frameHeight }">
      <iframe
        :src="proxyUrl"
        :title="`Milvus UI — ${endpoint.id}`"
        class="h-full w-full border-0"
        allow="clipboard-write"
        @load="frameLoaded = true"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getEndpoints } from '@/api/endpoints'

const loading = ref(true)
const endpoint = ref(null)
const frameLoaded = ref(false)

// Use the backend proxy so X-Frame-Options from the remote host is stripped.
// The direct ui_url is kept for the "Open in new tab" link.
const uiUrl = computed(() => endpoint.value?.ui_url || null)
const proxyUrl = computed(() => uiUrl.value ? '/milvus-proxy/' : null)

// Fill the viewport below the header (≈ 56 px header + 32 px top padding + config bar ~52 px + gap)
const frameHeight = computed(() => 'calc(100vh - 260px)')

onMounted(async () => {
  try {
    const data = await getEndpoints()
    const all = data.endpoints || []
    endpoint.value = all.find((ep) => ep.tags?.includes('milvus')) ?? null
  } catch {
    endpoint.value = null
  } finally {
    loading.value = false
  }
})
</script>
