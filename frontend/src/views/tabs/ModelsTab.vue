<template>
  <div class="space-y-6">
    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-16">
      <div class="text-center">
        <div class="w-10 h-10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-gray-400 text-sm">Treinando modelos… pode levar 15–30 s</p>
      </div>
    </div>

    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <template v-if="!loading && data">
      <!-- Meta strip -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Sorteios</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.meta.n_train_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Treino</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.meta.n_test_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Teste</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.clustering.n_clusters }}</p>
          <p class="text-xs text-gray-400 mt-1">Clusters (K-Means)</p>
        </div>
      </div>

      <!-- AUC Comparison -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Comparação de Modelos — AUC médio</h2>
        <p class="text-xs text-gray-500 mb-4">
          AUC = 0,50 significa predição aleatória. Valores próximos disso confirmam que a loteria é imprevisível.
        </p>
        <PlotlyChart
          :data="aucBarData"
          :layout="{
            ...BASE_LAYOUT,
            height: 220,
            margin: { l: 160, r: 40, t: 20, b: 40 },
            xaxis: { range: [0.45, 0.55], title: { text: 'AUC (ROC)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
            yaxis: { color: '#6b7280', automargin: true },
            shapes: [{ type: 'line', x0: 0.5, x1: 0.5, y0: -0.5, y1: data.model_comparison.names.length - 0.5, line: { color: '#6b7280', dash: 'dash', width: 1.5 } }],
          }"
        />
        <!-- Table -->
        <div class="overflow-x-auto mt-4">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-800 text-left text-gray-400">
                <th class="pb-2 pr-4 font-medium">Modelo</th>
                <th class="pb-2 pr-4 font-medium text-right">AUC</th>
                <th class="pb-2 pr-4 font-medium text-right">Brier</th>
                <th class="pb-2 font-medium text-gray-500">Descrição</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(name, i) in data.model_comparison.names"
                :key="name"
                class="border-b border-gray-800/50"
              >
                <td class="py-2 pr-4 text-gray-200 font-medium">{{ name }}</td>
                <td class="py-2 pr-4 text-right font-mono" :class="aucClass(data.model_comparison.auc[i])">
                  {{ data.model_comparison.auc[i].toFixed(3) }}
                </td>
                <td class="py-2 pr-4 text-right font-mono text-gray-400">{{ data.model_comparison.brier[i].toFixed(4) }}</td>
                <td class="py-2 text-gray-500 text-xs">{{ data.model_comparison.descriptions[i] }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Feature Importance -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Importância das Variáveis — Random Forest</h2>
        <p class="text-xs text-gray-500 mb-4">
          Se nenhuma variável se destacasse, todas teriam peso ≈ 1/6 ≈ 0,167. Importâncias uniformes confirmam ausência de padrão.
        </p>
        <PlotlyChart
          :data="featureImportanceData"
          :layout="{
            ...BASE_LAYOUT,
            height: 240,
            margin: { l: 220, r: 60, t: 20, b: 40 },
            xaxis: { title: { text: 'Importância', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
            yaxis: { color: '#6b7280', automargin: true },
            shapes: [{ type: 'line', x0: 1/6, x1: 1/6, y0: -0.5, y1: data.feature_importance.names.length - 0.5, line: { color: '#6b7280', dash: 'dot', width: 1 } }],
          }"
        />
      </div>

      <!-- PCA Section -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Scree plot -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">PCA — Variância explicada</h2>
          <p class="text-xs text-gray-500 mb-3">
            Primeiros 10 componentes. Variância acumulada (linha) indica quanto da estrutura total é capturada.
          </p>
          <PlotlyChart
            :data="screeData"
            :layout="{
              ...BASE_LAYOUT,
              height: 260,
              margin: { l: 50, r: 50, t: 10, b: 40 },
              xaxis: { title: { text: 'Componente', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
              yaxis: { title: { text: '% variância', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
              yaxis2: { title: { text: '% acumulado', font: { color: '#9ca3af' } }, overlaying: 'y', side: 'right', color: '#6b7280', range: [0, 100] },
              legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
            }"
          />
        </div>

        <!-- Draw scatter 2D -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">PCA 2D — Sorteios</h2>
          <p class="text-xs text-gray-500 mb-3">
            Cada ponto é um sorteio projetado nos dois primeiros componentes principais. Colorido por ano.
            Ausência de clusters indica independência temporal.
          </p>
          <PlotlyChart
            :data="drawScatterData"
            :layout="{
              ...BASE_LAYOUT,
              height: 260,
              margin: { l: 50, r: 20, t: 10, b: 40 },
              xaxis: { title: { text: 'PC1', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
              yaxis: { title: { text: 'PC2', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
              legend: { font: { color: '#9ca3af', size: 9 }, bgcolor: 'transparent' },
            }"
          />
        </div>
      </div>

      <!-- Number clustering -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Clusterização K-Means dos Números (k={{ data.clustering.n_clusters }})</h2>
        <p class="text-xs text-gray-500 mb-1">
          Cada número é representado por seu vetor de aparições históricas (3023 dimensões → 2D via PCA).
          Silhueta: <strong class="text-white">{{ data.clustering.silhouette_score.toFixed(3) }}</strong>
          {{ data.clustering.silhouette_score < 0.1 ? '— clusters muito fracos, confirma ausência de estrutura' : '' }}
        </p>
        <PlotlyChart
          :data="clusterScatterData"
          :layout="{
            ...BASE_LAYOUT,
            height: 340,
            margin: { l: 50, r: 20, t: 10, b: 40 },
            xaxis: { title: { text: 'PC1 (números)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
            yaxis: { title: { text: 'PC2 (números)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
            legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
          }"
        />
        <!-- Cluster profiles -->
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2 mt-4">
          <div
            v-for="(profile, k) in data.clustering.profiles"
            :key="k"
            class="bg-gray-800/40 rounded-lg p-3"
          >
            <p class="text-xs text-gray-400 mb-1">Cluster {{ k }}</p>
            <p class="text-xs text-white font-mono">
              {{ profile.numbers.join(', ') }}
            </p>
            <p class="text-xs text-gray-500 mt-1">freq. média: {{ (profile.mean_freq * 100).toFixed(1) }}%</p>
          </div>
        </div>
      </div>

      <!-- AUC per number -->
      <div v-if="data.auc_per_number.lr.length" class="card">
        <h2 class="font-semibold text-white mb-1">AUC por Número (conjunto de teste)</h2>
        <p class="text-xs text-gray-500 mb-4">
          Para cada um dos 60 números, AUC do modelo LR e RF. Todos deveriam estar próximos de 0,50.
        </p>
        <PlotlyChart
          :data="aucPerNumberData"
          :layout="{
            ...BASE_LAYOUT,
            height: 260,
            margin: { l: 50, r: 20, t: 10, b: 40 },
            xaxis: { title: { text: 'Número', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
            yaxis: { title: { text: 'AUC', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0.3, 0.7] },
            shapes: [{ type: 'line', x0: 0, x1: 61, y0: 0.5, y1: 0.5, line: { color: '#6b7280', dash: 'dash', width: 1 } }],
            legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
          }"
        />
      </div>

      <!-- Explanation -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Sobre esta análise</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">PCA</strong> decompõe a matriz binária de sorteios (n_sorteios × 60 números)
            em componentes não correlacionados. A baixa variância explicada nos primeiros PCs confirma
            que não existe estrutura dimensional dominante — os sorteios são praticamente uniformes no espaço de features.
          </p>
          <p>
            <strong class="text-white">K-Means</strong> tenta agrupar os 60 números por perfil de aparições.
            Um score de silhueta próximo de 0 indica que os clusters são arbitrários — os números não formam grupos naturais.
          </p>
          <p>
            <strong class="text-white">AUC ≈ 0,50</strong> é o resultado esperado e obtido.
            Modelos treinados com features históricas (frequências recentes, atraso, etc.) não conseguem
            prever o próximo sorteio melhor que um chute aleatório — confirmação empírica da independência dos sorteios.
          </p>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import PlotlyChart from '@/components/charts/PlotlyChart.vue';
import { analysisApi, useAnalysis } from '@/composables/useAnalysisApi';

const BASE_LAYOUT: Record<string, any> = {
  paper_bgcolor: 'transparent',
  plot_bgcolor: '#111827',
  font: { color: '#9ca3af', size: 11 },
};

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));
const { data, loading, error, load } = useAnalysis(() => analysisApi.models(lotteryId.value));

function aucClass(auc: number) {
  if (auc < 0.49 || auc > 0.51) return 'text-yellow-400';
  return 'text-gray-300';
}

// ── AUC bar (horizontal) ────────────────────────────────────────────────────
const aucBarData = computed(() => {
  if (!data.value) return [];
  const d = data.value.model_comparison;
  const colors = d.auc.map((v) => (Math.abs(v - 0.5) < 0.005 ? '#6b7280' : v > 0.5 ? '#f97316' : '#38bdf8'));
  return [
    {
      type: 'bar',
      orientation: 'h',
      x: d.auc,
      y: d.names,
      marker: { color: colors },
      text: d.auc.map((v) => v.toFixed(3)),
      textposition: 'outside',
      hovertemplate: '%{y}: AUC = %{x:.3f}<extra></extra>',
    },
  ];
});

// ── Feature importance (horizontal) ─────────────────────────────────────────
const featureImportanceData = computed(() => {
  if (!data.value) return [];
  const fi = data.value.feature_importance;
  const sorted = fi.names
    .map((n, i) => ({ name: n, value: fi.values[i] }))
    .sort((a, b) => a.value - b.value);
  return [
    {
      type: 'bar',
      orientation: 'h',
      x: sorted.map((s) => s.value),
      y: sorted.map((s) => s.name),
      marker: { color: '#38bdf8' },
      hovertemplate: '%{y}: %{x:.4f}<extra></extra>',
    },
  ];
});

// ── PCA scree plot ───────────────────────────────────────────────────────────
const screeData = computed(() => {
  if (!data.value) return [];
  const s = data.value.pca.scree;
  return [
    {
      type: 'bar',
      name: '% variância',
      x: s.components,
      y: s.variance,
      marker: { color: '#6366f1' },
      yaxis: 'y',
    },
    {
      type: 'scatter',
      mode: 'lines+markers',
      name: '% acumulado',
      x: s.components,
      y: s.cumulative,
      line: { color: '#34d399', width: 2 },
      marker: { size: 5 },
      yaxis: 'y2',
    },
  ];
});

// ── Draw scatter (one trace per year group) ──────────────────────────────────
const drawScatterData = computed(() => {
  if (!data.value) return [];
  const ds = data.value.pca.draw_scatter;
  const yearGroups: Record<number, { x: number[]; y: number[]; color: string }> = {};
  ds.years.forEach((yr, i) => {
    if (!yearGroups[yr]) yearGroups[yr] = { x: [], y: [], color: ds.colors[i] };
    yearGroups[yr].x.push(ds.x[i]);
    yearGroups[yr].y.push(ds.y[i]);
  });
  return Object.entries(yearGroups)
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([yr, g]) => ({
      type: 'scatter',
      mode: 'markers',
      name: yr,
      x: g.x,
      y: g.y,
      marker: { color: g.color, size: 3, opacity: 0.6 },
    }));
});

// ── Cluster scatter (one trace per cluster) ──────────────────────────────────
const clusterScatterData = computed(() => {
  if (!data.value) return [];
  const cs = data.value.clustering.scatter;
  const PALETTE = ['#ef4444', '#38bdf8', '#34d399', '#facc15', '#a78bfa'];
  const groups: Record<number, { x: number[]; y: number[]; nums: number[] }> = {};
  cs.labels.forEach((label, i) => {
    if (!groups[label]) groups[label] = { x: [], y: [], nums: [] };
    groups[label].x.push(cs.x[i]);
    groups[label].y.push(cs.y[i]);
    groups[label].nums.push(cs.numbers[i]);
  });
  return Object.entries(groups).map(([label, g]) => ({
    type: 'scatter',
    mode: 'markers+text',
    name: `Cluster ${label}`,
    x: g.x,
    y: g.y,
    text: g.nums.map(String),
    textposition: 'top center',
    textfont: { size: 9, color: '#d1d5db' },
    marker: { color: PALETTE[Number(label) % PALETTE.length], size: 10, opacity: 0.85 },
  }));
});

// ── AUC per number ───────────────────────────────────────────────────────────
const aucPerNumberData = computed(() => {
  if (!data.value) return [];
  const a = data.value.auc_per_number;
  return [
    {
      type: 'scatter',
      mode: 'markers',
      name: 'Regressão Logística',
      x: a.numbers,
      y: a.lr,
      marker: { color: '#38bdf8', size: 5 },
    },
    {
      type: 'scatter',
      mode: 'markers',
      name: 'Random Forest',
      x: a.numbers,
      y: a.rf,
      marker: { color: '#34d399', size: 5, symbol: 'square' },
    },
  ];
});

onMounted(load);
</script>
