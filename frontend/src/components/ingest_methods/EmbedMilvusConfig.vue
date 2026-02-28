<template>
  <div class="space-y-4">
    <!-- Embedding endpoint panel -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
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
            :value="modelValue.embedding_endpoint_id"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none"
            @change="patch('embedding_endpoint_id', $event.target.value)"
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
                :value="modelValue.chunk_size"
                type="number"
                min="64"
                max="8192"
                step="64"
                class="w-full rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none"
                @input="patch('chunk_size', Number($event.target.value))"
              />
            </div>
            <div>
              <label class="block text-[10px] text-gray-500 mb-1">Overlap (chars)</label>
              <input
                :value="modelValue.chunk_overlap"
                type="number"
                min="0"
                max="1024"
                step="32"
                class="w-full rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-primary-500 focus:outline-none"
                @input="patch('chunk_overlap', Number($event.target.value))"
              />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Arrow connector -->
    <div class="flex justify-center text-gray-300">
      <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M12 5v14M5 12l7 7 7-7" />
      </svg>
    </div>

    <!-- Milvus target panel -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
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
          <div v-if="milvusEndpoints.length === 0" class="rounded-lg border border-amber-200 bg-amber-50 px-3 py-3 text-xs text-amber-700">
            No Milvus endpoints configured.
            <router-link to="/endpoints" class="underline font-medium">Add one</router-link>
            and tag it <code class="rounded bg-amber-100 px-1 font-mono">milvus</code>.
          </div>
          <template v-else>
            <div>
              <label class="block text-xs font-medium text-gray-600 mb-1"
                >Select Milvus endpoint</label
              >
              <select
                :value="modelValue.milvus_endpoint_id"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none"
                @change="patch('milvus_endpoint_id', $event.target.value)"
              >
                <option value="">— choose —</option>
                <option v-for="ep in milvusEndpoints" :key="ep.id" :value="ep.id">
                  {{ ep.id }} · {{ ep.url }}
                </option>
              </select>
            </div>

            <div
              v-if="!modelValue.milvus_endpoint_id"
              class="rounded-lg border border-dashed border-gray-200 bg-gray-50 px-4 py-6 text-center"
            >
              <svg
                class="mx-auto mb-2 h-8 w-8 text-gray-300"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                stroke-width="1.5"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M4 7c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V7z"
                />
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M4 13c0-1.1.9-2 2-2h12a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2z"
                />
              </svg>
              <p class="text-xs text-gray-400">
                Select an endpoint above to configure the vector store collection.
              </p>
            </div>

            <MilvusConfig
              v-if="modelValue.milvus_endpoint_id"
              :endpoint-id="modelValue.milvus_endpoint_id"
              :model-value="milvusConfigBlock"
              @update:model-value="patchMilvus"
            />
          </template>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import MilvusConfig from '@/components/MilvusConfig.vue'

const props = defineProps({
  /**
   * Config object for the embed_milvus method.
   * {
   *   embedding_endpoint_id: string,
   *   chunk_size: number,
   *   chunk_overlap: number,
   *   milvus_endpoint_id: string,
   *   milvus: { host, port, collection }
   * }
   */
  modelValue: {
    type: Object,
    required: true,
  },
  allEndpoints: {
    type: Array,
    default: () => [],
  },
  loadingEndpoints: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue'])

const embeddingEndpoints = computed(() =>
  props.allEndpoints.filter((ep) => ep.capabilities?.includes('embedding')),
)

const milvusEndpoints = computed(() =>
  props.allEndpoints.filter((ep) => ep.tags?.includes('milvus')),
)

const selectedEndpoint = computed(
  () => embeddingEndpoints.value.find((ep) => ep.id === props.modelValue.embedding_endpoint_id) ?? null,
)

const milvusConfigBlock = computed(() => props.modelValue.milvus ?? { host: 'localhost', port: 19530, collection: '' })

function patch(key, value) {
  emit('update:modelValue', { ...props.modelValue, [key]: value })
}

function patchMilvus(newMilvus) {
  emit('update:modelValue', { ...props.modelValue, milvus: newMilvus })
}
</script>
