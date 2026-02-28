<template>
  <!-- Backdrop -->
  <Teleport to="body">
    <div
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      @click.self="$emit('close')"
    >
      <div class="flex w-full max-w-2xl flex-col rounded-2xl bg-white shadow-xl max-h-[90vh]">
        <!-- Header -->
        <div class="flex items-center justify-between border-b border-gray-200 px-6 py-4">
          <div>
            <h2 class="text-lg font-semibold text-gray-900">Test endpoint</h2>
            <p class="text-sm font-mono text-gray-500 truncate max-w-xs">{{ endpoint.id }}</p>
          </div>
          <button
            type="button"
            class="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
            @click="$emit('close')"
          >
            <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>

        <!-- Scrollable body -->
        <div class="flex-1 overflow-y-auto px-6 py-5 space-y-5">
          <!-- Capability tabs -->
          <div class="flex gap-1 rounded-lg bg-gray-100 p-1">
            <button
              v-for="cap in capabilities"
              :key="cap"
              type="button"
              class="flex-1 rounded-md py-1.5 text-sm font-medium transition"
              :class="activeTab === cap
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-500 hover:text-gray-700'"
              @click="switchTab(cap)"
            >
              {{ CAP_LABELS[cap] ?? cap }}
            </button>
          </div>

          <!-- ───── CHAT ───── -->
          <template v-if="activeTab === 'chat'">
            <!-- Modality selector -->
            <div>
              <label class="mb-1.5 block text-sm font-medium text-gray-700">Modality</label>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="mod in modalities"
                  :key="mod"
                  type="button"
                  class="rounded-full border px-3 py-1 text-xs font-medium transition"
                  :class="chatModality === mod
                    ? 'border-primary-600 bg-primary-600 text-white'
                    : 'border-gray-300 text-gray-600 hover:border-primary-400'"
                  @click="chatModality = mod; clearMedia()"
                >
                  {{ mod }}
                </button>
              </div>
            </div>

            <!-- Image file picker -->
            <div v-if="needsImage">
              <label class="mb-1.5 block text-sm font-medium text-gray-700">Image file</label>
              <div
                class="flex items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 p-6 cursor-pointer hover:border-primary-400 transition"
                @click="imageInput?.click()"
                @dragover.prevent
                @drop.prevent="onImageDrop"
              >
                <div v-if="!imagePreview" class="text-center">
                  <svg class="mx-auto mb-2 h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
                  <p class="text-sm text-gray-500">Click or drag an image here</p>
                  <p class="text-xs text-gray-400 mt-1">JPEG, PNG, GIF, WEBP</p>
                </div>
                <div v-else class="flex flex-col items-center gap-2">
                  <img :src="imagePreview" class="max-h-40 max-w-full rounded-lg object-contain" />
                  <span class="text-xs text-gray-500">{{ imageFileName }}</span>
                  <button type="button" class="text-xs text-red-500 hover:underline" @click.stop="clearMedia">Remove</button>
                </div>
              </div>
              <div class="mt-2 flex items-center gap-2">
                <span class="text-xs text-gray-400">or</span>
                <button
                  type="button"
                  class="flex items-center gap-1 rounded-lg border border-gray-300 px-3 py-1 text-xs text-gray-600 hover:border-primary-400 hover:text-primary-700 transition"
                  @click="openLibrary('image')"
                >
                  <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" /></svg>
                  Select from library
                </button>
              </div>
              <input ref="imageInput" type="file" accept="image/*" class="hidden" @change="onImageChange" />
            </div>

            <!-- Video file picker -->
            <div v-if="needsVideo">
              <label class="mb-1.5 block text-sm font-medium text-gray-700">Video file</label>
              <div
                class="flex items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 p-6 cursor-pointer hover:border-primary-400 transition"
                @click="videoInput?.click()"
                @dragover.prevent
                @drop.prevent="onVideoDrop"
              >
                <div v-if="!videoFileName" class="text-center">
                  <svg class="mx-auto mb-2 h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M15 10l4.553-2.069A1 1 0 0121 8.82v6.36a1 1 0 01-1.447.89L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg>
                  <p class="text-sm text-gray-500">Click or drag a video here</p>
                  <p class="text-xs text-gray-400 mt-1">MP4, WEBM, MOV</p>
                </div>
                <div v-else class="flex flex-col items-center gap-2">
                  <svg class="h-10 w-10 text-primary-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M15 10l4.553-2.069A1 1 0 0121 8.82v6.36a1 1 0 01-1.447.89L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg>
                  <span class="text-xs text-gray-500">{{ videoFileName }}</span>
                  <button type="button" class="text-xs text-red-500 hover:underline" @click.stop="clearMedia">Remove</button>
                </div>
              </div>
              <div class="mt-2 flex items-center gap-2">
                <span class="text-xs text-gray-400">or</span>
                <button
                  type="button"
                  class="flex items-center gap-1 rounded-lg border border-gray-300 px-3 py-1 text-xs text-gray-600 hover:border-primary-400 hover:text-primary-700 transition"
                  @click="openLibrary('video')"
                >
                  <svg class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" /></svg>
                  Select from library
                </button>
              </div>
              <input ref="videoInput" type="file" accept="video/*" class="hidden" @change="onVideoChange" />
            </div>

            <!-- Text message -->
            <div>
              <label class="mb-1.5 block text-sm font-medium text-gray-700">
                {{ needsImage || needsVideo ? 'Prompt (optional)' : 'Message' }}
              </label>
              <textarea
                v-model="chatMessage"
                rows="3"
                class="w-full resize-none rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                placeholder="Enter your message…"
              />
            </div>
          </template>

          <!-- ───── EMBEDDING ───── -->
          <template v-if="activeTab === 'embedding'">
            <template v-if="supportsImageEmbed">
              <label class="block text-sm font-medium text-gray-700">Inputs to embed</label>
              <p class="mb-2 text-xs text-gray-500">Each item can be text, image, or both.</p>
              <div class="space-y-3">
                <div
                  v-for="(item, i) in embedItems"
                  :key="i"
                  class="rounded-xl border border-gray-200 bg-gray-50 p-3 space-y-2"
                >
                  <div class="flex items-center justify-between">
                    <span class="text-xs font-semibold text-gray-500 uppercase tracking-wide">Item {{ i + 1 }}</span>
                    <button
                      v-if="embedItems.length > 1"
                      type="button"
                      class="text-xs text-red-400 hover:text-red-600"
                      @click="removeEmbedItem(i)"
                    >Remove</button>
                  </div>
                  <div>
                    <div
                      v-if="!item.image_preview"
                      class="flex flex-wrap items-center gap-2 rounded-lg border border-dashed border-gray-300 bg-white px-3 py-2 text-xs text-gray-500"
                    >
                      <button
                        type="button"
                        class="flex items-center gap-1 hover:text-primary-600 transition cursor-pointer"
                        @click="triggerEmbedImageInput(i)"
                        @dragover.prevent
                        @drop.prevent="e => onEmbedImageDrop(e, i)"
                      >
                        <svg class="h-4 w-4 shrink-0 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
                        Upload image
                      </button>
                      <span class="text-gray-300">|</span>
                      <button
                        type="button"
                        class="text-primary-600 hover:underline"
                        @click="openLibrary('image', i)"
                      >Select from library</button>
                    </div>
                    <div v-else class="flex items-center gap-3 rounded-lg border border-gray-200 bg-white px-3 py-2">
                      <img :src="item.image_preview" class="h-10 w-10 rounded object-cover shrink-0" />
                      <span class="flex-1 truncate text-xs text-gray-500">{{ item.image_name }}</span>
                      <button type="button" class="text-xs text-red-400 hover:text-red-600 shrink-0" @click.stop="clearEmbedImage(i)">Remove</button>
                    </div>
                    <input
                      :ref="el => { embedImageInputs[i] = el }"
                      type="file"
                      accept="image/*"
                      class="hidden"
                      @change="e => onEmbedImageChange(e, i)"
                    />
                  </div>
                  <input
                    v-model="item.text"
                    type="text"
                    class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                    placeholder="Text (optional)…"
                  />
                </div>
              </div>
              <button
                type="button"
                class="mt-2 text-xs text-primary-600 hover:underline"
                @click="embedItems.push({ text: '', image_b64: null, image_mime: 'image/jpeg', image_preview: null, image_name: '' })"
              >+ Add item</button>
            </template>

            <template v-else>
              <div>
                <label class="mb-1.5 block text-sm font-medium text-gray-700">Texts to embed</label>
                <div class="space-y-2">
                  <div v-for="(_, i) in embedTexts" :key="i" class="flex gap-2">
                    <input
                      v-model="embedTexts[i]"
                      type="text"
                      class="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                      :placeholder="`Text ${i + 1}…`"
                    />
                    <button
                      v-if="embedTexts.length > 1"
                      type="button"
                      class="rounded-lg border border-red-200 px-2 py-1 text-xs text-red-500 hover:bg-red-50"
                      @click="embedTexts.splice(i, 1)"
                    >✕</button>
                  </div>
                </div>
                <button
                  type="button"
                  class="mt-2 text-xs text-primary-600 hover:underline"
                  @click="embedTexts.push('')"
                >+ Add text</button>
              </div>
            </template>
          </template>

          <!-- ───── RERANKING ───── -->
          <template v-if="activeTab === 'reranking'">
            <div>
              <label class="mb-1.5 block text-sm font-medium text-gray-700">Query</label>
              <input
                v-model="rerankQuery"
                type="text"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                placeholder="Enter search query…"
              />
            </div>
            <div>
              <label class="mb-1.5 block text-sm font-medium text-gray-700">Documents</label>
              <div class="space-y-2">
                <div v-for="(_, i) in rerankDocs" :key="i" class="flex gap-2">
                  <textarea
                    v-model="rerankDocs[i]"
                    rows="2"
                    class="flex-1 resize-none rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                    :placeholder="`Document ${i + 1}…`"
                  />
                  <button
                    v-if="rerankDocs.length > 1"
                    type="button"
                    class="self-start rounded-lg border border-red-200 px-2 py-1 text-xs text-red-500 hover:bg-red-50"
                    @click="rerankDocs.splice(i, 1)"
                  >✕</button>
                </div>
              </div>
              <button
                type="button"
                class="mt-2 text-xs text-primary-600 hover:underline"
                @click="rerankDocs.push('')"
              >+ Add document</button>
            </div>
          </template>

          <!-- Error -->
          <div v-if="errorMsg" class="flex items-start gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
            <span class="flex-1 break-all">{{ errorMsg }}</span>
            <button
              type="button"
              class="shrink-0 rounded p-1 hover:bg-red-100 transition"
              :title="errorCopied ? 'Copied!' : 'Copy error'"
              @click="copyError"
            >
              <svg v-if="!errorCopied" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-4 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              <svg v-else class="h-4 w-4 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
              </svg>
            </button>
          </div>

          <!-- ───── RESULTS ───── -->
          <div v-if="result" class="rounded-xl border border-gray-200 bg-gray-50 p-4">
            <div class="mb-2 flex items-center justify-between">
              <p class="text-xs font-semibold uppercase tracking-wide text-gray-500">Result</p>
              <span class="rounded-full bg-emerald-100 px-2 py-0.5 text-xs text-emerald-700">
                model: {{ result.model_used }}
              </span>
            </div>

            <template v-if="activeTab === 'chat'">
              <p class="whitespace-pre-wrap text-sm text-gray-800">{{ result.response }}</p>
            </template>

            <template v-if="activeTab === 'embedding'">
              <div v-for="(emb, i) in result.embeddings" :key="i" class="mb-3">
                <p class="mb-1 text-xs font-medium text-gray-600">
                  Vector {{ i + 1 }} — {{ emb.length }} dimensions
                </p>
                <p class="font-mono text-xs text-gray-500 break-all">
                  [{{ emb.slice(0, 8).map(v => v.toFixed(5)).join(', ') }}{{ emb.length > 8 ? ', …' : '' }}]
                </p>
              </div>
            </template>

            <template v-if="activeTab === 'reranking'">
              <ol class="space-y-2">
                <li
                  v-for="(item, i) in result.results"
                  :key="i"
                  class="flex items-start gap-3 rounded-lg border border-gray-200 bg-white px-3 py-2"
                >
                  <span class="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary-100 text-xs font-bold text-primary-700">
                    {{ i + 1 }}
                  </span>
                  <div class="min-w-0 flex-1">
                    <p class="text-sm text-gray-800 break-words">{{ item.document }}</p>
                  </div>
                  <span class="shrink-0 rounded-full bg-gray-100 px-2 py-0.5 text-xs font-mono text-gray-600">
                    {{ typeof item.score === 'number' ? item.score.toFixed(4) : item.score }}
                  </span>
                </li>
              </ol>
            </template>
          </div>
        </div>

        <!-- Footer -->
        <div class="flex justify-end gap-3 border-t border-gray-200 px-6 py-4">
          <button
            type="button"
            class="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
            @click="$emit('close')"
          >
            Close
          </button>
          <button
            type="button"
            class="flex items-center gap-2 rounded-lg bg-primary-600 px-5 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
            :disabled="loading || !canRun"
            @click="runTest"
          >
            <svg v-if="loading" class="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
            {{ loading ? 'Running…' : 'Run test' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ───── Media Library Picker overlay ───── -->
    <div
      v-if="libraryOpen"
      class="fixed inset-0 z-[60] flex items-center justify-center bg-black/60 p-4"
      @click.self="libraryOpen = false"
    >
      <div class="flex w-full max-w-2xl flex-col rounded-2xl bg-white shadow-2xl max-h-[80vh]">
        <!-- Library header -->
        <div class="flex items-center justify-between border-b border-gray-200 px-5 py-3">
          <div>
            <h3 class="font-semibold text-gray-900">Media Library</h3>
            <p class="text-xs text-gray-500 mt-0.5">
              Reuse a previously uploaded {{ libraryFilter }} — or upload a new one
            </p>
          </div>
          <button
            type="button"
            class="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100"
            @click="libraryOpen = false"
          >
            <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>

        <!-- Upload-new row -->
        <div class="border-b border-gray-100 px-5 py-3">
          <button
            type="button"
            class="flex w-full items-center justify-center gap-2 rounded-lg border-2 border-dashed border-primary-300 bg-primary-50 px-4 py-2.5 text-sm font-medium text-primary-700 hover:bg-primary-100 transition disabled:opacity-60"
            :disabled="libraryUploading"
            @click="libraryInput?.click()"
          >
            <svg v-if="!libraryUploading" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" /></svg>
            <svg v-else class="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" /><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" /></svg>
            {{ libraryUploading ? 'Uploading…' : `Upload new ${libraryFilter} to library` }}
          </button>
          <input
            ref="libraryInput"
            type="file"
            :accept="libraryFilter === 'image' ? 'image/*' : 'video/*'"
            class="hidden"
            @change="onLibraryUpload"
          />
        </div>

        <!-- File grid -->
        <div class="flex-1 overflow-y-auto p-4">
          <div v-if="libraryLoading" class="flex items-center justify-center py-12 text-sm text-gray-400">
            <svg class="mr-2 h-5 w-5 animate-spin" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" /><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" /></svg>
            Loading library…
          </div>

          <p v-else-if="filteredLibrary.length === 0" class="py-12 text-center text-sm text-gray-400">
            No {{ libraryFilter }}s saved yet. Upload one above.
          </p>

          <div v-else class="grid grid-cols-3 sm:grid-cols-4 gap-3">
            <button
              v-for="file in filteredLibrary"
              :key="file.id"
              type="button"
              class="group relative flex flex-col items-center gap-1 rounded-xl border-2 border-transparent bg-gray-50 p-2 hover:border-primary-400 hover:bg-primary-50 transition text-left"
              @click="selectFromLibrary(file)"
            >
              <!-- Thumbnail / icon -->
              <div class="relative h-20 w-full overflow-hidden rounded-lg bg-gray-200 flex items-center justify-center">
                <img
                  v-if="file.media_type === 'image'"
                  :src="getMediaRawUrl(file.id)"
                  class="h-full w-full object-cover"
                  :alt="file.name"
                />
                <svg v-else class="h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M15 10l4.553-2.069A1 1 0 0121 8.82v6.36a1 1 0 01-1.447.89L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                <!-- Delete button -->
                <button
                  type="button"
                  class="absolute right-1 top-1 hidden rounded-full bg-red-500 p-0.5 text-white group-hover:flex items-center justify-center"
                  title="Delete from library"
                  @click.stop="deleteFromLibrary(file.id)"
                >
                  <svg class="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12" /></svg>
                </button>
              </div>
              <span class="w-full truncate text-center text-xs text-gray-600 px-1">{{ file.name }}</span>
              <span class="text-xs text-gray-400">{{ formatSize(file.size) }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { chat, embedding, rerank } from '@/api/endpoints'
import { uploadToLibrary, listMedia, getMediaB64, deleteMedia, mediaRawUrl } from '@/api/media'

const props = defineProps({
  endpoint: {
    type: Object,
    required: true,
  },
})
defineEmits(['close'])

const CAP_LABELS = { chat: 'Chat', embedding: 'Embedding', reranking: 'Reranking' }

// ── Derived from endpoint ──────────────────────────────────────────────
const capabilities = computed(() => props.endpoint.capabilities || [])
const modalities   = computed(() => props.endpoint.modalities   || ['text'])

// ── Tab state ──────────────────────────────────────────────────────────
const activeTab = ref(capabilities.value[0] ?? 'chat')

function switchTab(cap) {
  activeTab.value = cap
  result.value = null
  errorMsg.value = ''
  errorCopied.value = false
}

// ── Chat state ─────────────────────────────────────────────────────────
const chatModality  = ref(modalities.value[0] ?? 'text')
const chatMessage   = ref('')
const imagePreview  = ref(null)
const imageFileName = ref('')
const imageMime     = ref('image/jpeg')
const imageB64      = ref(null)
const videoFileName = ref('')
const videoMime     = ref('video/mp4')
const videoB64      = ref(null)

const imageInput = ref(null)
const videoInput = ref(null)

const needsImage = computed(() =>
  chatModality.value === 'image' || chatModality.value === 'combined'
)
const needsVideo = computed(() =>
  chatModality.value === 'video' || chatModality.value === 'combined'
)

watch(() => props.endpoint, () => {
  chatModality.value = modalities.value[0] ?? 'text'
  clearMedia()
})

function clearMedia() {
  imagePreview.value = null
  imageFileName.value = ''
  imageB64.value = null
  videoFileName.value = ''
  videoB64.value = null
}

function readFileAsB64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      const raw = e.target.result
      resolve(raw.split(',')[1] ?? raw)
    }
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
}

async function onImageChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  imageMime.value = file.type || 'image/jpeg'
  imageFileName.value = file.name
  imageB64.value = await readFileAsB64(file)
  imagePreview.value = URL.createObjectURL(file)
  e.target.value = ''
  saveToLibrary(file)
}

async function onVideoDrop(e) {
  const file = e.dataTransfer?.files?.[0]
  if (file) await loadVideo(file)
}

async function onImageDrop(e) {
  const file = e.dataTransfer?.files?.[0]
  if (file) {
    imageMime.value = file.type || 'image/jpeg'
    imageFileName.value = file.name
    imageB64.value = await readFileAsB64(file)
    imagePreview.value = URL.createObjectURL(file)
    saveToLibrary(file)
  }
}

async function onVideoChange(e) {
  const file = e.target.files?.[0]
  if (file) await loadVideo(file)
  e.target.value = ''
}

async function loadVideo(file) {
  videoMime.value = file.type || 'video/mp4'
  videoFileName.value = file.name
  videoB64.value = await readFileAsB64(file)
  saveToLibrary(file)
}

// ── Embedding state ────────────────────────────────────────────────────
const supportsImageEmbed = computed(() =>
  modalities.value.includes('image') || modalities.value.includes('combined')
)

const embedTexts = ref([''])
const embedItems = ref([{ text: '', image_b64: null, image_mime: 'image/jpeg', image_preview: null, image_name: '' }])
const embedImageInputs = ref([])

function triggerEmbedImageInput(i) {
  embedImageInputs.value[i]?.click()
}

function clearEmbedImage(i) {
  const item = embedItems.value[i]
  if (item) {
    item.image_b64 = null
    item.image_preview = null
    item.image_name = ''
    item.image_mime = 'image/jpeg'
  }
}

function removeEmbedItem(i) {
  embedItems.value.splice(i, 1)
}

async function onEmbedImageChange(e, i) {
  const file = e.target.files?.[0]
  if (file) await loadEmbedImage(file, i)
  e.target.value = ''
}

async function onEmbedImageDrop(e, i) {
  const file = e.dataTransfer?.files?.[0]
  if (file) await loadEmbedImage(file, i)
}

async function loadEmbedImage(file, i) {
  const item = embedItems.value[i]
  if (!item) return
  item.image_mime = file.type || 'image/jpeg'
  item.image_name = file.name
  item.image_b64 = await readFileAsB64(file)
  item.image_preview = URL.createObjectURL(file)
  saveToLibrary(file)
}

// ── Rerank state ───────────────────────────────────────────────────────
const rerankQuery = ref('')
const rerankDocs  = ref(['', ''])

// ── Shared state ───────────────────────────────────────────────────────
const loading     = ref(false)
const errorMsg    = ref('')
const errorCopied = ref(false)
const result      = ref(null)

async function copyError() {
  try {
    await navigator.clipboard.writeText(errorMsg.value)
    errorCopied.value = true
    setTimeout(() => { errorCopied.value = false }, 2000)
  } catch {
    // clipboard not available
  }
}

const canRun = computed(() => {
  if (activeTab.value === 'chat') {
    if (needsImage.value && !imageB64.value) return false
    if (needsVideo.value && !videoB64.value) return false
    if (!needsImage.value && !needsVideo.value && !chatMessage.value.trim()) return false
    return true
  }
  if (activeTab.value === 'embedding') {
    if (supportsImageEmbed.value) {
      return embedItems.value.some(item => item.text.trim() || item.image_b64)
    }
    return embedTexts.value.some(t => t.trim())
  }
  if (activeTab.value === 'reranking') {
    return rerankQuery.value.trim() && rerankDocs.value.some(d => d.trim())
  }
  return false
})

async function runTest() {
  errorMsg.value = ''
  errorCopied.value = false
  result.value = null
  loading.value = true
  try {
    if (activeTab.value === 'chat') {
      result.value = await chat({
        message: chatMessage.value,
        modality: chatModality.value,
        endpoint_id: props.endpoint.id,
        image_b64: imageB64.value ?? undefined,
        image_mime: imageB64.value ? imageMime.value : undefined,
        video_b64: videoB64.value ?? undefined,
        video_mime: videoB64.value ? videoMime.value : undefined,
      })
    } else if (activeTab.value === 'embedding') {
      if (supportsImageEmbed.value) {
        const validItems = embedItems.value.filter(item => item.text.trim() || item.image_b64)
        result.value = await embedding({
          inputs: validItems.map(item => ({
            text: item.text.trim() || undefined,
            image_b64: item.image_b64 || undefined,
            image_mime: item.image_b64 ? item.image_mime : undefined,
          })),
          modality: 'image',
          endpoint_id: props.endpoint.id,
        })
      } else {
        result.value = await embedding({
          texts: embedTexts.value.filter(t => t.trim()),
          modality: 'text',
          endpoint_id: props.endpoint.id,
        })
      }
    } else if (activeTab.value === 'reranking') {
      result.value = await rerank({
        query: rerankQuery.value,
        documents: rerankDocs.value.filter(d => d.trim()),
        endpoint_id: props.endpoint.id,
      })
    }
  } catch (e) {
    errorMsg.value = e.response?.data?.detail || e.message || 'Request failed'
  } finally {
    loading.value = false
  }
}

// ── Media Library ──────────────────────────────────────────────────────
const libraryOpen        = ref(false)
const libraryLoading     = ref(false)
const libraryUploading   = ref(false)
const libraryFiles       = ref([])
const libraryFilter      = ref('image')   // 'image' | 'video'
const libraryTargetIndex = ref(null)      // embed item index, or null for main chat picker
const libraryInput       = ref(null)

const filteredLibrary = computed(() =>
  libraryFiles.value.filter(f => f.media_type === libraryFilter.value)
)

function getMediaRawUrl(fileId) {
  return mediaRawUrl(fileId)
}

async function openLibrary(mediaType, embedIndex = null) {
  libraryFilter.value = mediaType
  libraryTargetIndex.value = embedIndex
  libraryOpen.value = true
  libraryLoading.value = true
  try {
    const { files } = await listMedia()
    libraryFiles.value = files
  } catch {
    libraryFiles.value = []
  } finally {
    libraryLoading.value = false
  }
}

async function onLibraryUpload(e) {
  const file = e.target.files?.[0]
  if (!file) return
  libraryUploading.value = true
  try {
    await uploadToLibrary([file])
    const { files } = await listMedia()
    libraryFiles.value = files
  } catch (err) {
    console.error('Library upload failed:', err)
  } finally {
    libraryUploading.value = false
    e.target.value = ''
  }
}

async function selectFromLibrary(file) {
  libraryOpen.value = false
  const data = await getMediaB64(file.id)

  if (libraryTargetIndex.value !== null) {
    const item = embedItems.value[libraryTargetIndex.value]
    if (item) {
      item.image_mime    = data.mime
      item.image_name    = data.name
      item.image_b64     = data.b64
      item.image_preview = getMediaRawUrl(file.id)
    }
  } else if (libraryFilter.value === 'image') {
    imageMime.value     = data.mime
    imageFileName.value = data.name
    imageB64.value      = data.b64
    imagePreview.value  = getMediaRawUrl(file.id)
  } else {
    videoMime.value     = data.mime
    videoFileName.value = data.name
    videoB64.value      = data.b64
  }
}

async function deleteFromLibrary(fileId) {
  try {
    await deleteMedia(fileId)
    libraryFiles.value = libraryFiles.value.filter(f => f.id !== fileId)
  } catch (err) {
    console.error('Delete from library failed:', err)
  }
}

async function saveToLibrary(file) {
  try {
    await uploadToLibrary([file])
    if (libraryOpen.value) {
      const { files } = await listMedia()
      libraryFiles.value = files
    }
  } catch {
    // Non-fatal — file is still usable for the current request
  }
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
</script>
