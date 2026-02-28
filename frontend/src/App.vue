<template>
  <div class="min-h-screen bg-gray-50 font-sans flex flex-col">
    <header class="border-b border-gray-200 bg-white shadow-sm shrink-0 z-10">
      <div class="flex h-14 items-center gap-3 px-4 sm:px-6">
        <!-- Sidebar toggle -->
        <button
          type="button"
          class="rounded-lg p-1.5 text-gray-500 hover:bg-gray-100 hover:text-gray-700 transition"
          :title="sidebarOpen ? 'Close file library' : 'Open file library'"
          @click="toggleSidebar"
        >
          <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
            <path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <router-link to="/" class="text-lg font-semibold text-gray-900 mr-2">
          Director IS-CUT
        </router-link>

        <nav class="flex gap-1 ml-auto">
          <router-link
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            class="rounded-lg px-3 py-2 text-sm font-medium transition"
            :class="$route.path === item.path
              ? 'bg-primary-100 text-primary-800'
              : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'"
          >
            {{ item.label }}
          </router-link>
        </nav>
      </div>
    </header>

    <div class="flex flex-1 overflow-hidden">
      <!-- File library sidebar -->
      <transition
        enter-active-class="transition-all duration-200 ease-out"
        enter-from-class="opacity-0 -translate-x-4"
        enter-to-class="opacity-100 translate-x-0"
        leave-active-class="transition-all duration-150 ease-in"
        leave-from-class="opacity-100 translate-x-0"
        leave-to-class="opacity-0 -translate-x-4"
      >
        <aside
          v-if="sidebarOpen"
          class="w-72 shrink-0 border-r border-gray-200 bg-white overflow-hidden flex flex-col"
        >
          <FileLibrarySidebar />
        </aside>
      </transition>

      <!-- Main content -->
      <main class="flex-1 overflow-y-auto">
        <div class="mx-auto max-w-5xl px-4 py-8 sm:px-6">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import FileLibrarySidebar from '@/components/FileLibrarySidebar.vue'

const SIDEBAR_KEY = 'file_library_sidebar_open'

const sidebarOpen = ref(localStorage.getItem(SIDEBAR_KEY) !== 'false')

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value
  localStorage.setItem(SIDEBAR_KEY, String(sidebarOpen.value))
}

const navItems = [
  { path: '/', label: 'Dashboard' },
  { path: '/endpoints', label: 'Endpoints' },
  { path: '/upload', label: 'Upload' },
  { path: '/ingest', label: 'Ingest' },
  { path: '/milvus', label: 'Milvus' },
  { path: '/tasks', label: 'Tasks' },
]
</script>
