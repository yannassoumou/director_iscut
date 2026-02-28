<template>
  <div class="space-y-2">
    <label class="block text-sm font-medium text-gray-700">Modalities</label>
    <div class="flex flex-wrap gap-3">
      <label
        v-for="mod in modalities"
        :key="mod.value"
        class="inline-flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 transition"
        :class="modelValue.includes(mod.value)
          ? 'border-primary-500 bg-primary-50 text-primary-800'
          : 'border-gray-200 bg-white text-gray-600 hover:border-gray-300'"
      >
        <input
          type="checkbox"
          :value="mod.value"
          :checked="modelValue.includes(mod.value)"
          class="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
          @change="toggle(mod.value)"
        />
        <span>{{ mod.label }}</span>
      </label>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const modalities = [
  { value: 'text', label: 'Text' },
  { value: 'image', label: 'Image' },
  { value: 'video', label: 'Video' },
  { value: 'combined', label: 'Combined' },
]

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => ['text'],
  },
})

const emit = defineEmits(['update:modelValue'])

function toggle(value) {
  const next = props.modelValue.includes(value)
    ? props.modelValue.filter((v) => v !== value)
    : [...props.modelValue, value]
  if (next.length === 0) return
  emit('update:modelValue', next)
}
</script>
