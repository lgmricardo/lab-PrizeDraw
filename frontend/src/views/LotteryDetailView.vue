<template>
  <div v-if="store.loading && !store.current" class="flex justify-center py-16">
    <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
  </div>

  <div v-else-if="store.error" class="card border-red-900 text-red-400">{{ store.error }}</div>

  <div v-else-if="store.current" class="space-y-0">
    <!-- Header -->
    <div class="mb-6">
      <div class="flex items-center gap-2 text-sm text-gray-500 mb-2">
        <RouterLink to="/lotteries" class="hover:text-gray-300 transition-colors">Loterias</RouterLink>
        <span>/</span>
        <span class="text-gray-300">{{ store.current.name }}</span>
      </div>
      <div class="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h1 class="text-2xl font-bold text-white">{{ store.current.name }}</h1>
          <div class="flex flex-wrap gap-2 mt-2">
            <span class="badge-blue">{{ store.current.total_numbers }} números</span>
            <span class="badge-blue">{{ store.current.numbers_drawn }} dezenas</span>
            <span class="badge-green">{{ store.current.draw_count.toLocaleString('pt-BR') }} sorteios</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Tabs -->
    <div class="border-b border-gray-800 mb-6 overflow-x-auto">
      <nav class="flex gap-1 min-w-max">
        <RouterLink
          v-for="tab in tabs"
          :key="tab.path"
          :to="`/lotteries/${store.current.id}/${tab.path}`"
          class="px-4 py-3 text-sm transition-colors whitespace-nowrap"
          :class="isActiveTab(tab.path) ? 'tab-active' : 'tab-inactive'"
        >
          {{ tab.label }}
          <span v-if="tab.badge" class="ml-1 text-xs opacity-60">{{ tab.badge }}</span>
        </RouterLink>
      </nav>
    </div>

    <!-- Tab content -->
    <RouterView />
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { RouterLink, RouterView, useRoute } from 'vue-router';
import { useLotteryStore } from '@/stores/lottery';

const route = useRoute();
const store = useLotteryStore();

const tabs = [
  { path: 'overview', label: '1. Visão Geral' },
  { path: 'frequency', label: '2. Frequência' },
  { path: 'distribution', label: '3. Distribuição' },
  { path: 'cooccurrence', label: '4. Co-ocorrência' },
  { path: 'tests', label: '5. Testes Estatísticos' },
  { path: 'bayesian', label: '6. Inferência Bayesiana' },
  { path: 'models', label: '7. Modelos', badge: 'ML' },
  { path: 'validation', label: '8. Validação' },
  { path: 'timeseries', label: '9. Séries Temporais' },
  { path: 'advanced-models', label: '10. Modelos Avançados', badge: 'XGB' },
  { path: 'rules', label: '11. Clustering & Regras' },
  { path: 'data', label: 'Dados' },
];

function isActiveTab(tabPath: string) {
  return route.path.endsWith(`/${tabPath}`);
}

onMounted(() => {
  const id = Number(route.params.id);
  if (!store.current || store.current.id !== id) {
    store.fetchOne(id);
  }
});
</script>
