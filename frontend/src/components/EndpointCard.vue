<template>
  <div
    class="flex flex-col rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition hover:shadow-md"
  >
    <div class="flex flex-1 items-start justify-between gap-3">
      <div class="min-w-0 flex-1">
        <h3 class="truncate font-semibold text-gray-900">{{ endpoint.id }}</h3>
        <p class="mt-1 truncate text-sm text-gray-500 font-mono">{{ endpoint.url }}</p>
        <p class="mt-2 text-xs text-gray-500">
          {{ sourceLabel }} · {{ modalityLabel }}
        </p>
        <p v-if="endpoint.model_name" class="mt-0.5 truncate font-mono text-xs text-blue-600">
          {{ endpoint.model_name }}
        </p>
      </div>
      <HealthBadge :healthy="health?.healthy" :loading="healthLoading" />
    </div>
    <div class="mt-3 flex flex-wrap gap-1.5">
      <span
        v-for="cap in endpoint.capabilities"
        :key="cap"
        class="rounded bg-gray-100 px-2 py-0.5 text-xs text-gray-700"
      >
        {{ cap }}
      </span>
      <span
        v-for="tag in (endpoint.tags || [])"
        :key="'tag-' + tag"
        class="rounded bg-violet-100 px-2 py-0.5 text-xs font-medium text-violet-700"
      >
        {{ tag }}
      </span>
    </div>
    <!-- Models discovered via /v1/models health check -->
    <div v-if="hasModels" class="mt-2">
      <p class="mb-1 text-xs font-medium text-gray-500">Models</p>
      <div class="flex flex-wrap gap-1.5">
        <span
          v-for="model in health.models"
          :key="model"
          class="rounded bg-blue-50 px-2 py-0.5 text-xs font-mono text-blue-700"
        >
          {{ model }}
        </span>
      </div>
    </div>
    <!-- Health error message -->
    <p v-else-if="health && !health.healthy && health.error" class="mt-2 text-xs text-red-500 leading-relaxed">
      {{ health.error }}
    </p>
    <div class="mt-4 flex gap-2">
      <button
        type="button"
        class="rounded-lg bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700"
        @click="$emit('edit', endpoint)"
      >
        Edit
      </button>
      <button
        type="button"
        class="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50"
        @click="$emit('test', endpoint)"
      >
        Test
      </button>
      <button
        type="button"
        class="rounded-lg border border-red-200 bg-white px-3 py-1.5 text-sm text-red-600 hover:bg-red-50"
        @click="$emit('delete', endpoint)"
      >
        Delete
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import HealthBadge from '@/components/HealthBadge.vue'

const props = defineProps({
  endpoint: {
    type: Object,
    required: true,
  },
  health: {
    type: Object,
    default: null,
  },
  healthLoading: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['edit', 'test', 'delete'])

const hasModels = computed(() =>
  Array.isArray(props.health?.models) && props.health.models.length > 0
)

const sourceLabel = computed(() => {
  const s = props.endpoint.source || 'openai'
  if (s === 'llama_cpp') return 'llama.cpp'
  if (s === 'milvus') return 'Milvus'
  return s
})

const modalityLabel = computed(() => {
  const mods = props.endpoint.modalities || ['text']
  return mods.join(', ')
})
</script>
