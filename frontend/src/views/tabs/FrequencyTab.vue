<template>
  <div class="space-y-6">
    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-16">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <!-- Error -->
    <div v-else-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <!-- No data -->
    <div v-else-if="data?.summary.n_draws === 0" class="card text-center py-10">
      <p class="text-3xl mb-2">📊</p>
      <p class="text-gray-400">Importe sorteios na aba <RouterLink :to="`/lotteries/${lotteryId}/data`" class="text-brand-400 hover:underline">Dados</RouterLink> para ver a análise de frequência.</p>
    </div>

    <template v-else-if="data">
      <!-- Chi-squared verdict banner -->
      <div class="card flex items-start gap-3" :class="chi2BannerClass">
        <span class="text-2xl leading-none flex-shrink-0">{{ chi2Icon }}</span>
        <div>
          <p class="font-semibold text-sm">{{ data.summary.chi2_verdict }}</p>
          <p class="text-xs mt-0.5 opacity-75">
            χ²({{ data.summary.n_draws > 0 ? (data.barChart.x.length - 1) : 0 }}) = {{ data.summary.chi2_statistic?.toFixed(2) ?? '—' }},
            p = {{ data.summary.chi2_p_value?.toFixed(4) ?? '—' }} ·
            freqência esperada: {{ (data.summary.expected_frequency * 100).toFixed(2) }}% por número
          </p>
        </div>
      </div>

      <!-- Bar chart: Frequency per number -->
      <div class="card">
        <div class="flex items-start justify-between mb-1">
          <h2 class="font-semibold text-white">Frequência por número</h2>
          <span class="text-xs text-gray-500">{{ data.summary.n_draws.toLocaleString('pt-BR') }} sorteios</span>
        </div>
        <p class="text-xs text-gray-500 mb-3">
          Linha tracejada = valor esperado sob uniformidade ({{ data.barChart.expected_y.toFixed(1) }} ocorrências).
          Cor: <span class="text-red-400">vermelho/laranja</span> = acima da média (z&gt;1),
          <span class="text-sky-400">azul</span> = abaixo (z&lt;-1).
        </p>
        <PlotlyChart :data="barChartData" :layout="barChartLayout" :height="360" />
      </div>

      <!-- Hot / Cold ranking -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div class="card">
          <h3 class="font-semibold text-white mb-3 flex items-center gap-2">
            <span class="text-orange-400">🔥</span> Top 10 mais frequentes
          </h3>
          <div class="space-y-2">
            <div
              v-for="(item, idx) in data.ranking.hot"
              :key="item.number"
              class="flex items-center gap-3"
            >
              <span class="text-xs text-gray-600 w-4 text-right">{{ idx + 1 }}</span>
              <span class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-orange-900/40 border border-orange-800 text-orange-300 text-xs font-mono font-bold flex-shrink-0">
                {{ item.number.toString().padStart(2, '0') }}
              </span>
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2">
                  <div class="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      class="h-full bg-orange-500 rounded-full"
                      :style="{ width: `${(item.count / data!.ranking.hot[0].count) * 100}%` }"
                    ></div>
                  </div>
                  <span class="text-xs text-gray-300 font-mono flex-shrink-0">{{ item.count }}</span>
                </div>
                <p class="text-xs text-gray-600 mt-0.5">z={{ item.zscore.toFixed(2) }} · atraso={{ item.delay }}</p>
              </div>
            </div>
          </div>
        </div>

        <div class="card">
          <h3 class="font-semibold text-white mb-3 flex items-center gap-2">
            <span class="text-sky-400">🧊</span> Top 10 menos frequentes
          </h3>
          <div class="space-y-2">
            <div
              v-for="(item, idx) in data.ranking.cold"
              :key="item.number"
              class="flex items-center gap-3"
            >
              <span class="text-xs text-gray-600 w-4 text-right">{{ idx + 1 }}</span>
              <span class="inline-flex items-center justify-center w-8 h-8 rounded-full bg-sky-900/40 border border-sky-800 text-sky-300 text-xs font-mono font-bold flex-shrink-0">
                {{ item.number.toString().padStart(2, '0') }}
              </span>
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2">
                  <div class="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      class="h-full bg-sky-500 rounded-full"
                      :style="{ width: `${(item.count / data!.ranking.hot[0].count) * 100}%` }"
                    ></div>
                  </div>
                  <span class="text-xs text-gray-300 font-mono flex-shrink-0">{{ item.count }}</span>
                </div>
                <p class="text-xs text-gray-600 mt-0.5">z={{ item.zscore.toFixed(2) }} · atraso={{ item.delay }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Trend chart: overall vs last 50 vs last 100 -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Tendência — frequência relativa</h2>
        <p class="text-xs text-gray-500 mb-3">
          Compara a frequência geral com os últimos 50 e 100 sorteios. Divergências revelam números "aquecendo" ou "esfriando".
        </p>
        <PlotlyChart :data="trendChartData" :layout="trendLayout" :height="300" />
      </div>

      <!-- Heatmap: frequency by year -->
      <div v-if="data.heatmap.x.length > 1" class="card">
        <h2 class="font-semibold text-white mb-1">Heatmap — frequência por ano</h2>
        <p class="text-xs text-gray-500 mb-3">
          Cada célula mostra quantas vezes o número saiu naquele ano. Padrões verticais (colunas) seriam suspeitos; o esperado é ruído sem estrutura.
        </p>
        <PlotlyChart :data="heatmapData" :layout="heatmapLayout" :height="520" />
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Como interpretar</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Z-score:</strong> mede quantos desvios-padrão o número está da frequência esperada.
            |z| &lt; 2 é considerado normal; |z| &gt; 2 pode indicar desvio, mas com 60 números é esperado que ~3 excedam esse limiar só por acaso (regra dos 5%).
          </p>
          <p>
            <strong class="text-white">Qui-quadrado:</strong> testa se a distribuição inteira é compatível com uniformidade (H₀).
            Rejeitar H₀ não significa que você pode prever o próximo número — apenas que há desvio estatístico no histórico.
          </p>
          <p>
            <strong class="text-white">Atraso:</strong> quantos sorteios atrás o número apareceu pela última vez.
            Pela propriedade da memória zero (independência), atraso alto não aumenta a probabilidade futura.
          </p>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import PlotlyChart from '@/components/charts/PlotlyChart.vue';
import { analysisApi, useAnalysis } from '@/composables/useAnalysisApi';

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));

const { data, loading, error, load } = useAnalysis(() => analysisApi.frequency(lotteryId.value));

// ─── Chi-squared banner ───────────────────────────────────────────────────────

const chi2BannerClass = computed(() => {
  const p = data.value?.summary.chi2_p_value;
  if (p === null || p === undefined) return 'border-gray-700 bg-gray-800/30';
  if (p < 0.05) return 'border-red-900/60 bg-red-950/20 text-red-300';
  return 'border-green-900/60 bg-green-950/20 text-green-300';
});

const chi2Icon = computed(() => {
  const p = data.value?.summary.chi2_p_value;
  if (p === null || p === undefined) return '❓';
  return p < 0.05 ? '⚠️' : '✅';
});

// ─── Bar chart ────────────────────────────────────────────────────────────────

const barChartData = computed(() => {
  if (!data.value) return [];
  const { x, y, colors, hovertext, expected_y } = data.value.barChart;
  return [
    {
      type: 'bar',
      x,
      y,
      marker: { color: colors },
      hovertext,
      hoverinfo: 'text',
      name: 'Contagem',
    },
    {
      type: 'scatter',
      mode: 'lines',
      x: [x[0] - 0.5, x[x.length - 1] + 0.5],
      y: [expected_y, expected_y],
      line: { color: '#4b5563', dash: 'dot', width: 1.5 },
      hoverinfo: 'skip',
      name: 'Esperado',
      showlegend: true,
    },
  ] as any[];
});

const barChartLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'Ocorrências' } },
  bargap: 0.1,
  showlegend: true,
  legend: { x: 1, xanchor: 'right', y: 1 },
}));

// ─── Trend chart ──────────────────────────────────────────────────────────────

const trendChartData = computed(() => {
  if (!data.value) return [];
  const { numbers, overall, last50, last100 } = data.value.trend;
  return [
    { type: 'scatter', mode: 'lines', x: numbers, y: overall, name: 'Geral', line: { color: '#6b7280', width: 1.5 } },
    { type: 'scatter', mode: 'lines', x: numbers, y: last100, name: 'Últimos 100', line: { color: '#38bdf8', width: 1.5 } },
    { type: 'scatter', mode: 'lines', x: numbers, y: last50, name: 'Últimos 50', line: { color: '#f97316', width: 2 } },
  ] as any[];
});

const trendLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'Frequência relativa' }, tickformat: '.2%' },
  legend: { orientation: 'h', x: 0, y: -0.2 },
}));

// ─── Heatmap ─────────────────────────────────────────────────────────────────

const heatmapData = computed(() => {
  if (!data.value) return [];
  const { z, x, y } = data.value.heatmap;
  return [
    {
      type: 'heatmap',
      z,
      x,
      y,
      colorscale: [
        [0, '#0c1a2e'],
        [0.3, '#0369a1'],
        [0.6, '#0ea5e9'],
        [1, '#f97316'],
      ],
      showscale: true,
      colorbar: { thickness: 12, len: 0.8, tickfont: { size: 10 } },
      hovertemplate: 'Nº %{y} · %{x}: %{z} vezes<extra></extra>',
    },
  ] as any[];
});

const heatmapLayout = computed(() => ({
  xaxis: { title: { text: 'Ano' }, type: 'category' },
  yaxis: { title: { text: 'Número' }, dtick: 5 },
  margin: { t: 24, r: 60, b: 48, l: 52 },
}));

onMounted(load);
</script>
