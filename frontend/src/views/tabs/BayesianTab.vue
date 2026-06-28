<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex justify-center py-16">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <div v-else-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <div v-else-if="data?.summary.n_draws === 0" class="card text-center py-10">
      <p class="text-3xl mb-2">🎯</p>
      <p class="text-gray-400">Importe sorteios para executar a inferência bayesiana.</p>
    </div>

    <template v-else-if="data">
      <!-- Prior selector -->
      <div class="card flex items-center gap-4 flex-wrap">
        <div>
          <p class="text-sm font-medium text-white">Prior α₀ = β₀</p>
          <p class="text-xs text-gray-500 mt-0.5">Força da crença prévia de uniformidade</p>
        </div>
        <div class="flex gap-2 flex-wrap">
          <button
            v-for="ps in PRIOR_OPTIONS"
            :key="ps"
            @click="setPrior(ps)"
            class="px-3 py-1.5 rounded-lg text-sm font-mono transition-colors"
            :class="priorStrength === ps
              ? 'bg-brand-600 text-white'
              : 'bg-gray-800 text-gray-300 hover:bg-gray-700'"
          >
            {{ ps }}
          </button>
        </div>
        <div class="ml-auto text-right">
          <p class="text-xs text-gray-500">κ hierárquico</p>
          <p class="text-white font-mono text-sm">{{ data.summary.hyperparams.kappa.toFixed(1) }}</p>
        </div>
      </div>

      <!-- Summary cards -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.p_null_pct.toFixed(2) }}%</p>
          <p class="text-xs text-gray-400 mt-1">Prob. esperada (H₀)</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-orange-400">{{ data.summary.n_h1 }}</p>
          <p class="text-xs text-gray-400 mt-1">Evidência para H₁</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-sky-400">{{ data.summary.n_h0 }}</p>
          <p class="text-xs text-gray-400 mt-1">Evidência para H₀</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.mean_shrinkage_pct.toFixed(1) }}%</p>
          <p class="text-xs text-gray-400 mt-1">Shrinkage médio</p>
        </div>
      </div>

      <!-- Credible intervals chart -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Intervalos de credibilidade 95%</h2>
        <p class="text-xs text-gray-500 mb-3">
          Cinza = posterior ingênuo (independente); colorido = posterior hierárquico (shrinkage).
          Linha tracejada = probabilidade esperada sob uniformidade ({{ data.summary.p_null_pct.toFixed(2) }}%).
        </p>
        <PlotlyChart :data="ciChartData" :layout="ciLayout" :height="380" />
      </div>

      <!-- Posterior density + shrinkage scatter -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <!-- Posterior density for top-5 divergent -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Distribuições posteriores</h2>
          <p class="text-xs text-gray-500 mb-3">
            Top-5 números mais divergentes. Linha sólida = posterior hierárquico;
            tracejada = posterior ingênuo. Vertical = H₀.
          </p>
          <PlotlyChart :data="densityChartData" :layout="densityLayout" :height="320" />
        </div>

        <!-- Shrinkage scatter -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Shrinkage: MLE → hierárquico</h2>
          <p class="text-xs text-gray-500 mb-3">
            Cada ponto é um número. Diagonal = sem shrinkage. Pontos
            acima/abaixo da diagonal mostram a direção do encolhimento em direção à média da população.
          </p>
          <PlotlyChart :data="shrinkageData" :layout="shrinkageLayout" :height="320" />
        </div>
      </div>

      <!-- Bayes factors chart -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Fatores de Bayes — log₁₀(BF₁₀)</h2>
        <p class="text-xs text-gray-500 mb-3">
          BF₁₀ &gt; 1 → evidência de que o número <em>desvia</em> da uniformidade (H₁).
          BF₁₀ &lt; 1 → evidência de que o número <em>segue</em> a distribuição uniforme (H₀).
          Escala de Jeffreys: |log₁₀| &gt; 0,5 = forte; &gt; 1 = muito forte; &gt; 2 = decisivo.
        </p>
        <PlotlyChart :data="bfChartData" :layout="bfLayout" :height="300" />
      </div>

      <!-- Top divergent table -->
      <div class="card">
        <h2 class="font-semibold text-white mb-3">Top divergentes</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="text-left text-gray-500 text-xs border-b border-gray-800">
                <th class="pb-2">Nº</th>
                <th class="pb-2">Contagem</th>
                <th class="pb-2">MLE</th>
                <th class="pb-2">Hier.</th>
                <th class="pb-2">IC 95%</th>
                <th class="pb-2">log₁₀(BF)</th>
                <th class="pb-2">Evidência</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-800/50">
              <tr v-for="row in data.top_divergent" :key="row.number" class="text-gray-300">
                <td class="py-2 font-mono font-bold text-white">{{ row.number.toString().padStart(2, '0') }}</td>
                <td class="py-2">{{ row.count }}</td>
                <td class="py-2 font-mono">{{ row.mle_pct.toFixed(2) }}%</td>
                <td class="py-2 font-mono">{{ row.hier_pct.toFixed(2) }}%</td>
                <td class="py-2 font-mono text-xs text-gray-500">
                  [{{ row.ci_lower_pct.toFixed(2) }}, {{ row.ci_upper_pct.toFixed(2) }}]%
                </td>
                <td class="py-2 font-mono" :class="bfTextClass(row.log10_bf)">
                  {{ row.log10_bf > 0 ? '+' : '' }}{{ row.log10_bf.toFixed(2) }}
                </td>
                <td class="py-2 text-xs">
                  <span class="badge" :class="bfBadgeClass(row.log10_bf)">{{ row.bf_category }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-3">Como interpretar a análise bayesiana</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Prior Beta(α₀, β₀):</strong> representa nossa crença antes de ver os dados.
            Com α₀ = β₀ = 1 (prior plano), qualquer probabilidade é igualmente plausível a priori.
            Valores maiores expressam convicção mais forte de que a loteria é justa.
          </p>
          <p>
            <strong class="text-white">Posterior independente:</strong> combinamos o prior com os dados de cada número isoladamente.
            Com muitos sorteios, o posterior converge para o MLE (frequentista), tornando o prior irrelevante.
          </p>
          <p>
            <strong class="text-white">Posterior hierárquico (shrinkage):</strong> o hiperparâmetro κ={{ data.summary.hyperparams.kappa.toFixed(1) }} é estimado a partir
            da variação entre os 60 números. Com κ alto, o modelo "aprendeu" que todos os números são parecidos
            e puxa estimativas extremas em direção à média — reduzindo overfitting.
          </p>
          <p>
            <strong class="text-white">Fator de Bayes BF₁₀:</strong> razão entre a probabilidade marginal dos dados sob H₁
            (número livre) vs H₀ (número segue uniforme). BF₁₀ = 3 significa que os dados são 3× mais prováveis sob H₁.
          </p>
          <p class="text-gray-500 text-xs mt-2">
            Atenção: mesmo um BF decisivo para H₁ não implica previsibilidade prática.
            Um desvio de 0,5% (como 10,5% vs 10,0%) pode ser estatisticamente "decisivo" com 3.000 sorteios,
            mas é inexplorável em qualquer estratégia real de apostas.
          </p>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import PlotlyChart from '@/components/charts/PlotlyChart.vue';
import { analysisApi, useAnalysis } from '@/composables/useAnalysisApi';

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));

const PRIOR_OPTIONS = [0.5, 1, 2, 5, 10];
const priorStrength = ref(1.0);

const { data, loading, error, load } = useAnalysis(() =>
  analysisApi.bayesian(lotteryId.value, priorStrength.value),
);

function setPrior(ps: number) {
  priorStrength.value = ps;
  load();
}

// ─── Style helpers ────────────────────────────────────────────────────────────

function bfTextClass(lbf: number) {
  if (lbf > 0.5)  return 'text-orange-400';
  if (lbf > 0)    return 'text-yellow-400';
  if (lbf > -0.5) return 'text-gray-400';
  return 'text-sky-400';
}

function bfBadgeClass(lbf: number) {
  if (lbf > 0.5)  return 'bg-orange-900/40 text-orange-300';
  if (lbf > 0)    return 'bg-yellow-900/40 text-yellow-300';
  if (lbf > -0.5) return 'bg-gray-800 text-gray-400';
  return 'bg-sky-900/40 text-sky-300';
}

// ─── Credible intervals chart ─────────────────────────────────────────────────

const ciChartData = computed(() => {
  if (!data.value) return [];
  const ci = data.value.credible_intervals;

  const naiveTrace: any = {
    type: 'scatter',
    mode: 'markers',
    name: 'Posterior ingênuo',
    x: ci.numbers,
    y: ci.naive_mean_pct,
    error_y: {
      type: 'data',
      symmetric: false,
      array: ci.naive_upper_pct.map((u, i) => u - ci.naive_mean_pct[i]),
      arrayminus: ci.naive_mean_pct.map((m, i) => m - ci.naive_lower_pct[i]),
      visible: true,
      color: '#4b5563',
      thickness: 1,
      width: 3,
    },
    marker: { color: '#4b5563', size: 5, symbol: 'circle-open' },
    hoverinfo: 'skip',
  };

  const hierTrace: any = {
    type: 'scatter',
    mode: 'markers',
    name: 'Posterior hierárquico',
    x: ci.numbers,
    y: ci.hier_mean_pct,
    error_y: {
      type: 'data',
      symmetric: false,
      array: ci.hier_upper_pct.map((u, i) => u - ci.hier_mean_pct[i]),
      arrayminus: ci.hier_mean_pct.map((m, i) => m - ci.hier_lower_pct[i]),
      visible: true,
      color: '#6b7280',
      thickness: 1,
      width: 3,
    },
    marker: { color: ci.colors, size: 7 },
    hovertemplate: 'Nº %{x}<br>Hier: %{y:.3f}%<extra></extra>',
  };

  return [naiveTrace, hierTrace];
});

const ciLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'Probabilidade (%)' } },
  showlegend: true,
  legend: { orientation: 'h', x: 0, y: 1.12 },
  shapes: [{
    type: 'line', x0: 0, x1: 1, xref: 'paper',
    y0: data.value?.credible_intervals.p_null_pct,
    y1: data.value?.credible_intervals.p_null_pct,
    line: { color: '#6366f1', dash: 'dot', width: 1.5 },
  }],
  annotations: [{
    x: 1, xref: 'paper',
    y: data.value?.credible_intervals.p_null_pct,
    text: 'H₀', showarrow: false,
    font: { color: '#6366f1', size: 10 },
    xanchor: 'left', xshift: 4,
  }],
  margin: { t: 32, r: 32, b: 48, l: 56 },
}));

// ─── Posterior density curves ─────────────────────────────────────────────────

const densityChartData = computed(() => {
  if (!data.value) return [];
  const traces: any[] = [];

  for (const t of data.value.posterior_densities.traces) {
    // Naive (dashed)
    traces.push({
      type: 'scatter', mode: 'lines', name: `Nº${t.number} (ingênuo)`,
      x: t.x, y: t.y_naive,
      line: { color: t.color, dash: 'dot', width: 1 },
      showlegend: false, hoverinfo: 'skip', opacity: 0.5,
    });
    // Hierarchical (solid, filled)
    traces.push({
      type: 'scatter', mode: 'lines', name: `Nº${t.number}`,
      x: t.x, y: t.y_hier,
      line: { color: t.color, width: 2 },
      fill: 'tozeroy', fillcolor: t.color + '18',
      hovertemplate: `Nº${t.number}: %{x:.3f}%<extra></extra>`,
    });
  }

  return traces;
});

const densityLayout = computed(() => ({
  xaxis: { title: { text: 'P(número sorteado) (%)' } },
  yaxis: { title: { text: 'Densidade' } },
  showlegend: true,
  legend: { orientation: 'h', x: 0, y: -0.2, font: { size: 10 } },
  shapes: [{
    type: 'line', x0: data.value?.posterior_densities.p_null, x1: data.value?.posterior_densities.p_null,
    y0: 0, y1: 1, yref: 'paper',
    line: { color: '#6366f1', dash: 'dot', width: 1.5 },
  }],
  margin: { t: 16, r: 16, b: 80, l: 52 },
}));

// ─── Shrinkage scatter ────────────────────────────────────────────────────────

const shrinkageData = computed(() => {
  if (!data.value) return [];
  const sc = data.value.shrinkage_scatter;

  const pMin = Math.min(...sc.x_mle, ...sc.y_hier, sc.p_null_pct) * 0.95;
  const pMax = Math.max(...sc.x_mle, ...sc.y_hier, sc.p_null_pct) * 1.05;

  return [
    // Diagonal y=x (no shrinkage reference)
    {
      type: 'scatter', mode: 'lines', name: 'Sem shrinkage',
      x: [pMin, pMax], y: [pMin, pMax],
      line: { color: '#374151', dash: 'dot', width: 1 },
      showlegend: false, hoverinfo: 'skip',
    },
    // Scatter points
    {
      type: 'scatter', mode: 'markers', name: 'Números',
      x: sc.x_mle, y: sc.y_hier,
      marker: { color: sc.colors, size: 7, opacity: 0.85 },
      hovertext: sc.hovertext, hoverinfo: 'text',
      showlegend: false,
    },
  ] as any[];
});

const shrinkageLayout = computed(() => ({
  xaxis: { title: { text: 'MLE (%)' } },
  yaxis: { title: { text: 'Hierárquico (%)' }, scaleanchor: 'x' },
  margin: { t: 16, r: 16, b: 48, l: 56 },
  showlegend: false,
}));

// ─── Bayes factors bar chart ──────────────────────────────────────────────────

const bfChartData = computed(() => {
  if (!data.value) return [];
  const bf = data.value.bayes_factors;
  return [{
    type: 'bar',
    x: bf.numbers,
    y: bf.log_bf,
    marker: { color: bf.colors },
    hovertext: bf.hovertext,
    hoverinfo: 'text',
    name: 'log₁₀(BF₁₀)',
  }] as any[];
});

const bfLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'log₁₀(BF₁₀)' }, zeroline: true, zerolinecolor: '#374151' },
  bargap: 0.1,
  showlegend: false,
  shapes: [
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0:  0.5, y1:  0.5, line: { color: '#f97316', dash: 'dot', width: 1 } },
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0: -0.5, y1: -0.5, line: { color: '#38bdf8', dash: 'dot', width: 1 } },
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0:  1.0, y1:  1.0, line: { color: '#ef4444', dash: 'dot', width: 1 } },
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0: -1.0, y1: -1.0, line: { color: '#6366f1', dash: 'dot', width: 1 } },
  ],
  annotations: [
    { x: 1, xref: 'paper', y:  0.5, text: '+0,5', showarrow: false, font: { color: '#f97316', size: 9 }, xanchor: 'right', xshift: -4 },
    { x: 1, xref: 'paper', y: -0.5, text: '−0,5', showarrow: false, font: { color: '#38bdf8', size: 9 }, xanchor: 'right', xshift: -4 },
    { x: 1, xref: 'paper', y:  1.0, text: '+1,0', showarrow: false, font: { color: '#ef4444', size: 9 }, xanchor: 'right', xshift: -4 },
    { x: 1, xref: 'paper', y: -1.0, text: '−1,0', showarrow: false, font: { color: '#6366f1', size: 9 }, xanchor: 'right', xshift: -4 },
  ],
}));

onMounted(load);
</script>
