<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium"
    :class="badgeClass"
  >
    <span class="h-1.5 w-1.5 rounded-full bg-current" />
    {{ label }}
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  healthy: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
})

const label = computed(() => {
  if (props.loading) return 'Checking…'
  return props.healthy ? 'Healthy' : 'Unhealthy'
})

const badgeClass = computed(() => {
  if (props.loading) return 'bg-amber-100 text-amber-800'
  return props.healthy
    ? 'bg-emerald-100 text-emerald-800'
    : 'bg-red-100 text-red-800'
})
</script>
