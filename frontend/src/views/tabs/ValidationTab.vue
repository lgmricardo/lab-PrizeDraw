<template>
  <div class="space-y-6">
    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-16">
      <div class="text-center">
        <div class="w-10 h-10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-gray-400 text-sm">Executando validação temporal… pode levar 20–40 s</p>
      </div>
    </div>

    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <template v-if="!loading && data">
      <!-- Verdict banner -->
      <div class="card" :class="verdictCardClass">
        <div class="flex items-start gap-3">
          <span class="text-2xl">{{ verdictIcon }}</span>
          <div>
            <p class="font-semibold text-white">{{ verdictTitle }}</p>
            <p class="text-sm mt-1" :class="verdictTextClass">{{ data.verdict }}</p>
          </div>
        </div>
      </div>

      <!-- Period strip -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div class="card">
          <p class="text-xs text-gray-500 mb-1">Período de treino (80%)</p>
          <p class="text-white font-semibold">{{ data.n_train.toLocaleString('pt-BR') }} sorteios</p>
          <p class="text-gray-400 text-sm">{{ fmtDate(data.train_period.first) }} → {{ fmtDate(data.train_period.last) }}</p>
        </div>
        <div class="card">
          <p class="text-xs text-gray-500 mb-1">Período de teste (20%)</p>
          <p class="text-white font-semibold">{{ data.n_test.toLocaleString('pt-BR') }} sorteios</p>
          <p class="text-gray-400 text-sm">{{ fmtDate(data.test_period.first) }} → {{ fmtDate(data.test_period.last) }}</p>
        </div>
      </div>

      <!-- Model comparison table -->
      <div class="card">
        <h2 class="font-semibold text-white mb-4">Resultados no Conjunto de Teste</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-800 text-left text-gray-400">
                <th class="pb-2 pr-4 font-medium">Modelo</th>
                <th class="pb-2 pr-4 font-medium text-right">AUC</th>
                <th class="pb-2 pr-4 font-medium text-right">Brier</th>
                <th class="pb-2 pr-4 font-medium text-right">Log-Loss</th>
                <th class="pb-2 font-medium text-gray-500">Descrição</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="m in data.model_results"
                :key="m.name"
                class="border-b border-gray-800/50"
              >
                <td class="py-2 pr-4 text-gray-200 font-medium">{{ m.name }}</td>
                <td class="py-2 pr-4 text-right font-mono" :class="aucClass(m.auc)">{{ m.auc.toFixed(3) }}</td>
                <td class="py-2 pr-4 text-right font-mono text-gray-400">{{ m.brier.toFixed(4) }}</td>
                <td class="py-2 pr-4 text-right font-mono text-gray-400">{{ m.log_loss.toFixed(4) }}</td>
                <td class="py-2 text-gray-500 text-xs">{{ m.description }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="text-xs text-gray-600 mt-3">
          Brier score ideal para p=0,10: 0,10 × (1−0,10) = 0,090. Log-loss ideal: −0,10×ln(0,10) − 0,90×ln(0,90) ≈ 0,325.
          Qualquer modelo próximo desses valores está essencialmente adivinhando.
        </p>
      </div>

      <!-- ROC curves + Rolling AUC -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- ROC -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Curvas ROC</h2>
          <p class="text-xs text-gray-500 mb-3">
            A diagonal cinza representa predição aleatória (AUC = 0,50).
            Modelos úteis ficariam acima dela — aqui estão sobrepostos.
          </p>
          <PlotlyChart :data="rocData" :layout="rocLayout" />
        </div>

        <!-- Rolling AUC -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">AUC ao Longo do Tempo (janela: 50 sorteios)</h2>
          <p class="text-xs text-gray-500 mb-3">
            AUC calculada em janelas deslizantes de 50 sorteios consecutivos do conjunto de teste.
            Flutuação em torno de 0,50 é esperada para dados aleatórios.
          </p>
          <PlotlyChart :data="rollingAucData" :layout="rollingLayout" />
        </div>
      </div>

      <!-- Calibration + AUC Histogram -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Calibration -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Curva de Calibração</h2>
          <p class="text-xs text-gray-500 mb-3">
            Eixo X: probabilidade prevista. Eixo Y: frequência real observada.
            Um modelo perfeito seguiria a diagonal. Modelos bem calibrados estimam p ≈ 10%.
          </p>
          <PlotlyChart :data="calibrationData" :layout="calibrationLayout" />
        </div>

        <!-- AUC histogram -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Distribuição de AUC por Número</h2>
          <p class="text-xs text-gray-500 mb-3">
            Histograma da AUC calculada individualmente para cada um dos 60 números.
            Concentração em torno de 0,50 confirma ausência de previsibilidade.
          </p>
          <PlotlyChart :data="aucHistData" :layout="aucHistLayout" />
        </div>
      </div>

      <!-- Honest conclusion -->
      <div class="card border-green-900/40 bg-green-950/10">
        <h3 class="text-green-400 font-semibold text-sm mb-2">Conclusão honesta</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Nenhum modelo de ML consegue superar o acaso na predição de loterias.</strong>
            Isso não é uma limitação dos modelos — é uma propriedade matemática dos sorteios aleatórios uniformes.
          </p>
          <p>
            Cada sorteio é um evento <em>independente e identicamente distribuído</em>.
            O histórico de aparições, frequências, atrasos e padrões de co-ocorrência são epifenômenos
            do acaso — não causas de futuros sorteios.
          </p>
          <p>
            O verdadeiro aprendizado desta análise não é "qual número escolher",
            mas <strong class="text-white">como avaliar evidências estatísticas</strong>:
            chi-quadrado, AUC, Bayes factors — todos convergem para a mesma resposta: aleatoriedade.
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
const { data, loading, error, load } = useAnalysis(() => analysisApi.validation(lotteryId.value));

function fmtDate(s: string) {
  return new Date(s + 'T00:00:00').toLocaleDateString('pt-BR');
}

function aucClass(auc: number) {
  return Math.abs(auc - 0.5) < 0.01 ? 'text-gray-300' : 'text-yellow-400';
}

// ── Verdict helpers ───────────────────────────────────────────────────────────
const verdictCardClass = computed(() => {
  const c = data.value?.verdict_class;
  if (c === 'ok')      return 'border-green-900/60 bg-green-950/10';
  if (c === 'warning') return 'border-yellow-900/60 bg-yellow-950/10';
  return 'border-brand-900/40 bg-brand-950/10';
});
const verdictIcon = computed(() => {
  const c = data.value?.verdict_class;
  if (c === 'ok') return '✅';
  if (c === 'warning') return '⚠️';
  return 'ℹ️';
});
const verdictTitle = computed(() => {
  const c = data.value?.verdict_class;
  if (c === 'ok') return 'Loteria imprevisível — resultado esperado';
  if (c === 'warning') return 'Melhora marginal — dentro do ruído estatístico';
  return 'Resultado inesperado — investigar';
});
const verdictTextClass = computed(() => {
  const c = data.value?.verdict_class;
  if (c === 'ok') return 'text-green-300';
  if (c === 'warning') return 'text-yellow-300';
  return 'text-brand-300';
});

// ── ROC curves ────────────────────────────────────────────────────────────────
const rocData = computed(() => {
  if (!data.value) return [];
  const traces = data.value.roc_traces.map((t) => ({
    type: 'scatter',
    mode: 'lines',
    name: `${t.name} (AUC = ${t.auc.toFixed(3)})`,
    x: t.fpr,
    y: t.tpr,
    line: { color: t.color, width: 2 },
  }));
  traces.push({
    type: 'scatter',
    mode: 'lines',
    name: 'Baseline (AUC = 0.500)',
    x: [0, 1],
    y: [0, 1],
    line: { color: '#6b7280', dash: 'dash', width: 1 } as any,
  });
  return traces;
});
const rocLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT,
  height: 300,
  margin: { l: 50, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Falsos Positivos', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0, 1] },
  yaxis: { title: { text: 'Verdadeiros Positivos', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0, 1] },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// ── Rolling AUC ───────────────────────────────────────────────────────────────
const rollingAucData = computed(() => {
  if (!data.value) return [];
  const r = data.value.rolling_auc;
  return [
    {
      type: 'scatter',
      mode: 'lines+markers',
      name: 'Regressão Logística',
      x: r.contests,
      y: r.lr,
      line: { color: '#38bdf8', width: 2 },
      marker: { size: 4 },
    },
    {
      type: 'scatter',
      mode: 'lines+markers',
      name: 'Random Forest',
      x: r.contests,
      y: r.rf,
      line: { color: '#34d399', width: 2 },
      marker: { size: 4, symbol: 'square' },
    },
  ];
});
const rollingLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT,
  height: 300,
  margin: { l: 55, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Concurso', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'AUC', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0.3, 0.7] },
  shapes: [{ type: 'line', x0: data.value?.rolling_auc.contests[0] ?? 0, x1: data.value?.rolling_auc.contests.at(-1) ?? 0, y0: 0.5, y1: 0.5, line: { color: '#6b7280', dash: 'dash', width: 1 } }],
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// ── Calibration ───────────────────────────────────────────────────────────────
const calibrationData = computed(() => {
  if (!data.value) return [];
  const traces = data.value.calibration_traces.map((t) => ({
    type: 'scatter',
    mode: 'lines+markers',
    name: t.name,
    x: t.prob_pred,
    y: t.prob_true,
    line: { color: t.color, width: 2 },
    marker: { size: 5 },
  }));
  traces.push({
    type: 'scatter',
    mode: 'lines',
    name: 'Perfeita',
    x: [0, 0.2],
    y: [0, 0.2],
    line: { color: '#6b7280', dash: 'dot', width: 1 } as any,
  });
  return traces;
});
const calibrationLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT,
  height: 300,
  margin: { l: 55, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Probabilidade prevista', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Frequência observada', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// ── AUC histogram ─────────────────────────────────────────────────────────────
const aucHistData = computed(() => {
  if (!data.value) return [];
  const h = data.value.auc_histogram;
  return [
    {
      type: 'bar',
      name: 'LR',
      x: h.x,
      y: h.lr,
      marker: { color: '#38bdf8', opacity: 0.7 },
    },
    {
      type: 'bar',
      name: 'RF',
      x: h.x,
      y: h.rf,
      marker: { color: '#34d399', opacity: 0.7 },
    },
  ];
});
const aucHistLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT,
  height: 300,
  margin: { l: 50, r: 20, t: 10, b: 50 },
  barmode: 'overlay',
  xaxis: { title: { text: 'AUC', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Nº de números', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  shapes: [{ type: 'line', x0: 0.5, x1: 0.5, y0: 0, y1: 25, line: { color: '#6b7280', dash: 'dash', width: 1.5 } }],
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

onMounted(load);
</script>
