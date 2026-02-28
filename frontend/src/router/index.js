import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: 'Dashboard' },
  },
  {
    path: '/endpoints',
    name: 'Endpoints',
    component: () => import('@/views/Endpoints.vue'),
    meta: { title: 'Endpoints' },
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('@/views/Upload.vue'),
    meta: { title: 'Upload' },
  },
  {
    path: '/ingest',
    name: 'Ingest',
    component: () => import('@/views/Ingest.vue'),
    meta: { title: 'Ingest' },
  },
  {
    // Legacy redirect: anyone who bookmarked /documents lands on /ingest
    path: '/documents',
    redirect: '/ingest',
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: () => import('@/views/Tasks.vue'),
    meta: { title: 'Tasks' },
  },
  {
    path: '/milvus',
    name: 'Milvus',
    component: () => import('@/views/MilvusView.vue'),
    meta: { title: 'Milvus' },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · Director IS-CUT` : 'Director IS-CUT'
})

export default router
