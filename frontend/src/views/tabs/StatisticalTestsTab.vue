<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex justify-center py-16">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <div v-else-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <div v-else-if="data?.summary.n_draws === 0" class="card text-center py-10">
      <p class="text-3xl mb-2">🧪</p>
      <p class="text-gray-400">Importe sorteios para executar os testes estatísticos.</p>
    </div>

    <template v-else-if="data">
      <!-- Overall verdict banner -->
      <div class="card flex items-start gap-4" :class="overallBannerClass">
        <span class="text-3xl leading-none flex-shrink-0">{{ overallIcon }}</span>
        <div>
          <p class="font-semibold">{{ data.summary.overall_verdict }}</p>
          <p class="text-xs mt-1 opacity-75">
            {{ data.summary.n_draws.toLocaleString('pt-BR') }} sorteios analisados
          </p>
        </div>
      </div>

      <!-- Four test cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <!-- Chi-squared -->
        <div class="card" :class="testCardClass(data.chi2.verdict_class)">
          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-semibold text-white">Qui-quadrado de uniformidade</h3>
              <p class="text-xs text-gray-500 mt-0.5">H₀: todos os números igualmente prováveis</p>
            </div>
            <span class="badge text-xs" :class="badgeClass(data.chi2.verdict_class)">
              {{ data.chi2.verdict_class === 'danger' ? 'Rejeita H₀' : data.chi2.verdict_class === 'warning' ? 'Atenção' : 'Não rejeita H₀' }}
            </span>
          </div>
          <div class="grid grid-cols-3 gap-3 mb-3 text-center">
            <div>
              <p class="text-lg font-bold text-white">{{ data.chi2.statistic?.toFixed(2) ?? '—' }}</p>
              <p class="text-xs text-gray-500">χ²</p>
            </div>
            <div>
              <p class="text-lg font-bold" :class="pValueClass(data.chi2.p_value)">
                {{ data.chi2.p_value?.toFixed(4) ?? '—' }}
              </p>
              <p class="text-xs text-gray-500">p-valor</p>
            </div>
            <div>
              <p class="text-lg font-bold text-white">{{ data.chi2.dof ?? '—' }}</p>
              <p class="text-xs text-gray-500">g.l.</p>
            </div>
          </div>
          <p class="text-xs text-gray-400 italic">{{ data.chi2.verdict }}</p>
        </div>

        <!-- Entropy -->
        <div class="card" v-if="data.entropy">
          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-semibold text-white">Entropia de Shannon</h3>
              <p class="text-xs text-gray-500 mt-0.5">Quão próxima da distribuição uniforme?</p>
            </div>
            <span class="badge-green text-xs">
              {{ data.entropy.efficiency_pct.toFixed(2) }}% eficiência
            </span>
          </div>
          <div class="mb-3">
            <div class="flex justify-between text-xs text-gray-500 mb-1">
              <span>0 bits (constante)</span>
              <span>{{ data.entropy.max_entropy_bits.toFixed(2) }} bits (uniforme)</span>
            </div>
            <div class="h-2 bg-gray-800 rounded-full overflow-hidden">
              <div
                class="h-full bg-brand-500 rounded-full transition-all"
                :style="{ width: `${data.entropy.efficiency_pct}%` }"
              ></div>
            </div>
            <p class="text-center text-white font-semibold text-sm mt-2">
              {{ data.entropy.observed_entropy_bits.toFixed(4) }} bits
            </p>
          </div>
          <p class="text-xs text-gray-400 italic">{{ data.entropy.interpretation }}</p>
        </div>

        <!-- Runs test -->
        <div class="card" v-if="data.runs" :class="testCardClass(runsClass)">
          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-semibold text-white">Teste de Wald-Wolfowitz</h3>
              <p class="text-xs text-gray-500 mt-0.5">Sequências de somas acima/abaixo da mediana</p>
            </div>
            <span class="badge text-xs" :class="badgeClass(runsClass)">
              {{ runsClass === 'danger' ? 'Suspeito' : runsClass === 'warning' ? 'Atenção' : 'Normal' }}
            </span>
          </div>
          <div class="grid grid-cols-3 gap-3 mb-3 text-center">
            <div>
              <p class="text-lg font-bold text-white">{{ data.runs.runs_observed }}</p>
              <p class="text-xs text-gray-500">Runs obs.</p>
            </div>
            <div>
              <p class="text-lg font-bold text-gray-400">{{ data.runs.runs_expected.toFixed(0) }}</p>
              <p class="text-xs text-gray-500">Esperado</p>
            </div>
            <div>
              <p class="text-lg font-bold" :class="pValueClass(data.runs.p_value)">
                {{ data.runs.p_value.toFixed(4) }}
              </p>
              <p class="text-xs text-gray-500">p-valor</p>
            </div>
          </div>
          <p class="text-xs text-gray-400 italic">{{ data.runs.verdict }}</p>
        </div>

        <!-- Z-scores summary card -->
        <div class="card">
          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-semibold text-white">Z-scores individuais</h3>
              <p class="text-xs text-gray-500 mt-0.5">Números com desvio mais extremo</p>
            </div>
            <span :class="data.zscores.n_significant > data.zscores.expected_significant_by_chance * 1.5 ? 'badge bg-orange-900/40 text-orange-400' : 'badge-green'" class="text-xs">
              {{ data.zscores.n_significant }} significativos
            </span>
          </div>
          <p class="text-xs text-gray-500 mb-2">
            Esperado por acaso (α=5%): ~{{ data.zscores.expected_significant_by_chance }} números
          </p>
          <div class="space-y-1 max-h-40 overflow-y-auto">
            <div
              v-for="item in data.zscores.top_divergent.slice(0, 8)"
              :key="item.number"
              class="flex items-center gap-2 text-xs"
            >
              <span class="font-mono font-bold w-6 text-right text-gray-300">{{ item.number.toString().padStart(2, '0') }}</span>
              <div class="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                <div
                  class="h-full rounded-full"
                  :class="item.zscore > 0 ? 'bg-orange-500' : 'bg-sky-500'"
                  :style="{ width: `${Math.min(Math.abs(item.zscore) / 3 * 100, 100)}%` }"
                ></div>
              </div>
              <span class="font-mono w-14 text-right" :class="item.significant ? 'text-yellow-400' : 'text-gray-500'">
                z={{ item.zscore.toFixed(2) }}
              </span>
              <span v-if="item.significant" class="text-yellow-500 text-xs">*</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Z-score bar chart — all numbers -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Z-scores por número</h2>
        <p class="text-xs text-gray-500 mb-3">
          Valores positivos = acima da frequência esperada; negativos = abaixo.
          Linhas tracejadas em ±1,96 (limiar de 5% bilateral).
          <strong class="text-yellow-400">*</strong> = p &lt; 0,05 (binomial exato).
        </p>
        <PlotlyChart :data="zscoreChartData" :layout="zscoreLayout" :height="320" />
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Como interpretar em conjunto</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Qui-quadrado:</strong> testa a hipótese de uniformidade global. Rejeitar H₀ significa que
            a distribuição de frequências é improvável sob aleatoriedade — mas não aponta qual número desvia.
          </p>
          <p>
            <strong class="text-white">Z-scores individuais:</strong> identificam quais números específicos desviam mais,
            mas sofrem do problema de comparações múltiplas: com 60 números e α=5%, esperamos ~3 falsos positivos.
          </p>
          <p>
            <strong class="text-white">Entropia de Shannon:</strong> medida holística de uniformidade. Eficiência perto de 100%
            indica que a distribuição é próxima da uniforme, mesmo que qui-quadrado rejeite H₀ por desvios pequenos.
          </p>
          <p>
            <strong class="text-white">Runs test:</strong> avalia se a sequência temporal de somas é aleatória. Poucas runs = tendência
            a persistência (agrupamentos); muitas runs = alternância excessiva (anti-persistência).
          </p>
          <p class="text-gray-500 text-xs mt-2">
            Lembre-se: significância estatística ≠ relevância prática. Com &gt;3.000 sorteios,
            pequenos desvios (<1%) tornam-se significativos sem serem exploráveis.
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

const { data, loading, error, load } = useAnalysis(() => analysisApi.statisticalTests(lotteryId.value));

// ─── Styling helpers ──────────────────────────────────────────────────────────

const overallBannerClass = computed(() => {
  const c = data.value?.summary.overall_class;
  if (c === 'danger') return 'border-red-900/60 bg-red-950/20 text-red-300';
  if (c === 'warning') return 'border-yellow-900/60 bg-yellow-950/20 text-yellow-300';
  return 'border-green-900/60 bg-green-950/20 text-green-300';
});

const overallIcon = computed(() => {
  const c = data.value?.summary.overall_class;
  if (c === 'danger') return '⚠️';
  if (c === 'warning') return '🔍';
  return '✅';
});

const runsClass = computed((): 'ok' | 'warning' | 'danger' => {
  const p = data.value?.runs?.p_value;
  if (p === undefined || p === null) return 'ok';
  if (p < 0.05) return 'danger';
  if (p < 0.1) return 'warning';
  return 'ok';
});

function testCardClass(cls: 'ok' | 'warning' | 'danger') {
  if (cls === 'danger') return 'border-red-900/40';
  if (cls === 'warning') return 'border-yellow-900/40';
  return '';
}

function badgeClass(cls: 'ok' | 'warning' | 'danger') {
  if (cls === 'danger') return 'bg-red-900/50 text-red-300';
  if (cls === 'warning') return 'bg-yellow-900/50 text-yellow-300';
  return 'bg-green-900/50 text-green-300';
}

function pValueClass(p: number | null | undefined) {
  if (p === null || p === undefined) return 'text-gray-500';
  if (p < 0.01) return 'text-red-400';
  if (p < 0.05) return 'text-orange-400';
  if (p < 0.10) return 'text-yellow-400';
  return 'text-green-400';
}

// ─── Z-score bar chart ────────────────────────────────────────────────────────

const zscoreChartData = computed(() => {
  if (!data.value) return [];
  const nums = [...data.value.zscores.all_numbers].sort((a, b) => a.number - b.number);
  return [
    {
      type: 'bar',
      x: nums.map((n) => n.number),
      y: nums.map((n) => n.zscore),
      marker: {
        color: nums.map((n) => {
          if (n.zscore > 1.96) return '#ef4444';
          if (n.zscore > 1) return '#f97316';
          if (n.zscore < -1.96) return '#6366f1';
          if (n.zscore < -1) return '#38bdf8';
          return '#4b5563';
        }),
      },
      hovertemplate: 'Nº %{x}<br>z = %{y:.3f}<extra></extra>',
      name: 'Z-score',
    },
  ] as any[];
});

const zscoreLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'Z-score' }, zeroline: true, zerolinecolor: '#374151' },
  bargap: 0.1,
  showlegend: false,
  shapes: [
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0: 1.96, y1: 1.96, line: { color: '#ef4444', dash: 'dot', width: 1 } },
    { type: 'line', x0: 0, x1: 1, xref: 'paper', y0: -1.96, y1: -1.96, line: { color: '#6366f1', dash: 'dot', width: 1 } },
  ],
  annotations: [
    { x: 1, xref: 'paper', y: 1.96, text: '+1,96', showarrow: false, font: { color: '#ef4444', size: 9 }, xanchor: 'right', xshift: -4 },
    { x: 1, xref: 'paper', y: -1.96, text: '−1,96', showarrow: false, font: { color: '#6366f1', size: 9 }, xanchor: 'right', xshift: -4 },
  ],
}));

onMounted(load);
</script>
