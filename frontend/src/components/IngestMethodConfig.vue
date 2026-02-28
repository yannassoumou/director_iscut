<template>
  <div class="space-y-4">
    <!-- Method selector -->
    <div class="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div class="flex items-center gap-2 border-b border-gray-100 px-4 py-3">
        <span
          class="flex h-6 w-6 items-center justify-center rounded-full bg-primary-600 text-xs font-bold text-white"
          >2</span
        >
        <h2 class="text-sm font-semibold text-gray-900">Ingest Method</h2>
      </div>
      <div class="p-4 space-y-3">
        <label class="block text-xs font-medium text-gray-600">Select method</label>
        <div class="grid gap-2">
          <label
            v-for="method in availableMethods"
            :key="method.key"
            class="flex items-start gap-3 rounded-lg border px-3 py-2.5 cursor-pointer transition"
            :class="
              selectedMethod === method.key
                ? 'border-primary-400 bg-primary-50'
                : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50'
            "
          >
            <input
              type="radio"
              :value="method.key"
              :checked="selectedMethod === method.key"
              class="mt-0.5 accent-primary-600"
              @change="$emit('update:method', method.key)"
            />
            <div class="min-w-0">
              <p class="text-sm font-medium text-gray-800">{{ method.label }}</p>
              <p class="text-xs text-gray-500 mt-0.5">{{ method.description }}</p>
            </div>
          </label>
        </div>

        <p v-if="loadingMethods" class="text-xs text-gray-400">Loading methods…</p>
        <p v-else-if="availableMethods.length === 0" class="text-xs text-amber-600">
          No ingestion methods available.
        </p>
      </div>
    </div>

    <!-- Per-method config — dynamic based on selectedMethod -->
    <EmbedMilvusConfig
      v-if="selectedMethod === 'embed_milvus'"
      :model-value="methodConfig"
      :all-endpoints="allEndpoints"
      :loading-endpoints="loadingEndpoints"
      @update:model-value="$emit('update:methodConfig', $event)"
    />

    <!--
      Future methods: add a v-else-if block here.
      Example:
        <ChromaConfig
          v-else-if="selectedMethod === 'chroma'"
          :model-value="methodConfig"
          @update:model-value="$emit('update:methodConfig', $event)"
        />
    -->
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listStrategies } from '@/api/ingest'
import EmbedMilvusConfig from '@/components/ingest_methods/EmbedMilvusConfig.vue'

const props = defineProps({
  selectedMethod: {
    type: String,
    default: 'embed_milvus',
  },
  methodConfig: {
    type: Object,
    default: () => ({}),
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

defineEmits(['update:method', 'update:methodConfig'])

// Human-readable metadata for each strategy key
const METHOD_META = {
  embed_milvus: {
    label: 'Embed → Milvus',
    description: 'Chunk text, embed via a local endpoint, insert vectors into Milvus.',
  },
  // Future entries added here as new strategies are registered
}

const backendStrategies = ref([])
const loadingMethods = ref(true)

onMounted(async () => {
  try {
    backendStrategies.value = await listStrategies()
  } catch {
    // Fall back to the known default so the UI still works offline
    backendStrategies.value = ['embed_milvus']
  } finally {
    loadingMethods.value = false
  }
})

const availableMethods = computed(() =>
  backendStrategies.value.map((key) => ({
    key,
    label: METHOD_META[key]?.label ?? key,
    description: METHOD_META[key]?.description ?? '',
  })),
)
</script>
