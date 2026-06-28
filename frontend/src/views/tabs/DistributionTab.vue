<template>
  <div class="space-y-6">
    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-16">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <!-- Error -->
    <div v-else-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <!-- No data -->
    <div v-else-if="data?.summary && data.histogram.x.length === 0" class="card text-center py-10">
      <p class="text-3xl mb-2">📈</p>
      <p class="text-gray-400">Importe sorteios para ver a análise de distribuição.</p>
    </div>

    <template v-else-if="data">
      <!-- Summary stats strip -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.mean.toFixed(1) }}</p>
          <p class="text-xs text-gray-400 mt-1">Soma média</p>
          <p class="text-xs text-gray-600">teórica: {{ data.summary.theoretical_mean }}</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.std.toFixed(1) }}</p>
          <p class="text-xs text-gray-400 mt-1">Desvio padrão</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.min }} – {{ data.summary.max }}</p>
          <p class="text-xs text-gray-400 mt-1">Mín – Máx</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold" :class="normalityClass">
            {{ normalityLabel }}
          </p>
          <p class="text-xs text-gray-400 mt-1">Normalidade (p)</p>
          <p class="text-xs text-gray-600">p = {{ data.summary.normality_p_value?.toFixed(4) ?? '—' }}</p>
        </div>
      </div>

      <!-- Histogram -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Histograma da soma das dezenas</h2>
        <p class="text-xs text-gray-500 mb-3">
          Pelo Teorema Central do Limite, somas de variáveis aleatórias tendem à normal. A linha vertical mostra
          a média teórica ({{ data.summary.theoretical_mean }}).
        </p>
        <PlotlyChart :data="histogramData" :layout="histogramLayout" :height="320" />
      </div>

      <!-- Boxplot by year -->
      <div v-if="data.boxplot.traces.length > 0" class="card">
        <h2 class="font-semibold text-white mb-1">Boxplot da soma por ano</h2>
        <p class="text-xs text-gray-500 mb-3">
          Mediana, quartis e outliers por ano. Variações entre anos indicam mudanças no comportamento dos sorteios
          — ou simplesmente flutuação amostral normal.
        </p>
        <PlotlyChart :data="boxplotData" :layout="boxplotLayout" :height="340" />
      </div>

      <!-- Scatter: frequency vs delay -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Dispersão — frequência × atraso</h2>
        <p class="text-xs text-gray-500 mb-3">
          Cada ponto é um número. Eixo X = total de ocorrências; eixo Y = sorteios desde a última aparição.
          Sob independência, não deve haver correlação — números "frios" não ficam "devendo".
        </p>
        <PlotlyChart :data="scatterData" :layout="scatterLayout" :height="340" />
      </div>

      <!-- Parity + Decades side by side -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <!-- Parity -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Distribuição de paridade</h2>
          <p class="text-xs text-gray-500 mb-1">
            Quantos sorteios tiveram exatamente 0, 1, 2... dezenas pares.
            Média de pares por sorteio: <strong class="text-gray-300">{{ data.parity.mean_even.toFixed(2) }}</strong>.
          </p>
          <PlotlyChart :data="parityData" :layout="parityLayout" :height="280" />
        </div>

        <!-- Decades -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Distribuição por dezena</h2>
          <p class="text-xs text-gray-500 mb-1">
            Ocorrências por faixa de números. Linha tracejada = esperado sob uniformidade
            ({{ data.decades.expected_y.toFixed(0) }} por faixa).
          </p>
          <PlotlyChart :data="decadesData" :layout="decadesLayout" :height="280" />
        </div>
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Como interpretar</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Histograma da soma:</strong> pela teoria combinatória, a soma de <em>k</em> dezenas
            sorteadas sem reposição de 1...<em>N</em> tem distribuição hipergeométrica, que se aproxima de uma
            normal para <em>N</em> grande. Assimetrias visíveis seriam surpreendentes.
          </p>
          <p>
            <strong class="text-white">Paridade:</strong> sob uniformidade perfeita, a proporção de pares é
            floor(<em>N</em>/2)/<em>N</em>. Desvios persistentes sugereriam viés no mecanismo de sorteio.
          </p>
          <p>
            <strong class="text-white">Dezenas:</strong> se algumas faixas aparecem consistentemente acima ou abaixo
            do esperado, isso seria capturado pelo qui-quadrado da Aba 5.
          </p>
          <p>
            <strong class="text-white">Scatter freq × atraso:</strong> pela propriedade de memória zero da distribuição uniforme,
            frequência passada e atraso atual são estatisticamente independentes. Correlação negativa forte seria evidência de
            não-aleatoriedade — mas correlação moderada pode surgir por puro acaso em amostras finitas.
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

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));

const { data, loading, error, load } = useAnalysis(() => analysisApi.distribution(lotteryId.value));

// ─── Normalidade ──────────────────────────────────────────────────────────────

const normalityClass = computed(() => {
  const p = data.value?.summary.normality_p_value;
  if (p === null || p === undefined) return 'text-gray-500';
  return p >= 0.05 ? 'text-green-400' : 'text-yellow-400';
});

const normalityLabel = computed(() => {
  const p = data.value?.summary.normality_p_value;
  if (p === null || p === undefined) return '—';
  return p >= 0.05 ? 'Normal ✓' : 'Não-normal';
});

// ─── Histogram ───────────────────────────────────────────────────────────────

const histogramData = computed(() => {
  if (!data.value) return [];
  return [
    {
      type: 'histogram',
      x: data.value.histogram.x,
      nbinsx: 50,
      marker: { color: '#0ea5e9', opacity: 0.8 },
      name: 'Soma',
    },
  ] as any[];
});

const histogramLayout = computed(() => ({
  xaxis: { title: { text: 'Soma das dezenas' } },
  yaxis: { title: { text: 'Frequência' } },
  bargap: 0.05,
  legend: { orientation: 'h', x: 0, y: -0.2 },
  // Vertical line via shape uses paper coordinates — immune to y-axis scale
  shapes: data.value
    ? [
        {
          type: 'line',
          x0: data.value.summary.theoretical_mean,
          x1: data.value.summary.theoretical_mean,
          y0: 0,
          y1: 1,
          yref: 'paper',
          line: { color: '#f97316', dash: 'dot', width: 2 },
        },
      ]
    : [],
  annotations: data.value
    ? [
        {
          x: data.value.summary.theoretical_mean,
          y: 1,
          yref: 'paper',
          text: `Média teórica<br>${data.value.summary.theoretical_mean}`,
          showarrow: false,
          xanchor: 'left',
          font: { color: '#f97316', size: 10 },
          xshift: 6,
        },
      ]
    : [],
}));

// ─── Boxplot ─────────────────────────────────────────────────────────────────

const boxplotData = computed(() => {
  if (!data.value) return [];
  return data.value.boxplot.traces.map((t) => ({
    type: 'box',
    name: t.name,
    y: t.y,
    boxpoints: false,
    marker: { color: '#0ea5e9' },
    line: { color: '#0284c7' },
    fillcolor: '#0369a1',
  })) as any[];
});

const boxplotLayout = computed(() => ({
  xaxis: { title: { text: 'Ano' } },
  yaxis: { title: { text: 'Soma das dezenas' } },
  showlegend: false,
}));

// ─── Parity ──────────────────────────────────────────────────────────────────

const parityData = computed(() => {
  if (!data.value) return [];
  return [
    {
      type: 'bar',
      x: data.value.parity.x,
      y: data.value.parity.y,
      marker: {
        color: data.value.parity.y.map((_, i) => {
          const colors = ['#6366f1', '#38bdf8', '#0ea5e9', '#0284c7', '#0369a1', '#1e40af', '#1d4ed8'];
          return colors[i % colors.length];
        }),
      },
      name: 'Sorteios',
    },
  ] as any[];
});

const parityLayout = computed(() => ({
  xaxis: { title: { text: 'Dezenas pares no sorteio' } },
  yaxis: { title: { text: 'Nº de sorteios' } },
  showlegend: false,
}));

// ─── Scatter: frequency × delay ──────────────────────────────────────────────

const scatterData = computed(() => {
  if (!data.value) return [];
  const { x, y, text, colors } = data.value.scatter;
  return [
    {
      type: 'scatter',
      mode: 'markers',
      x,
      y,
      text,
      hoverinfo: 'text',
      marker: {
        color: colors,
        size: 8,
        opacity: 0.85,
        line: { color: '#111827', width: 1 },
      },
      name: 'Número',
    },
  ] as any[];
});

const scatterLayout = computed(() => ({
  xaxis: { title: { text: 'Frequência (contagem)' } },
  yaxis: { title: { text: 'Atraso (sorteios desde última aparição)' } },
  showlegend: false,
}));

// ─── Decades ─────────────────────────────────────────────────────────────────

const decadesData = computed(() => {
  if (!data.value) return [];
  const { x, y, expected_y } = data.value.decades;
  return [
    {
      type: 'bar',
      x,
      y,
      marker: { color: '#6366f1', opacity: 0.85 },
      name: 'Observado',
    },
    {
      type: 'scatter',
      mode: 'lines',
      x: [x[0], x[x.length - 1]],
      y: [expected_y, expected_y],
      line: { color: '#f97316', dash: 'dot', width: 2 },
      name: 'Esperado',
      hoverinfo: 'skip',
    },
  ] as any[];
});

const decadesLayout = computed(() => ({
  xaxis: { title: { text: 'Faixa' } },
  yaxis: { title: { text: 'Ocorrências totais' } },
  bargap: 0.2,
  legend: { orientation: 'h', x: 0, y: -0.25 },
}));

onMounted(load);
</script>
