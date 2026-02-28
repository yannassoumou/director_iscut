<template>
  <form class="space-y-4" @submit.prevent="submit">

    <!-- ── Command paste / import ── -->
    <div v-if="!editId" class="rounded-xl border border-dashed border-gray-300 bg-gray-50 p-4">
      <label for="cmd-input" class="mb-1.5 block text-sm font-medium text-gray-700">
        Paste a <code class="rounded bg-gray-200 px-1 text-xs">vllm serve</code> command to auto-fill
      </label>
      <textarea
        id="cmd-input"
        v-model="rawCommand"
        rows="3"
        class="w-full resize-none rounded-lg border border-gray-300 bg-white px-3 py-2 font-mono text-xs focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
        placeholder="vllm serve /path/to/model --host 0.0.0.0 --port 8888 ..."
        @input="onCommandInput"
      />
      <div v-if="parsedInfo" class="mt-2 flex flex-wrap gap-2">
        <span class="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs text-emerald-700">
          <svg class="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" /></svg>
          {{ parsedInfo }}
        </span>
      </div>
      <p v-if="parseError" class="mt-1.5 text-xs text-red-500">{{ parseError }}</p>
    </div>

    <div>
      <label for="ep-id" class="block text-sm font-medium text-gray-700">Endpoint ID</label>
      <input
        id="ep-id"
        v-model="form.id"
        type="text"
        required
        :disabled="!!editId"
        class="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 disabled:bg-gray-100"
        placeholder="e.g. my-vllm-1"
      />
    </div>
    <div>
      <label for="ep-url" class="block text-sm font-medium text-gray-700">URL</label>
      <input
        id="ep-url"
        v-model="form.url"
        type="url"
        required
        class="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500"
        placeholder="https://localhost:8000"
      />
    </div>
    <div>
      <label class="block text-sm font-medium text-gray-700">Capabilities</label>
      <div class="mt-2 flex flex-wrap gap-2">
        <label
          v-for="cap in capabilityOptions"
          :key="cap"
          class="inline-flex items-center gap-2 rounded-lg border px-3 py-2"
          :class="form.capabilities.includes(cap)
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-200'"
        >
          <input
            v-model="form.capabilities"
            type="checkbox"
            :value="cap"
            class="h-4 w-4 rounded text-primary-600"
          />
          <span class="text-sm">{{ cap }}</span>
        </label>
      </div>
    </div>
    <ModalitySelector v-model="form.modalities" />
    <div>
      <label for="ep-model" class="block text-sm font-medium text-gray-700">
        Model name
        <span class="ml-1 font-normal text-gray-400 text-xs">(sent in API requests)</span>
      </label>
      <input
        id="ep-model"
        v-model="form.model_name"
        type="text"
        class="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 font-mono text-sm shadow-sm focus:border-primary-500 focus:ring-primary-500"
        placeholder="e.g. Qwen3-VL-Embedding-2B"
      />
      <p class="mt-1 text-xs text-gray-400">
        Must match the model ID returned by <code class="rounded bg-gray-100 px-1">/v1/models</code> on the endpoint. Leave blank to use the Endpoint ID above.
      </p>
    </div>

    <div v-if="!editId">
      <label for="ep-source" class="block text-sm font-medium text-gray-700">Source</label>
      <select
        id="ep-source"
        v-model="form.source"
        class="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500"
      >
        <option value="vllm">vLLM</option>
        <option value="llama_cpp">llama.cpp</option>
        <option value="openai">OpenAI</option>
        <option value="milvus">Milvus</option>
      </select>
    </div>

    <!-- Tags -->
    <div>
      <label class="block text-sm font-medium text-gray-700">
        Tags
        <span class="ml-1 font-normal text-gray-400 text-xs">(optional, e.g. milvus)</span>
      </label>
      <div class="mt-2 flex flex-wrap gap-2">
        <label
          v-for="tag in knownTags"
          :key="tag.value"
          class="inline-flex items-center gap-2 rounded-lg border px-3 py-2 cursor-pointer select-none"
          :class="form.tags.includes(tag.value)
            ? 'border-violet-500 bg-violet-50'
            : 'border-gray-200 hover:border-gray-300'"
        >
          <input
            v-model="form.tags"
            type="checkbox"
            :value="tag.value"
            class="h-4 w-4 rounded text-violet-600"
          />
          <span class="text-sm">{{ tag.label }}</span>
        </label>
      </div>
      <input
        v-model="customTagInput"
        type="text"
        class="mt-2 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-primary-500 focus:ring-primary-500"
        placeholder="Add custom tag and press Enter"
        @keydown.enter.prevent="addCustomTag"
      />
      <div v-if="customTags.length" class="mt-2 flex flex-wrap gap-1.5">
        <span
          v-for="tag in customTags"
          :key="tag"
          class="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2.5 py-0.5 text-xs text-gray-700"
        >
          {{ tag }}
          <button type="button" class="ml-0.5 text-gray-400 hover:text-gray-600" @click="removeCustomTag(tag)">×</button>
        </span>
      </div>
    </div>

    <div class="flex gap-2 pt-2">
      <button
        type="submit"
        class="rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
      >
        {{ editId ? 'Update' : 'Create' }}
      </button>
      <button
        type="button"
        class="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
        @click="$emit('cancel')"
      >
        Cancel
      </button>
    </div>
  </form>
</template>

<script setup>
import { reactive, ref, watch, computed } from 'vue'
import ModalitySelector from '@/components/ModalitySelector.vue'

const capabilityOptions = ['chat', 'embedding', 'reranking']

const knownTags = [
  { value: 'milvus', label: 'milvus (vector store)' },
]

const props = defineProps({
  editId: { type: String, default: null },
  initial: { type: Object, default: null },
})

const emit = defineEmits(['submit', 'cancel'])

const form = reactive({
  id: '',
  url: '',
  capabilities: ['chat'],
  modalities: ['text'],
  source: 'openai',
  model_name: '',
  tags: [],
})

// Custom (non-predefined) tags management
const customTagInput = ref('')
const knownTagValues = knownTags.map((t) => t.value)
const customTags = computed(() => form.tags.filter((t) => !knownTagValues.includes(t)))

function addCustomTag() {
  const tag = customTagInput.value.trim().toLowerCase().replace(/\s+/g, '-')
  if (tag && !form.tags.includes(tag)) {
    form.tags.push(tag)
  }
  customTagInput.value = ''
}

function removeCustomTag(tag) {
  form.tags = form.tags.filter((t) => t !== tag)
}

// ── Command parser state ───────────────────────────────────────────────
const rawCommand = ref('')
const parsedInfo = ref('')
const parseError = ref('')

/**
 * Tokenize a shell-style command line, respecting quoted strings.
 * Returns an array of tokens.
 */
function tokenize(cmd) {
  const tokens = []
  let cur = ''
  let inQ = null
  for (const ch of cmd.trim()) {
    if (inQ) {
      if (ch === inQ) { inQ = null } else { cur += ch }
    } else if (ch === '"' || ch === "'") {
      inQ = ch
    } else if (/\s/.test(ch)) {
      if (cur) { tokens.push(cur); cur = '' }
    } else {
      cur += ch
    }
  }
  if (cur) tokens.push(cur)
  return tokens
}

/**
 * Extract named arg value after a flag like --port 8888 or --port=8888.
 */
function getArg(tokens, flag) {
  for (let i = 0; i < tokens.length; i++) {
    if (tokens[i] === flag && i + 1 < tokens.length) return tokens[i + 1]
    const eq = tokens[i].startsWith(flag + '=')
    if (eq) return tokens[i].slice(flag.length + 1)
  }
  return null
}

/**
 * Detect capabilities from model name + --runner flag.
 * --runner pooling → embedding or reranking based on name keywords.
 * Default (generate) → chat.
 */
function inferCapabilities(modelName, runner) {
  const n = modelName.toLowerCase()
  if (runner === 'pooling') {
    if (n.includes('rerank')) return ['reranking']
    if (n.includes('embed')) return ['embedding']
    // generic pooling model → embedding
    return ['embedding']
  }
  return ['chat']
}

/**
 * Detect modalities from model name keywords.
 * VL / Vision / visual / image / video in the name → multimodal.
 */
function inferModalities(modelName) {
  const n = modelName.toLowerCase()
  const isVision = /\bvl\b|vision|visual|image|llava|intern.*vl|qwen.*vl|phi.*vision|minicpm.*v/.test(n)
  const isVideo  = /video/.test(n)
  if (isVideo)  return ['text', 'image', 'video']
  if (isVision) return ['text', 'image']
  return ['text']
}

/**
 * Parse a vllm serve / llama-server / openai-proxy command and populate the form.
 */
function parseCommand(raw) {
  parseError.value = ''
  parsedInfo.value = ''

  const trimmed = raw.trim().replace(/\\\s*\n/g, ' ')   // join line continuations
  if (!trimmed) return

  const tokens = tokenize(trimmed)
  if (!tokens.length) return

  // ── vllm serve ────────────────────────────────────────────────────────
  const vllmIdx = tokens.findIndex((t, i) =>
    (t === 'vllm' || t.endsWith('/vllm')) && tokens[i + 1] === 'serve'
  )
  if (vllmIdx !== -1) {
    const modelPath = tokens[vllmIdx + 2]
    if (!modelPath || modelPath.startsWith('-')) {
      parseError.value = 'Could not find model path after "vllm serve"'
      return
    }
    const modelName = modelPath.split('/').filter(Boolean).pop() || modelPath
    const host   = getArg(tokens, '--host')   || 'localhost'
    const port   = getArg(tokens, '--port')   || '8000'
    const runner = getArg(tokens, '--runner') || 'generate'
    const displayHost = host === '0.0.0.0' ? 'localhost' : host

    form.source       = 'vllm'
    form.url          = `http://${displayHost}:${port}`
    form.id           = modelName.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
    form.model_name   = modelName          // preserve original casing for API calls
    form.capabilities = inferCapabilities(modelName, runner)
    form.modalities   = inferModalities(modelName)

    const extras = []
    const gpuMem = getArg(tokens, '--gpu-memory-utilization')
    const maxLen = getArg(tokens, '--max-model-len')
    if (gpuMem) extras.push(`GPU mem ${gpuMem}`)
    if (maxLen) extras.push(`max-len ${maxLen}`)
    parsedInfo.value = `vLLM · ${modelName}${extras.length ? ' · ' + extras.join(' · ') : ''}`
    return
  }

  // ── llama-server / llama.cpp ──────────────────────────────────────────
  const llamaIdx = tokens.findIndex(t =>
    t === 'llama-server' || t === 'llama.cpp' || t.endsWith('/llama-server')
  )
  if (llamaIdx !== -1) {
    const modelPath = getArg(tokens, '--model') || getArg(tokens, '-m') || ''
    const modelName = modelPath.split('/').filter(Boolean).pop() || 'llamacpp-model'
    const host = getArg(tokens, '--host') || 'localhost'
    const port = getArg(tokens, '--port') || '8080'
    const displayHost = host === '0.0.0.0' ? 'localhost' : host

    form.source       = 'llama_cpp'
    form.url          = `http://${displayHost}:${port}`
    form.id           = modelName.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
    form.model_name   = modelName
    form.capabilities = inferCapabilities(modelName, 'generate')
    form.modalities   = inferModalities(modelName)
    parsedInfo.value  = `llama.cpp · ${modelName}`
    return
  }

  parseError.value = 'Unrecognised command — paste a "vllm serve …" or "llama-server …" command'
}

function onCommandInput() {
  parseCommand(rawCommand.value)
}

// ── Sync form from parent (edit mode) ─────────────────────────────────
watch(
  () => props.initial,
  (val) => {
    if (!val) return
    form.id           = val.id           || ''
    form.url          = val.url          || ''
    form.capabilities = Array.isArray(val.capabilities) ? [...val.capabilities] : ['chat']
    form.modalities   = Array.isArray(val.modalities)   ? [...val.modalities]   : ['text']
    form.source       = val.source       || 'openai'
    form.model_name   = val.model_name   || ''
    form.tags         = Array.isArray(val.tags)         ? [...val.tags]         : []
  },
  { immediate: true }
)

function submit() {
  emit('submit', {
    id:           form.id,
    url:          form.url,
    capabilities: form.capabilities,
    modalities:   form.modalities,
    source:       form.source,
    model_name:   form.model_name || undefined,
    tags:         form.tags.length ? form.tags : [],
  })
}
</script>
