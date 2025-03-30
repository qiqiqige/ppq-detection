import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'



const routes = [
  {
    path: '/',
    name: 'HomePage',
    component: () => import('../views/main.vue') 
  },
  {
    path: '/objectdetectHome',
    name: 'objectdetectHome',
    component: () => import('../views/RSObjectDetect/HomePage/index.vue')
  },
  {
    path: '/objectdetectMain',
    name: 'objectdetectMain',
    component: () => import('../views/RSObjectDetect/Detect/index.vue')
  },
] as RouteRecordRaw[]
const router = createRouter({
  history: createWebHistory(),
  routes: routes
})

export default router