<template>
  <div class="space-y-6">
    <!-- Stats strip -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
      <div class="card text-center">
        <p class="text-3xl font-bold text-white">
          {{ loading ? '…' : (data?.n_draws ?? 0).toLocaleString('pt-BR') }}
        </p>
        <p class="text-xs text-gray-400 mt-1">Sorteios</p>
      </div>
      <div class="card text-center">
        <p class="text-3xl font-bold text-white">{{ lottery?.total_numbers ?? '—' }}</p>
        <p class="text-xs text-gray-400 mt-1">Total de números</p>
      </div>
      <div class="card text-center">
        <p class="text-3xl font-bold text-white">{{ lottery?.numbers_drawn ?? '—' }}</p>
        <p class="text-xs text-gray-400 mt-1">Dezenas/sorteio</p>
      </div>
      <div class="card text-center">
        <p class="text-3xl font-bold text-white">
          {{ loading ? '…' : (data?.summary?.mean_sum?.toFixed(1) ?? '—') }}
        </p>
        <p class="text-xs text-gray-400 mt-1">Soma média</p>
        <p class="text-xs text-gray-600 mt-0.5">teórica: {{ data?.summary?.theoretical_mean ?? '—' }}</p>
      </div>
    </div>

    <!-- Error -->
    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <!-- No data nudge -->
    <div v-if="!loading && data?.n_draws === 0" class="card text-center py-8">
      <p class="text-3xl mb-2">📥</p>
      <p class="text-gray-300 font-medium">Nenhum sorteio importado ainda</p>
      <p class="text-gray-500 text-sm mt-1">
        Acesse a aba
        <RouterLink :to="`/lotteries/${lottery?.id}/data`" class="text-brand-400 hover:underline">Dados</RouterLink>
        para importar o CSV da Caixa.
      </p>
    </div>

    <!-- Date range + sum stats -->
    <div v-if="data?.date_range && data.n_draws > 0" class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <div class="card">
        <p class="text-xs text-gray-500 mb-1">Primeiro sorteio</p>
        <p class="text-white font-semibold">Concurso #{{ data.date_range.first_contest }}</p>
        <p class="text-gray-400 text-sm">{{ formatDate(data.date_range.first) }}</p>
      </div>
      <div class="card">
        <p class="text-xs text-gray-500 mb-1">Último sorteio</p>
        <p class="text-white font-semibold">Concurso #{{ data.date_range.last_contest }}</p>
        <p class="text-gray-400 text-sm">{{ formatDate(data.date_range.last) }}</p>
      </div>
      <div class="card">
        <p class="text-xs text-gray-500 mb-1">Desvio padrão da soma</p>
        <p class="text-white font-semibold">{{ data.summary.std_sum.toFixed(1) }}</p>
        <p class="text-gray-400 text-sm">mín {{ data.summary.min_sum }} / máx {{ data.summary.max_sum }}</p>
      </div>
    </div>

    <!-- Recent draws -->
    <div v-if="data?.recent_draws?.length" class="card">
      <h2 class="font-semibold text-white mb-4">Últimos sorteios</h2>
      <div class="space-y-3">
        <div
          v-for="draw in data.recent_draws"
          :key="draw.contest_number"
          class="flex items-center gap-4 py-2 border-b border-gray-800/50 last:border-0"
        >
          <div class="min-w-[6rem]">
            <p class="text-xs text-gray-500">Concurso</p>
            <p class="text-gray-200 font-mono font-semibold">#{{ draw.contest_number }}</p>
          </div>
          <div class="min-w-[7rem]">
            <p class="text-xs text-gray-500">Data</p>
            <p class="text-gray-400 text-sm">{{ formatDate(draw.draw_date) }}</p>
          </div>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="n in draw.numbers"
              :key="n"
              class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-brand-900/50 border border-brand-800 text-brand-300 text-xs font-mono font-bold"
            >
              {{ n.toString().padStart(2, '0') }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Explanation card -->
    <div class="card border-brand-900/40 bg-brand-950/10">
      <h3 class="text-brand-400 font-semibold text-sm mb-2">Sobre esta aba</h3>
      <p class="text-gray-300 text-sm leading-relaxed">
        Resumo do dataset. A <strong class="text-white">soma média</strong> dos sorteios deve ficar próxima da
        <strong class="text-white">média teórica</strong>
        — calculada como <code class="text-brand-300 text-xs">k × (N+1) / 2</code> onde
        <em>k</em> = dezenas por sorteio e <em>N</em> = total de números. Um desvio grande aqui seria
        o primeiro sinal de não-uniformidade. Nas abas seguintes, testamos isso formalmente com
        qui-quadrado e z-scores.
      </p>
    </div>

    <!-- Analysis roadmap -->
    <div class="card">
      <h2 class="font-semibold text-white mb-4">Análises disponíveis</h2>
      <div class="space-y-2">
        <div
          v-for="tab in analysisTabs"
          :key="tab.path"
          class="flex items-start gap-3 py-2 border-b border-gray-800/40 last:border-0"
        >
          <span class="text-lg leading-none mt-0.5">{{ tab.icon }}</span>
          <div class="flex-1 min-w-0">
            <RouterLink
              :to="`/lotteries/${lottery?.id}/${tab.path}`"
              class="text-sm font-medium text-white hover:text-brand-400 transition-colors"
            >
              {{ tab.label }}
            </RouterLink>
            <p class="text-xs text-gray-500 mt-0.5">{{ tab.description }}</p>
          </div>
          <span class="badge text-xs flex-shrink-0" :class="tab.statusClass">{{ tab.status }}</span>
        </div>
      </div>
    </div>

    <!-- Phase 7 — Infrastructure -->
    <div class="card border-gray-700/40">
      <div class="flex items-center justify-between mb-3">
        <h2 class="font-semibold text-white">Infraestrutura — Docker Compose</h2>
        <span class="badge text-xs bg-green-900/40 text-green-400">Fase 7 ✓</span>
      </div>
      <p class="text-xs text-gray-500 mb-3">
        Stack completa pronta para deploy com um único comando. Três serviços isolados em containers.
      </p>
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div class="bg-gray-800/40 rounded-lg p-3">
          <p class="text-xs text-gray-400 font-mono mb-1">🐍 backend:8000</p>
          <p class="text-xs text-gray-500">FastAPI + SQLAlchemy + scikit-learn</p>
          <p class="text-xs text-gray-600 mt-1">python:3.12-slim · alembic migrations on startup</p>
        </div>
        <div class="bg-gray-800/40 rounded-lg p-3">
          <p class="text-xs text-gray-400 font-mono mb-1">🟢 bff:3000</p>
          <p class="text-xs text-gray-500">NestJS · transforma e formata dados para o frontend</p>
          <p class="text-xs text-gray-600 mt-1">node:22-alpine · multi-stage build</p>
        </div>
        <div class="bg-gray-800/40 rounded-lg p-3">
          <p class="text-xs text-gray-400 font-mono mb-1">⚡ frontend:80</p>
          <p class="text-xs text-gray-500">Vue 3 + Vite → nginx · SPA routing + proxy /api</p>
          <p class="text-xs text-gray-600 mt-1">nginx:alpine · single-page app</p>
        </div>
      </div>
      <div class="mt-3 bg-gray-900 rounded-lg p-3 font-mono text-xs text-green-400">
        $ docker compose up --build -d &nbsp;&nbsp;# sobe toda a stack
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { analysisApi, useAnalysis } from '@/composables/useAnalysisApi';
import { useLotteryStore } from '@/stores/lottery';

const route = useRoute();
const lotteryStore = useLotteryStore();
const lottery = computed(() => lotteryStore.current);
const lotteryId = computed(() => Number(route.params.id));

const { data, loading, error, load } = useAnalysis(() => analysisApi.overview(lotteryId.value));

function formatDate(d: string) {
  return new Date(d + 'T00:00:00').toLocaleDateString('pt-BR');
}

const analysisTabs = computed(() => [
  { path: 'frequency', icon: '📊', label: '2. Frequência', description: 'Ranking quente/frio, barras por número, heatmap temporal', status: 'Fase 1 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'distribution', icon: '📈', label: '3. Distribuição', description: 'Boxplot da soma, histograma, paridade e dezenas', status: 'Fase 1 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'cooccurrence', icon: '🔗', label: '4. Co-ocorrência', description: 'Matriz de pares quentes, grafo de hub-numbers', status: 'Fase 2 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'tests', icon: '🧪', label: '5. Testes Estatísticos', description: 'Qui-quadrado, z-scores, entropia de Shannon, runs test', status: 'Fase 2 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'bayesian', icon: '🎯', label: '6. Inferência Bayesiana', description: 'Beta-binomial, shrinkage hierárquico, fatores de Bayes', status: 'Fase 3 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'models', icon: '🤖', label: '7. Modelos ML', description: 'PCA, clustering K-Means, Regressão Logística, Random Forest — AUC ≈ 0,50 confirmado', status: 'Fase 4 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'validation', icon: '✅', label: '8. Validação', description: 'Walk-forward, ROC, calibração, AUC por número — confirmação de aleatoriedade', status: 'Fase 5 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'timeseries', icon: '📉', label: '9. Séries Temporais', description: 'ACF/PACF, Ljung-Box, Markov lag-1, distribuição de intervalos (Geométrica), ARIMA', status: 'Fase 6 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'advanced-models', icon: '⚡', label: '10. Modelos Avançados', description: 'Naive Bayes, SVM, MLP, RNN (janela), XGBoost — curvas ROC e importância de variáveis', status: 'Fase 6 ✓', statusClass: 'bg-green-900/40 text-green-400' },
  { path: 'rules', icon: '🔍', label: '11. Clustering & Regras', description: 'DBSCAN baseado em densidade, Apriori (suporte/confiança/lift), regras de associação', status: 'Fase 6 ✓', statusClass: 'bg-green-900/40 text-green-400' },
]);

onMounted(load);
</script>
