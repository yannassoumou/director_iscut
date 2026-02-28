<template>
  <div class="space-y-4">

    <!-- Connection summary card -->
    <div class="rounded-lg border border-violet-100 bg-violet-50 px-4 py-3 flex items-start gap-3">
      <!-- Milvus icon -->
      <div class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-600 text-white shadow-sm">
        <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M4 7c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V7z" />
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M4 13c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2z" />
        </svg>
      </div>

      <div class="flex-1 min-w-0">
        <p class="text-xs font-semibold text-violet-900">
          {{ endpointId ? endpointId : (modelValue?.host || 'localhost') + ':' + (modelValue?.port || 19530) }}
        </p>
        <p class="mt-0.5 text-[11px] text-violet-600">
          {{ endpointId ? 'Endpoint-managed connection' : 'Direct host connection' }}
        </p>
      </div>

      <!-- Connection status badge -->
      <div class="shrink-0">
        <span
          v-if="connectionStatus === true"
          class="inline-flex items-center gap-1 rounded-full bg-green-100 px-2 py-0.5 text-[11px] font-medium text-green-700"
        >
          <span class="h-1.5 w-1.5 rounded-full bg-green-500"></span>
          Connected
        </span>
        <span
          v-else-if="connectionStatus === false"
          class="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-[11px] font-medium text-red-700"
        >
          <span class="h-1.5 w-1.5 rounded-full bg-red-500"></span>
          Unreachable
        </span>
        <span
          v-else
          class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2 py-0.5 text-[11px] font-medium text-gray-500"
        >
          <span class="h-1.5 w-1.5 rounded-full bg-gray-400"></span>
          Not tested
        </span>
      </div>
    </div>

    <!-- Test connection -->
    <div class="flex items-center gap-3">
      <button
        type="button"
        :disabled="testingConnection || !canTest"
        class="flex items-center gap-2 rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 shadow-sm hover:bg-gray-50 disabled:opacity-50 transition"
        @click="testConnection"
      >
        <svg
          v-if="testingConnection"
          class="h-3.5 w-3.5 animate-spin text-violet-500"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
        >
          <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
        </svg>
        <svg
          v-else
          class="h-3.5 w-3.5 text-violet-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          stroke-width="2"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
        {{ testingConnection ? 'Testing…' : 'Test connection' }}
      </button>

      <p v-if="connectionStatus === false" class="text-xs text-red-500">
        {{ connectionError || 'Could not connect' }}
      </p>
    </div>

    <div class="border-t border-gray-100 pt-4 space-y-3">
      <p class="text-xs font-semibold text-gray-700 flex items-center gap-1.5">
        <svg class="h-3.5 w-3.5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round"
            d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
        </svg>
        Collection
      </p>

      <!-- Pick from existing (shown after successful test) -->
      <template v-if="collections.length > 0">
        <div>
          <label class="block text-[11px] text-gray-500 mb-1">Pick an existing collection</label>
          <select
            v-model="collection"
            class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500"
            @change="emitUpdate"
          >
            <option value="">— create a new one —</option>
            <option v-for="col in collections" :key="col" :value="col">{{ col }}</option>
          </select>
        </div>

        <div class="flex items-center gap-2 text-[11px] text-gray-400">
          <div class="flex-1 h-px bg-gray-200"></div>
          <span>or type a new name</span>
          <div class="flex-1 h-px bg-gray-200"></div>
        </div>
      </template>

      <!-- Collection name input -->
      <div>
        <label class="block text-[11px] text-gray-500 mb-1">
          {{ collections.length > 0 ? 'New collection name' : 'Collection name' }}
          <span class="text-gray-400">(created automatically if it does not exist)</span>
        </label>
        <div class="relative">
          <input
            v-model="collection"
            type="text"
            placeholder="e.g. my_rag_collection"
            class="w-full rounded-lg border px-3 py-2 text-sm pr-8 focus:outline-none focus:ring-1 transition"
            :class="collection.trim()
              ? 'border-violet-400 bg-white focus:border-violet-500 focus:ring-violet-500'
              : 'border-gray-300 bg-white focus:border-violet-500 focus:ring-violet-500'"
            @input="emitUpdate"
          />
          <svg
            v-if="collection.trim()"
            class="absolute right-2.5 top-2.5 h-4 w-4 text-violet-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            stroke-width="2"
          >
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </div>
      </div>

      <!-- Summary chip when both ready -->
      <div
        v-if="connectionStatus === true && collection.trim()"
        class="rounded-lg bg-green-50 border border-green-200 px-3 py-2 flex items-center gap-2"
      >
        <svg class="h-4 w-4 text-green-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
        </svg>
        <p class="text-xs text-green-700">
          Ready — vectors will be stored in
          <code class="rounded bg-green-100 px-1 font-mono font-medium">{{ collection }}</code>
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { getMilvusStatus, getMilvusCollections } from '@/api/ingest'

const props = defineProps({
  endpointId: { type: String, default: null },
  modelValue: {
    type: Object,
    default: () => ({ host: 'localhost', port: 19530, collection: '' }),
  },
})

const emit = defineEmits(['update:modelValue'])

const collection = ref(props.modelValue?.collection || '')

watch(
  () => props.modelValue?.collection,
  (val) => { collection.value = val || '' },
)

const canTest = computed(() => !!props.endpointId || !!props.modelValue?.host)

function emitUpdate() {
  emit('update:modelValue', {
    ...(props.modelValue || {}),
    collection: collection.value,
  })
}

const testingConnection = ref(false)
const connectionStatus = ref(null)
const connectionError = ref('')
const collections = ref([])

// Reset status when endpoint changes
watch(() => props.endpointId, () => {
  connectionStatus.value = null
  connectionError.value = ''
  collections.value = []
})

async function testConnection() {
  testingConnection.value = true
  connectionStatus.value = null
  connectionError.value = ''
  collections.value = []

  try {
    if (props.endpointId) {
      await getMilvusStatus(null, null, props.endpointId)
      connectionStatus.value = true
      const data = await getMilvusCollections(null, null, props.endpointId)
      collections.value = data.collections || []
    } else {
      const h = props.modelValue?.host || 'localhost'
      const p = props.modelValue?.port || 19530
      await getMilvusStatus(h, p)
      connectionStatus.value = true
      const data = await getMilvusCollections(h, p)
      collections.value = data.collections || []
    }
  } catch (err) {
    connectionStatus.value = false
    connectionError.value = err.response?.data?.detail || err.message || 'Connection failed'
  } finally {
    testingConnection.value = false
  }
}
</script>
