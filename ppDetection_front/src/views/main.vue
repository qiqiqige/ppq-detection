<template>
  <div class="mainbody">
    <h1 class="headtitle">乒乓球检测平台首页</h1>
    <h2>{{ demoStore.helloPinia }}</h2>
    <div class="image-carousel">
      <div class="carousel-container" :style="{ transform: `translateX(-${currentIndex * 100}%)` }">
        <div
          v-for="(image, index) in imageList"
          :key="index"
          class="carousel-item"
          :class="{ 'active': index === currentIndex, 'prev': index === prevIndex, 'next': index === nextIndex }"
        >
          <img :src="image" alt="Predicted Image" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { mainStore } from '../store/index'
import { storeToRefs } from 'pinia'
import axios from 'axios'
import { ref, onMounted, computed } from 'vue'

const demoStore = mainStore()
const imageList = ref<string[]>([])
const currentIndex = ref(0)
let timer: ReturnType<typeof setInterval> | null = null

const fetchImages = async () => {
  try {
    const response = await axios.get('http://127.0.0.1:5000/get_images')
    imageList.value = response.data.image_paths
  } catch (error) {
    console.error('Failed to fetch images:', error)
  }
}

const getPrevIndex = () => {
  return currentIndex.value === 0 ? imageList.value.length - 1 : currentIndex.value - 1
}

const getNextIndex = () => {
  return (currentIndex.value + 1) % imageList.value.length
}

const prevIndex = computed(() => getPrevIndex())
const nextIndex = computed(() => getNextIndex())

const startAutoPlay = () => {
  timer = setInterval(() => {
    currentIndex.value = getNextIndex()
  }, 2000)
}

const stopAutoPlay = () => {
  if (timer) {
    clearInterval(timer)
  }
}

onMounted(() => {
  fetchImages()
  startAutoPlay()
})
</script>

<style scoped>
.mainbody {
  display: flex;
  flex-direction: column;
  height: 100vh;
  padding: 1.5em;
  background-color: #e0f7fa;
}
.headtitle,
h2 {
  color: rgb(6, 69, 96);
}
.image-carousel {
  position: relative;
  overflow: hidden;
  width: 100%;
  margin-top: 20px;
}
.carousel-container {
  display: flex;
  transition: transform 0.5s ease-in-out;
}
.carousel-item {
  min-width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  position: relative;
  opacity: 0.5;
  transform: scale(0.8);
  transition: opacity 0.5s ease-in-out, transform 0.5s ease-in-out;
}
.carousel-item.active {
  opacity: 1;
  transform: scale(1);
  z-index: 1;
}
.carousel-item.prev {
  transform: translateX(-100%) scale(0.8);
}
.carousel-item.next {
  transform: translateX(100%) scale(0.8);
}
.carousel-item img {
  max-width: 80%;
  max-height: 60vh;
  border-radius: 10px;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}
</style>