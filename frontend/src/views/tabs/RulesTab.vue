<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex justify-center py-16">
      <div class="text-center">
        <div class="w-10 h-10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-gray-400 text-sm">Calculando DBSCAN e regras de associação…</p>
      </div>
    </div>
    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <template v-if="!loading && data">
      <!-- Strip -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Sorteios</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.dbscan.n_clusters }}</p>
          <p class="text-xs text-gray-400 mt-1">Clusters DBSCAN</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.dbscan.n_noise }}</p>
          <p class="text-xs text-gray-400 mt-1">Ruído (outliers)</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.apriori.n_top_rules ?? 0 }}</p>
          <p class="text-xs text-gray-400 mt-1">Regras Apriori (top)</p>
        </div>
      </div>

      <!-- DBSCAN scatter -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">DBSCAN — Clustering Baseado em Densidade</h2>
        <p class="text-xs text-gray-500 mb-1">
          Cada ponto é um dos {{ data.dbscan.numbers.length }} números da loteria, projetado em 2D via PCA sobre o histórico de aparições.
          DBSCAN (ε={{ data.dbscan.eps_used }}, min_samples=3) identificou
          <strong class="text-white">{{ data.dbscan.n_clusters }} cluster(s)</strong>
          e <strong class="text-white">{{ data.dbscan.n_noise }} outlier(s)</strong>
          (em cinza). Silhueta: <strong class="text-white">{{ data.dbscan.silhouette.toFixed(3) }}</strong>.
        </p>
        <p class="text-xs text-gray-600 mb-3">
          Diferença de K-Means: DBSCAN não assume clusters esféricos, não requer número pré-definido, e
          identifica pontos de ruído que não pertencem a nenhum cluster.
        </p>
        <PlotlyChart :data="dbscanData" :layout="dbscanLayout" />

        <!-- Cluster profiles -->
        <div v-if="Object.keys(data.dbscan.cluster_profiles).length" class="mt-4">
          <p class="text-xs text-gray-500 mb-2">Composição dos clusters:</p>
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
            <div v-for="(profile, label) in data.dbscan.cluster_profiles" :key="label"
              class="bg-gray-800/40 rounded-lg p-3">
              <p class="text-xs font-medium mb-1" :class="label === 'ruído' ? 'text-gray-500' : 'text-white'">
                {{ label === 'ruído' ? 'Ruído / Outliers' : `Cluster ${label}` }}
                <span class="text-gray-600">({{ profile.count }} números)</span>
              </p>
              <p class="text-xs font-mono text-gray-400">{{ profile.numbers.join(', ') }}</p>
              <p class="text-xs text-gray-600 mt-1">freq. média: {{ (profile.mean_freq * 100).toFixed(1) }}%</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Apriori -->
      <div v-if="data.apriori.available" class="card">
        <h2 class="font-semibold text-white mb-1">Regras de Associação — Algoritmo Apriori</h2>
        <p class="text-xs text-gray-500 mb-1">
          Extrai regras do tipo A → B (se A aparece no sorteio, B também tende a aparecer).
          Métricas:
          <strong class="text-white">suporte</strong> = P(A ∪ B),
          <strong class="text-white">confiança</strong> = P(B | A),
          <strong class="text-white">lift</strong> = confiança / P(B).
        </p>
        <p class="text-xs text-gray-600 mb-3">
          Para eventos independentes, lift = 1,0 e confiança = P(B) ≈ 10%.
          Lift &gt; 1 não indica causalidade — com {{ data.n_draws.toLocaleString('pt-BR') }} sorteios,
          flutuações de ±0,3 são esperadas por acaso.
          Support mínimo usado: {{ ((data.apriori.min_support_used ?? 0) * 100).toFixed(2) }}%.
        </p>

        <!-- Lift distribution -->
        <div v-if="data.apriori.pair_support_hist" class="mb-4">
          <PlotlyChart :data="liftDistData" :layout="liftDistLayout" />
        </div>

        <!-- Rules table -->
        <div v-if="data.apriori.rules?.length" class="overflow-x-auto">
          <p class="text-xs text-gray-500 mb-2">Top {{ data.apriori.rules.length }} regras por lift (maior lift = associação mais forte observada):</p>
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-800 text-left text-gray-400">
                <th class="pb-2 pr-3 font-medium">Antecedente</th>
                <th class="pb-2 pr-3 font-medium">Consequente</th>
                <th class="pb-2 pr-3 font-medium text-right">Suporte</th>
                <th class="pb-2 pr-3 font-medium text-right">Confiança</th>
                <th class="pb-2 font-medium text-right">Lift</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(rule, i) in data.apriori.rules!.slice(0, 30)" :key="i"
                class="border-b border-gray-800/30 hover:bg-gray-800/20">
                <td class="py-1.5 pr-3 font-mono text-gray-300 text-xs">
                  { {{ rule.antecedents.join(', ') }} }
                </td>
                <td class="py-1.5 pr-3 font-mono text-gray-300 text-xs">
                  { {{ rule.consequents.join(', ') }} }
                </td>
                <td class="py-1.5 pr-3 text-right font-mono text-xs text-gray-400">{{ (rule.support * 100).toFixed(2) }}%</td>
                <td class="py-1.5 pr-3 text-right font-mono text-xs text-gray-400">{{ (rule.confidence * 100).toFixed(1) }}%</td>
                <td class="py-1.5 text-right font-mono text-xs" :class="liftCls(rule.lift)">{{ rule.lift.toFixed(3) }}</td>
              </tr>
            </tbody>
          </table>
          <p class="text-xs text-gray-600 mt-2">
            Lift máximo observado: {{ maxLift.toFixed(3) }}.
            Para comparação: lift esperado por acaso = 1,000. A diferença está dentro do intervalo de confiança para N={{ data.n_draws.toLocaleString('pt-BR') }}.
          </p>
        </div>
      </div>

      <!-- DBSCAN vs KMeans explanation -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">DBSCAN vs K-Means — quando usar cada um?</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">K-Means</strong> requer o número de clusters k pré-definido, assume clusters esféricos
            e atribui todos os pontos a algum cluster.
            É sensível a outliers e funciona melhor quando os dados têm estrutura convexa.
          </p>
          <p>
            <strong class="text-white">DBSCAN</strong> descobre k automaticamente, pode encontrar clusters de forma arbitrária
            e identifica pontos de ruído (outliers) que não pertencem a nenhum cluster.
            Requer dois hiperparâmetros: ε (raio de vizinhança) e MinPts (densidade mínima).
          </p>
          <p>
            Para os dados de loteria, ambos chegam ao mesmo resultado:
            <strong class="text-white">não existe estrutura real</strong>.
            Os {{ data.dbscan.n_noise }} outliers do DBSCAN e a silhueta ≈ 0 são evidências adicionais da distribuição uniforme dos números.
          </p>
          <p>
            <strong class="text-white">Apriori</strong> nasce do mineração de dados transacional (cesta de mercado).
            Aplicado à loteria, busca pares de números que "co-ocorrem" mais do que o esperado.
            O lift máximo de {{ maxLift.toFixed(2) }} é marginalmente acima de 1,0 — mas dentro do ruído amostral.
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

const DBSCAN_COLORS = ['#ef4444', '#38bdf8', '#34d399', '#facc15', '#a78bfa', '#f97316', '#fb7185'];

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));
const { data, loading, error, load } = useAnalysis(() => analysisApi.rules(lotteryId.value));

function liftCls(lift: number) {
  if (lift > 1.2) return 'text-yellow-400';
  if (lift < 0.8) return 'text-blue-400';
  return 'text-gray-400';
}

const maxLift = computed(() => {
  const rules = data.value?.apriori.rules;
  if (!rules?.length) return 1.0;
  return Math.max(...rules.map((r) => r.lift));
});

// DBSCAN scatter — one trace per label
const dbscanData = computed(() => {
  if (!data.value) return [];
  const db = data.value.dbscan;
  const uniqueLabels = [...new Set(db.labels)].sort((a, b) => a - b);
  return uniqueLabels.map((lbl) => {
    const idxs = db.labels.map((l, i) => (l === lbl ? i : -1)).filter((i) => i >= 0);
    const isNoise = lbl === -1;
    return {
      type: 'scatter', mode: 'markers+text',
      name: isNoise ? 'Ruído' : `Cluster ${lbl}`,
      x: idxs.map((i) => db.x[i]),
      y: idxs.map((i) => db.y[i]),
      text: idxs.map((i) => String(db.numbers[i])),
      textposition: 'top center',
      textfont: { size: 9, color: '#d1d5db' },
      marker: {
        color: isNoise ? '#6b7280' : DBSCAN_COLORS[lbl % DBSCAN_COLORS.length],
        size: 12, opacity: isNoise ? 0.4 : 0.85,
        symbol: isNoise ? 'x' : 'circle',
      },
    };
  });
});
const dbscanLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 360,
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'PC1', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'PC2', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// Lift distribution of top rules
const liftDistData = computed(() => {
  if (!data.value?.apriori.rules?.length) return [];
  const lifts = data.value.apriori.rules.map((r) => r.lift);
  return [
    {
      type: 'histogram',
      x: lifts,
      nbinsx: 20,
      marker: { color: '#6366f1', opacity: 0.7 },
      name: 'Lift observado',
    },
    {
      type: 'scatter', mode: 'lines',
      x: [1, 1], y: [0, 30],
      line: { color: '#6b7280', dash: 'dash', width: 2 },
      name: 'Lift esperado (=1)', showlegend: true,
    },
  ];
});
const liftDistLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 230,
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Lift', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Nº de regras', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
  barmode: 'overlay',
}));

onMounted(load);
</script>
