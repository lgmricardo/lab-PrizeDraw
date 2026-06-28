<template>
  <div class="space-y-6">
    <!-- Loading -->
    <div v-if="loading" class="flex justify-center py-16">
      <div class="text-center">
        <div class="w-10 h-10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-gray-400 text-sm">Computando séries temporais…</p>
      </div>
    </div>

    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <template v-if="!loading && data">
      <!-- Summary strip -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Sorteios</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold" :class="data.ljung_box.all_insignificant ? 'text-green-400' : 'text-yellow-400'">
            {{ data.ljung_box.all_insignificant ? 'Ruído branco' : 'Autocorr.' }}
          </p>
          <p class="text-xs text-gray-400 mt-1">Ljung-Box soma</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-gray-200 font-mono">{{ data.gaps.mean_gap.toFixed(1) }}</p>
          <p class="text-xs text-gray-400 mt-1">Intervalo médio (esperado: {{ data.gaps.expected_mean_gap.toFixed(0) }})</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-gray-200 font-mono">{{ (data.autocorr_per_number.max_abs * 100).toFixed(1) }}%</p>
          <p class="text-xs text-gray-400 mt-1">Máx autocorr. lag-1 por número</p>
        </div>
      </div>

      <!-- ACF + PACF -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div class="card">
          <h2 class="font-semibold text-white mb-1">ACF — Autocorrelação da Soma</h2>
          <p class="text-xs text-gray-500 mb-3">
            Correlação da soma dos sorteios consigo mesma em <em>k</em> passos de atraso.
            Barras dentro das bandas pontilhadas (95% IC) indicam ausência de autocorrelação.
          </p>
          <PlotlyChart :data="acfData" :layout="acfLayout" />
        </div>
        <div class="card">
          <h2 class="font-semibold text-white mb-1">PACF — Autocorrelação Parcial</h2>
          <p class="text-xs text-gray-500 mb-3">
            Remove o efeito dos lags intermediários. Para ruído branco, PACF e ACF são indistinguíveis.
            Um spike no lag 1 + decaimento seria sinal de AR(1).
          </p>
          <PlotlyChart :data="pacfData" :layout="pacfLayout" />
        </div>
      </div>

      <!-- Ljung-Box -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Teste de Ljung-Box (p-valores por lag)</h2>
        <p class="text-xs text-gray-500 mb-1">
          Testa a hipótese nula de que todos os coeficientes de autocorrelação até o lag <em>m</em> são zero.
          p &gt; 0,05 → não rejeita H₀ (ruído branco). Linha vermelha pontilhada: nível de significância 0,05.
        </p>
        <p class="text-sm mt-1 mb-3" :class="data.ljung_box.all_insignificant ? 'text-green-400' : 'text-yellow-400'">
          {{ data.ljung_box.verdict }}
        </p>
        <PlotlyChart :data="lbData" :layout="lbLayout" />
      </div>

      <!-- Markov + Autocorr per number -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Markov -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Cadeia de Markov (lag 1)</h2>
          <p class="text-xs text-gray-500 mb-3">
            Para cada número: P(aparece no próximo | apareceu) vs P(aparece no próximo | não apareceu).
            Em um processo i.i.d., ambas devem igualar p =
            <strong class="text-white">{{ (data.markov.base_rate * 100).toFixed(1) }}%</strong>
            (linha cruzada). Desvio indica memória — que não deveríamos encontrar.
          </p>
          <PlotlyChart :data="markovData" :layout="markovLayout" />
        </div>

        <!-- Autocorrelation per number -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Autocorrelação Lag-1 por Número</h2>
          <p class="text-xs text-gray-500 mb-3">
            Para cada um dos {{ data.autocorr_per_number.numbers.length }} números, correlação de Pearson
            entre a sequência binária de aparições em t e t+1.
            Esperado: todos próximos de 0.
          </p>
          <PlotlyChart :data="autocorrData" :layout="autocorrLayout" />
        </div>
      </div>

      <!-- Gap distribution -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Distribuição de Intervalos entre Aparições</h2>
        <p class="text-xs text-gray-500 mb-1">
          Histograma do número de sorteios entre aparições consecutivas de cada número (pooled).
          A linha laranja é a distribuição Geométrica(p={{ data.markov.base_rate.toFixed(2) }}) esperada para eventos independentes.
        </p>
        <p class="text-sm mt-1 mb-3 text-gray-400">
          {{ data.gaps.verdict }}
        </p>
        <div class="grid grid-cols-3 gap-4 mb-4">
          <div class="text-center">
            <p class="text-xl font-bold text-white">{{ data.gaps.mean_gap.toFixed(2) }}</p>
            <p class="text-xs text-gray-500">Intervalo médio observado</p>
          </div>
          <div class="text-center">
            <p class="text-xl font-bold text-gray-400">{{ data.gaps.expected_mean_gap.toFixed(1) }}</p>
            <p class="text-xs text-gray-500">Intervalo médio esperado (1/p)</p>
          </div>
          <div class="text-center">
            <p class="text-xl font-bold font-mono" :class="data.gaps.ks_pval > 0.05 ? 'text-green-400' : 'text-yellow-400'">
              p={{ data.gaps.ks_pval.toFixed(3) }}
            </p>
            <p class="text-xs text-gray-500">KS test (Geométrica)</p>
          </div>
        </div>
        <PlotlyChart :data="gapData" :layout="gapLayout" />
      </div>

      <!-- Sum trend -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Tendência da Soma dos Sorteios</h2>
        <p class="text-xs text-gray-500 mb-3">
          Soma das 6 dezenas por sorteio ao longo do tempo. Média móvel (janela 50) em azul.
          Linha teórica <strong class="text-white">{{ data.sum_trend.theoretical_mean.toFixed(1) }}</strong>
          = k × (N+1)/2 em cinza. Ausência de tendência confirma estacionariedade.
        </p>
        <PlotlyChart :data="sumTrendData" :layout="sumTrendLayout" />
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Sobre esta análise</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">ACF e PACF</strong> são ferramentas clássicas de séries temporais.
            Para um processo i.i.d. (independente e identicamente distribuído), ambas devem ser zero para todo lag &gt; 0.
            A Mega-Sena exibe exatamente esse padrão: nenhuma estrutura temporal detectável.
          </p>
          <p>
            <strong class="text-white">O teste de Ljung-Box</strong> é um teste conjunto para múltiplos lags.
            Todos os p-valores acima de 0,05 confirmam ruído branco — os sorteios passados não contêm informação sobre o futuro.
          </p>
          <p>
            <strong class="text-white">Cadeia de Markov</strong>: se um número tivesse "memória" (e.g., efeito de esgotamento),
            P(aparece | apareceu) seria diferente de P(aparece | não apareceu).
            Aqui ambos convergem para a taxa base de {{ (data.markov.base_rate * 100).toFixed(0) }}%.
          </p>
          <p>
            <strong class="text-white">Distribuição de intervalos</strong>: sob independência, os gaps seguem distribuição
            Geométrica(p). A média observada ({{ data.gaps.mean_gap.toFixed(1) }}) iguala a esperada ({{ data.gaps.expected_mean_gap.toFixed(0) }}),
            confirmando que os números não "atrasam" nem "antecipam" aparições.
          </p>
        </div>
      </div>

      <!-- ARIMA -->
      <template v-if="data.arima">
        <div class="card">
          <h2 class="font-semibold text-white mb-1">ARIMA — Modelo de Séries Temporais</h2>
          <p class="text-xs text-gray-500 mb-3">
            ARIMA(p,d,q): p = termos AR, d = diferenciações para estacionariedade, q = termos MA.
            Entre {{ data.arima.models_compared.length }} candidatos, o menor AIC elegeu
            <strong class="text-white">ARIMA{{ data.arima.best_order.join('') }}</strong>
            (AIC = {{ data.arima.best_aic.toFixed(1) }}).
            ARIMA(0,0,0) = ruído branco puro — confirmação matemática de que não há estrutura temporal explorável.
          </p>

          <!-- Model comparison table -->
          <div class="overflow-x-auto mb-4">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b border-gray-800 text-left text-gray-400">
                  <th class="pb-2 pr-4 font-medium">Ordem (p,d,q)</th>
                  <th class="pb-2 pr-4 font-medium text-right">AIC</th>
                  <th class="pb-2 font-medium text-right">BIC</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="m in data.arima.models_compared" :key="m.order.join()"
                  class="border-b border-gray-800/30"
                  :class="m.order.join() === data.arima.best_order.join() ? 'bg-brand-950/20' : ''">
                  <td class="py-1.5 pr-4 font-mono" :class="m.order.join() === data.arima.best_order.join() ? 'text-brand-400 font-bold' : 'text-gray-300'">
                    ({{ m.order.join(', ') }})
                    <span v-if="m.order.join() === data.arima.best_order.join()" class="text-xs ml-1 text-brand-500">← melhor</span>
                  </td>
                  <td class="py-1.5 pr-4 text-right font-mono text-gray-400">{{ m.aic.toFixed(1) }}</td>
                  <td class="py-1.5 text-right font-mono text-gray-400">{{ m.bic.toFixed(1) }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Forecast chart -->
          <p class="text-xs text-gray-500 mb-2">Previsão 30 sorteios — Intervalo de Confiança 95%:</p>
          <PlotlyChart :data="arimaForecastData" :layout="arimaForecastLayout" />
        </div>

        <!-- Residuals ACF -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">ARIMA — ACF dos Resíduos</h2>
          <p class="text-xs text-gray-500 mb-3">
            Os resíduos do melhor modelo devem ser ruído branco (ACF ≈ 0 para todo lag &gt; 0).
            Se o modelo capturasse toda a estrutura dos dados, nenhuma autocorrelação residual existiria.
            Para ARIMA(0,0,0), o resíduo = série original, então o ACF dos resíduos ≡ ACF da série.
          </p>
          <PlotlyChart :data="arimaResidAcfData" :layout="arimaResidAcfLayout" />
        </div>
      </template>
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
const { data, loading, error, load } = useAnalysis(() => analysisApi.timeseries(lotteryId.value));

// ── ACF ───────────────────────────────────────────────────────────────────────
const acfData = computed(() => {
  if (!data.value) return [];
  const { lags, values, confidence } = data.value.acf;
  return [
    {
      type: 'bar',
      x: lags.slice(1),
      y: values.slice(1),
      marker: { color: values.slice(1).map((v) => (Math.abs(v) > confidence ? '#f97316' : '#6366f1')) },
      name: 'ACF',
    },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)], y: [confidence, confidence], line: { color: '#6b7280', dash: 'dot', width: 1 }, name: '+95% IC', showlegend: false },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)], y: [-confidence, -confidence], line: { color: '#6b7280', dash: 'dot', width: 1 }, name: '−95% IC', showlegend: false },
  ];
});
const acfLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 270,
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Lag', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'ACF', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [-0.15, 0.15] },
}));

// ── PACF ──────────────────────────────────────────────────────────────────────
const pacfData = computed(() => {
  if (!data.value) return [];
  const { lags, values, confidence } = data.value.pacf;
  return [
    {
      type: 'bar',
      x: lags.slice(1),
      y: values.slice(1),
      marker: { color: values.slice(1).map((v) => (Math.abs(v) > confidence ? '#f97316' : '#34d399')) },
      name: 'PACF',
    },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)], y: [confidence, confidence], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)], y: [-confidence, -confidence], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
  ];
});
const pacfLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 270,
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Lag', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'PACF', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [-0.15, 0.15] },
}));

// ── Ljung-Box ─────────────────────────────────────────────────────────────────
const lbData = computed(() => {
  if (!data.value) return [];
  const lb = data.value.ljung_box;
  return [
    {
      type: 'scatter', mode: 'markers',
      x: lb.lags,
      y: lb.p_values,
      marker: { color: lb.p_values.map((p) => (p > 0.05 ? '#34d399' : '#ef4444')), size: 8 },
      name: 'p-valor',
    },
    { type: 'scatter', mode: 'lines', x: [0, 21], y: [0.05, 0.05], line: { color: '#ef4444', dash: 'dash', width: 1.5 }, name: 'α=0,05', showlegend: false },
  ];
});
const lbLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 240,
  margin: { l: 55, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Lag', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'p-valor', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0, 1] },
}));

// ── Markov ────────────────────────────────────────────────────────────────────
const markovData = computed(() => {
  if (!data.value) return [];
  const mk = data.value.markov;
  return [
    {
      type: 'scatter', mode: 'markers',
      x: mk.p_given_not_appeared,
      y: mk.p_given_appeared,
      text: mk.numbers.map((n) => `Número ${n}`),
      marker: { color: '#6366f1', size: 6, opacity: 0.7 },
      hovertemplate: '%{text}<br>P(|não apareceu)=%{x:.3f}<br>P(|apareceu)=%{y:.3f}<extra></extra>',
      name: 'Número',
    },
    {
      type: 'scatter', mode: 'lines', x: [0, 0.2], y: [mk.base_rate, mk.base_rate],
      line: { color: '#6b7280', dash: 'dot', width: 1 }, name: 'taxa base (horizontal)', showlegend: false,
    },
    {
      type: 'scatter', mode: 'lines', x: [mk.base_rate, mk.base_rate], y: [0, 0.2],
      line: { color: '#6b7280', dash: 'dot', width: 1 }, name: 'taxa base (vertical)', showlegend: false,
    },
  ];
});
const markovLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 300,
  margin: { l: 55, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'P(aparece | não apareceu no draw anterior)', font: { color: '#9ca3af', size: 10 } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'P(aparece | apareceu no draw anterior)', font: { color: '#9ca3af', size: 10 } }, color: '#6b7280', gridcolor: '#374151' },
}));

// ── Autocorr per number ────────────────────────────────────────────────────────
const autocorrData = computed(() => {
  if (!data.value) return [];
  const ac = data.value.autocorr_per_number;
  const ci = data.value.acf.confidence;
  return [
    {
      type: 'bar',
      x: ac.numbers,
      y: ac.autocorr,
      marker: { color: ac.autocorr.map((v) => (Math.abs(v) > ci ? '#f97316' : '#6b7280')) },
      name: 'Autocorr. lag-1',
    },
    { type: 'scatter', mode: 'lines', x: [0, ac.numbers.at(-1)! + 1], y: [ci, ci], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
    { type: 'scatter', mode: 'lines', x: [0, ac.numbers.at(-1)! + 1], y: [-ci, -ci], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
  ];
});
const autocorrLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 260,
  margin: { l: 55, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Número', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Correlação lag-1', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [-0.15, 0.15] },
}));

// ── Gap distribution ──────────────────────────────────────────────────────────
const gapData = computed(() => {
  if (!data.value) return [];
  const g = data.value.gaps;
  return [
    {
      type: 'bar',
      x: g.bin_centers,
      y: g.observed,
      marker: { color: '#38bdf8', opacity: 0.6 },
      name: 'Observado',
    },
    {
      type: 'scatter', mode: 'lines',
      x: g.bin_centers,
      y: g.expected,
      line: { color: '#f97316', width: 2 },
      name: 'Geométrica(p)',
    },
  ];
});
const gapLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 280,
  margin: { l: 55, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Intervalo (sorteios)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Frequência (todos os números)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// ── ARIMA forecast ────────────────────────────────────────────────────────────
const arimaForecastData = computed(() => {
  if (!data.value?.arima) return [];
  const ar = data.value.arima;
  const st = data.value.sum_trend;
  const nHist = 150;
  const histContests = st.contests.slice(-nHist);
  const histSums = st.sums.slice(-nHist);
  const fcSteps = ar.forecast_mean.length;
  const lastContest = histContests.at(-1) ?? 0;
  const fcContests = Array.from({ length: fcSteps }, (_, i) => lastContest + i + 1);
  return [
    { type: 'scatter', mode: 'markers', name: 'Soma histórica', x: histContests, y: histSums, marker: { color: '#6b7280', size: 3, opacity: 0.4 } },
    {
      type: 'scatter', mode: 'lines', name: 'IC 95% superior', x: fcContests, y: ar.forecast_upper,
      line: { color: 'rgba(99,102,241,0.0)', width: 0 }, showlegend: false, hoverinfo: 'skip',
    },
    {
      type: 'scatter', mode: 'lines', name: 'IC 95%', x: fcContests, y: ar.forecast_lower,
      fill: 'tonexty', fillcolor: 'rgba(99,102,241,0.15)',
      line: { color: 'rgba(99,102,241,0.0)', width: 0 }, hoverinfo: 'skip',
    },
    { type: 'scatter', mode: 'lines', name: 'Previsão ARIMA', x: fcContests, y: ar.forecast_mean, line: { color: '#6366f1', width: 2 } },
  ];
});
const arimaForecastLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 280,
  margin: { l: 55, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Concurso', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Soma das dezenas', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

// ── ARIMA residuals ACF ────────────────────────────────────────────────────────
const arimaResidAcfData = computed(() => {
  if (!data.value?.arima) return [];
  const { resid_acf, resid_conf } = data.value.arima;
  const lags = resid_acf.map((_, i) => i + 1);
  return [
    { type: 'bar', x: lags, y: resid_acf, marker: { color: resid_acf.map((v) => (Math.abs(v) > resid_conf ? '#f97316' : '#34d399')) }, name: 'ACF resíduos' },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)! + 1], y: [resid_conf, resid_conf], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
    { type: 'scatter', mode: 'lines', x: [0, lags.at(-1)! + 1], y: [-resid_conf, -resid_conf], line: { color: '#6b7280', dash: 'dot', width: 1 }, showlegend: false },
  ];
});
const arimaResidAcfLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 240,
  margin: { l: 50, r: 20, t: 10, b: 40 },
  xaxis: { title: { text: 'Lag', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'ACF', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [-0.15, 0.15] },
}));

// ── Sum trend ─────────────────────────────────────────────────────────────────
const sumTrendData = computed(() => {
  if (!data.value) return [];
  const st = data.value.sum_trend;
  return [
    {
      type: 'scatter', mode: 'markers',
      x: st.contests, y: st.sums,
      marker: { color: '#6b7280', size: 2, opacity: 0.3 },
      name: 'Soma por sorteio',
    },
    {
      type: 'scatter', mode: 'lines',
      x: st.contests, y: st.rolling_mean,
      line: { color: '#38bdf8', width: 2 },
      name: 'Média móvel (50)',
    },
    {
      type: 'scatter', mode: 'lines',
      x: [st.contests[0], st.contests.at(-1)!],
      y: [st.theoretical_mean, st.theoretical_mean],
      line: { color: '#6b7280', dash: 'dash', width: 1.5 },
      name: `Teórica (${st.theoretical_mean.toFixed(1)})`,
    },
  ];
});
const sumTrendLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 300,
  margin: { l: 55, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Concurso', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { title: { text: 'Soma das dezenas', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  legend: { font: { color: '#9ca3af' }, bgcolor: 'transparent' },
}));

onMounted(load);
</script>
