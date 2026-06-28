<template>
  <div class="min-h-screen flex flex-col">
    <header class="border-b border-gray-800 bg-gray-950/80 backdrop-blur sticky top-0 z-40">
      <div class="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
        <RouterLink to="/" class="flex items-center gap-2.5">
          <span class="text-2xl select-none">🎲</span>
          <div>
            <span class="font-bold text-white text-sm">PrizeDraw</span>
            <span class="hidden sm:inline text-gray-500 text-xs ml-1.5">Análise Estatística de Loterias</span>
          </div>
        </RouterLink>
        <div class="flex items-center gap-3">
          <span
            :class="healthClass"
            class="hidden sm:inline-flex items-center gap-1.5 text-xs px-2 py-1 rounded-full"
          >
            <span class="w-1.5 h-1.5 rounded-full" :class="healthDot"></span>
            {{ healthLabel }}
          </span>
          <a
            href="https://github.com"
            target="_blank"
            class="text-gray-500 hover:text-gray-300 transition-colors text-xs"
          >
            GitHub
          </a>
        </div>
      </div>
    </header>

    <main class="flex-1 max-w-7xl mx-auto px-4 py-6 w-full">
      <RouterView />
    </main>

    <footer class="border-t border-gray-800 mt-8">
      <div class="max-w-7xl mx-auto px-4 py-4 text-center text-xs text-gray-600">
        Projeto educacional · Análise estatística não constitui previsão de resultados
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import axios from 'axios';
import { computed, onMounted, ref } from 'vue';
import { RouterLink, RouterView } from 'vue-router';

const healthStatus = ref<'ok' | 'degraded' | 'unknown'>('unknown');

const healthLabel = computed(() => {
  if (healthStatus.value === 'ok') return 'Serviços online';
  if (healthStatus.value === 'degraded') return 'Backend indisponível';
  return 'Verificando...';
});
const healthClass = computed(() => ({
  'bg-green-900/30 text-green-400': healthStatus.value === 'ok',
  'bg-red-900/30 text-red-400': healthStatus.value === 'degraded',
  'bg-gray-800 text-gray-500': healthStatus.value === 'unknown',
}));
const healthDot = computed(() => ({
  'bg-green-400': healthStatus.value === 'ok',
  'bg-red-400': healthStatus.value === 'degraded',
  'bg-gray-500': healthStatus.value === 'unknown',
}));

onMounted(async () => {
  try {
    const { data } = await axios.get('/health');
    healthStatus.value = data.dependencies?.backend?.status === 'ok' ? 'ok' : 'degraded';
  } catch {
    healthStatus.value = 'degraded';
  }
});
</script>
