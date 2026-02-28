<template>
  <div class="space-y-6">
    <h1 class="text-2xl font-bold text-gray-900">Dashboard</h1>
    <p class="text-gray-600">
      Director IS-CUT – LLM orchestration for chat, embedding, and rerank across multiple endpoints.
    </p>

    <div v-if="loading" class="rounded-xl border border-gray-200 bg-white p-8 text-center text-gray-500">
      Loading health status…
    </div>
    <div v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <div
        v-for="ep in endpoints"
        :key="ep.id"
        class="rounded-xl border border-gray-200 bg-white p-4 shadow-sm"
      >
        <div class="flex items-center justify-between">
          <div>
            <h3 class="font-semibold text-gray-900">{{ ep.id }}</h3>
            <p class="mt-0.5 truncate text-sm font-mono text-gray-500">{{ ep.url }}</p>
          </div>
          <HealthBadge :healthy="healthMap[ep.id]?.healthy" :loading="false" />
        </div>
        <div class="mt-2 flex flex-wrap gap-1">
          <span
            v-for="cap in ep.capabilities"
            :key="cap"
            class="rounded bg-gray-100 px-2 py-0.5 text-xs text-gray-600"
          >
            {{ cap }}
          </span>
        </div>
      </div>
    </div>

    <div v-if="!loading && endpoints.length === 0" class="rounded-xl border border-dashed border-gray-300 bg-gray-50 p-8 text-center text-gray-500">
      No endpoints configured. Add one from the Endpoints page.
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getEndpoints, getHealthEndpoints } from '@/api/endpoints'
import HealthBadge from '@/components/HealthBadge.vue'

const endpoints = ref([])
const healthMap = ref({})
const loading = ref(true)

onMounted(async () => {
  try {
    const [listRes, healthRes] = await Promise.all([
      getEndpoints(),
      getHealthEndpoints(),
    ])
    endpoints.value = listRes.endpoints || []
    healthMap.value = healthRes.endpoints || {}
  } catch (e) {
    console.error('Failed to load dashboard:', e)
    endpoints.value = []
    healthMap.value = {}
  } finally {
    loading.value = false
  }
})
</script>
