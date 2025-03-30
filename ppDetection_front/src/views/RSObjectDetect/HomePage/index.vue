<template>
  <div class="mainbody" @mouseleave="hideSidebar">
    <div class="sidebar-toggle" @mouseenter="showSidebar">
      <span v-if="!sidebarVisible" class="toggle-text">使用方法</span>
    </div>
    <div class="sidebar" v-if="sidebarVisible" @mouseenter="showSidebar" @mouseleave="hideSidebar">
      <h2>介绍与使用</h2>
      <p>欢迎使用乒乓球检测系统！以下是一些简单的介绍和使用方法：</p>
      <ul>
        <li>选择一张包含乒乓球的图片进行上传。</li>
        <li>点击“开始预测”按钮，系统将自动识别图片中的乒乓球。</li>
        <li>预测完成后，预测的图片将显示在右侧区域。</li>
      </ul>
    </div>
    <div class="left-panel" :class="{'sidebar-expanded': sidebarVisible}">
      <div class="image-input">
        <h2>读取图片</h2>
        <button @click="triggerFileInput" class="start-prediction-btn">选择图片</button>
        <input type="file" accept="image/*" @change="handleImageUpload" ref="fileInput" style="display:none;"/>
        <div v-if="inputImage" class="input-image">
          <img :src="inputImage" alt="输入图片" />
        </div>
        <p v-if="uploadMessage" :class="{'upload-message': true, 'error': uploadMessage.includes('失败')}">
          {{ uploadMessage }}
        </p>
      </div>
      <div class="user-operation">
        <h2>用户操作</h2>
        <button @click="startPrediction" class="start-prediction-btn">开始预测</button>
        <div v-if="predictionProgress > 0" class="progress">
          <div class="progress-bar" :style="{ width: predictionProgress + '%' }"></div>
        </div>
        <p v-if="predictionMessage" :class="{'prediction-message': true, 'error': predictionMessage.includes('失败')}">
          {{ predictionMessage }}
        </p>
      </div>
    </div>
    <div class="output-area">
      <h2>预测图片</h2>
      <div v-if="showOutputImage" class="output-image">
        <img :src="outputImageUrl" alt="输出图片" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import axios from 'axios';

const sidebarVisible = ref(false);
const predictionProgress = ref(0);
const outputImageUrl = ref('');
const inputImage = ref('');
const fileInput = ref<HTMLElement | null>(null);
const uploadedImagePath = ref('');
const uploadMessage = ref('');
const predictionMessage = ref('');
const showOutputImage = ref(false);

function showSidebar() {
  sidebarVisible.value = true;
}

function hideSidebar() {
  sidebarVisible.value = false;
}

async function handleImageUpload(event: Event) {
    const target = event.target as HTMLInputElement;
    if (target.files && target.files.length > 0) {
        const file = target.files[0];
        const formData = new FormData();
        formData.append('image', file);

        try {
            const response = await axios.post('http://127.0.0.1:5000/upload_image', formData);
            uploadedImagePath.value = response.data.image_path;
            uploadMessage.value = response.data.message;
          
            const reader = new FileReader();
            reader.onload = (e) => {
                inputImage.value = e.target?.result as string;
            };
            reader.readAsDataURL(file);
        } catch (error) {
            if (axios.isAxiosError(error)) {
                console.error('Axios error:', error.message, error.response?.data, error.response?.status);
            } else {
                console.error('Non-axios error:', error);
            }
            uploadMessage.value = '上传失败，请重试';
        }
    }
}
function triggerFileInput() {
  if (fileInput.value) {
    fileInput.value.click();
  }
}

async function startPrediction() {
  if (!uploadedImagePath.value) {
    alert('请先上传图片');
    return;
  }

  predictionProgress.value = 10;
  predictionMessage.value = '预测中...';
  showOutputImage.value = false;
  let predictionResponse;

  
  
  try {
   
    predictionResponse = await axios.post('http://127.0.0.1:5000/predict_image', { image_path: uploadedImagePath.value }, {
      headers: {
        'Content-Type': 'application/json'
      }
    });
  } catch (error) {
    console.error('Error predicting image:', error);
    predictionMessage.value = '预测失败，请重试';
    return;
  }

  const intervalId = setInterval(() => {
    if (predictionProgress.value < 100) {
      predictionMessage.value = '预测中...';
      predictionProgress.value += 1;
    } else {
      clearInterval(intervalId);
      outputImageUrl.value = predictionResponse.data.image_path;
      predictionMessage.value = predictionResponse.data.message;
      showOutputImage.value = true;
    }}, 20);

 
  
}
</script>

<style scoped>
.mainbody {
  display: flex;
  height: 100vh;
  padding: 1.5em;
  background-color: #e0f7fa;
}

.sidebar-toggle {
  width: 2em;
  background-color: #4db6ac;
  height: 100vh;
  position: fixed;
  right: 0;
  bottom: 0;
  z-index: 9;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 0.8em;
  cursor: pointer;
}

.sidebar {
  width: 15%;
  padding: 1.5em;
  background-color: #4db6ac;
  transition: width 0.3s ease;
  height: 100vh;
  position: fixed;
  right: 0;
  bottom: 0;
  z-index: 10;
  box-sizing: border-box;
  overflow: hidden;
}

.sidebar-hidden {
  width: 0;
}

.image-input, .user-operation {
  margin-bottom: 1.5em;
  background-color: #fff;
  border-radius: 8px;
  padding: 1em;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.user-operation {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.start-prediction-btn {
  background-color: #26a69a;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 0.5em 1em;
  cursor: pointer;
}

.progress {
  width: 100%;
  background-color: #e0e0e0;
  height: 1.5em;
  margin-top: 1em;
  border-radius: 8px;
  overflow: hidden;
}

.progress-bar {
  height: 100%;
  background-color: #26a69a;
  transition: width 0.2s ease;
}

.content {
  flex: 1;
  padding: 1.5em;
  display: flex;
  margin-left: 2em;
}

.left-panel {
  flex: 0 0 40%; 
  padding-right: 1em;
  transition: width 0.3s ease;
  box-sizing: border-box;
}

.left-panel.sidebar-expanded {
  width: calc(40% - 15%);
}

.output-area {
  flex: 0 0 60%; 
  padding: 1.5em;
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  transition: width 0.3s ease;
}

.input-image img, .output-image img {
  max-width: 100%;
  max-height: 100%;
  display: block;
}

.headtitle, h2 {
  color: rgb(6, 69, 96);
}

.upload-message, .prediction-message {
  margin-top: 1em;
  color: green;
}

.upload-message.error, .prediction-message.error {
  color: red;
}
</style>