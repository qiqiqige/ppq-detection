<template>
  <header class="navbar">
    <div class="logo-container">
      <img src="/vite.svg" class="logo vue" alt="Vite logo">
    </div>
    <nav class="nav-center">
      <RouterLink to="/" class="nav-link" v-slot="{ isActive }">
        <span :class="{ 'active-link': isActive }">首页</span>
      </RouterLink>
      <RouterLink to="/objectdetectHome" class="nav-link" v-slot="{ isActive }">
        <span :class="{ 'active-link': isActive }">乒乓球检测</span>
      </RouterLink>
    </nav>
  </header>
  <main class="main-content">
    <RouterView />
  </main>
</template>

<script>
export default {
  name: 'AppHeader'
}
</script>

<style scoped>
.navbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: #2c3e50; 
  padding: 10px 20px;
  color: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.logo-container {
  flex: 1;
}

.logo {
  height: 4em;
  transition: filter 300ms;
}

.logo:hover {
  filter: drop-shadow(0 0 2em #646cffaa);
}

.logo.vue:hover {
  filter: drop-shadow(0 0 2em #42b883aa);
}

.nav-center {
  flex: 2;
  display: flex;
  justify-content: center;
  gap: 20px;
}

.nav-link {
  text-decoration: none;
  color: inherit;
}

.nav-link span {
  padding: 8px 16px;
  border-radius: 4px;
  transition: background-color 300ms, color 300ms;
}

.nav-link span:hover {
  background-color: #42b883; 
  color: white;
}

.active-link {
  background-color: #34495e; 
  color: white;
}

.main-content {
  padding: 20px;
  background-color: #ecf0f1; 
}
</style>
