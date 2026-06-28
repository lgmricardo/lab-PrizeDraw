<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex justify-center py-16">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <div v-else-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <div v-else-if="data?.summary.n_draws === 0" class="card text-center py-10">
      <p class="text-3xl mb-2">🔗</p>
      <p class="text-gray-400">Importe sorteios para ver a análise de co-ocorrência.</p>
    </div>

    <template v-else-if="data">
      <!-- Summary -->
      <div class="grid grid-cols-3 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.n_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Sorteios</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.summary.expected_pair.toFixed(1) }}</p>
          <p class="text-xs text-gray-400 mt-1">Ocorrências esperadas por par</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ pairsTotal.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Pares únicos possíveis</p>
        </div>
      </div>

      <!-- Heatmap de co-ocorrência -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Matriz de co-ocorrência</h2>
        <p class="text-xs text-gray-500 mb-3">
          Intensidade da cor = número de vezes que o par (linha, coluna) apareceu junto. Diagonal omitida.
          Padrões simétricos são esperados — assimetrias seriam erros de dado.
        </p>
        <PlotlyChart :data="heatmapData" :layout="heatmapLayout" :height="560" />
      </div>

      <!-- Top 20 pairs + Hub numbers -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <!-- Top 20 pairs -->
        <div class="card">
          <h2 class="font-semibold text-white mb-3">Top 20 pares mais frequentes</h2>
          <div class="space-y-1.5 max-h-96 overflow-y-auto pr-1">
            <div
              v-for="(pair, idx) in data.top_pairs"
              :key="`${pair.a}-${pair.b}`"
              class="flex items-center gap-3 py-1.5 border-b border-gray-800/40 last:border-0"
            >
              <span class="text-xs text-gray-600 w-5 text-right flex-shrink-0">{{ idx + 1 }}</span>
              <span class="font-mono text-sm font-bold text-white bg-gray-800 rounded px-2 py-0.5 flex-shrink-0">
                {{ pair.label }}
              </span>
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2">
                  <div class="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      class="h-full rounded-full"
                      :class="pair.zscore > 1.96 ? 'bg-orange-500' : 'bg-brand-500'"
                      :style="{ width: `${(pair.count / data!.top_pairs[0].count) * 100}%` }"
                    ></div>
                  </div>
                  <span class="text-xs text-gray-300 font-mono flex-shrink-0">{{ pair.count }}×</span>
                </div>
              </div>
              <div class="text-right flex-shrink-0">
                <span class="text-xs" :class="liftClass(pair.lift)">lift {{ pair.lift.toFixed(2) }}</span>
                <p class="text-xs text-gray-600">z={{ pair.zscore.toFixed(2) }}</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Hub numbers -->
        <div class="card">
          <h2 class="font-semibold text-white mb-1">Hub-numbers</h2>
          <p class="text-xs text-gray-500 mb-3">
            Números com mais pares fortes (lift &gt; 1,15). Alta centralidade não implica previsibilidade — apenas que o número aparece em muitos contextos.
          </p>
          <div class="space-y-2">
            <div
              v-for="(hub, idx) in data.hub_numbers"
              :key="hub.number"
              class="flex items-center gap-3"
            >
              <span class="text-xs text-gray-600 w-4 text-right">{{ idx + 1 }}</span>
              <span class="inline-flex items-center justify-center w-9 h-9 rounded-full bg-indigo-900/50 border border-indigo-700 text-indigo-300 text-xs font-mono font-bold flex-shrink-0">
                {{ hub.number.toString().padStart(2, '0') }}
              </span>
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2">
                  <div class="flex-1 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                    <div
                      class="h-full bg-indigo-500 rounded-full"
                      :style="{ width: `${(hub.strong_pair_count / (data!.hub_numbers[0]?.strong_pair_count || 1)) * 100}%` }"
                    ></div>
                  </div>
                  <span class="text-xs text-gray-400 flex-shrink-0">{{ hub.strong_pair_count }} pares fortes</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Network graph via Plotly scatter -->
      <div v-if="data.network.edges.length > 0" class="card">
        <h2 class="font-semibold text-white mb-1">Rede de co-ocorrência</h2>
        <p class="text-xs text-gray-500 mb-3">
          Pares com lift &gt; 1,15. Nós = números; arestas = pares fortes.
          Tamanho do nó proporcional ao número de pares fortes (hub-numbers ficam maiores).
        </p>
        <PlotlyChart :data="networkData" :layout="networkLayout" :height="520" />
      </div>

      <!-- Explanation card -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Como interpretar</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Z-score do par:</strong> quão distante da frequência esperada está esse par.
            |z| &gt; 2 pode indicar co-ocorrência incomum, mas com C(60,2) = 1770 pares,
            esperam-se ~89 com |z| &gt; 2 puramente por acaso (múltiplos testes).
          </p>
          <p>
            <strong class="text-white">Lift:</strong> razão entre ocorrência observada e esperada. Lift = 1,0 é o esperado sob independência.
            Lift = 1,3 significa que o par aparece 30% mais do que o acaso prevê.
          </p>
          <p>
            <strong class="text-white">Hub-numbers:</strong> números com muitos pares fortes. Podem refletir viés real ou
            ser artefato estatístico — um número frequente naturalmente forma mais pares fortes.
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

const { data, loading, error, load } = useAnalysis(() => analysisApi.cooccurrence(lotteryId.value));

const pairsTotal = computed(() => {
  const n = data.value?.summary.total_numbers ?? 0;
  return (n * (n - 1)) / 2;
});

function liftClass(lift: number) {
  if (lift > 1.3) return 'text-orange-400';
  if (lift > 1.1) return 'text-yellow-400';
  if (lift < 0.85) return 'text-sky-400';
  return 'text-gray-500';
}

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
        [0.4, '#0369a1'],
        [0.7, '#0ea5e9'],
        [1, '#f97316'],
      ],
      showscale: true,
      colorbar: { thickness: 12, len: 0.8, tickfont: { size: 10 } },
      hovertemplate: 'Par (%{x}, %{y}): %{z} vezes<extra></extra>',
    },
  ] as any[];
});

const heatmapLayout = computed(() => ({
  xaxis: { title: { text: 'Número' }, dtick: 5 },
  yaxis: { title: { text: 'Número' }, dtick: 5, autorange: 'reversed' },
  margin: { t: 16, r: 60, b: 48, l: 52 },
}));

// ─── Network (circular layout via trigonometry) ───────────────────────────────

const networkData = computed(() => {
  if (!data.value || !data.value.network.edges.length) return [];

  const nodes = data.value.network.nodes;
  const edges = data.value.network.edges;
  const n = nodes.length;

  // Circular layout
  const posX = nodes.map((_, i) => Math.cos((2 * Math.PI * i) / n));
  const posY = nodes.map((_, i) => Math.sin((2 * Math.PI * i) / n));

  const idToIdx = new Map(nodes.map((nd, i) => [nd.id, i]));
  const maxHub = Math.max(...nodes.map((nd) => nd.count), 1);

  // Edge traces — one per edge so we can control color by lift
  const edgeTraces: any[] = edges.map((e) => {
    const ai = idToIdx.get(e.a)!;
    const bi = idToIdx.get(e.b)!;
    const alpha = Math.min(0.8, (e.lift - 1.15) * 2 + 0.2);
    return {
      type: 'scatter',
      mode: 'lines',
      x: [posX[ai], posX[bi], null],
      y: [posY[ai], posY[bi], null],
      line: { color: `rgba(249,115,22,${alpha.toFixed(2)})`, width: 1 },
      hoverinfo: 'skip',
      showlegend: false,
    };
  });

  // Node trace
  const nodeTrace: any = {
    type: 'scatter',
    mode: 'markers+text',
    x: posX,
    y: posY,
    text: nodes.map((nd) => String(nd.id)),
    textfont: { size: 8, color: '#f9fafb' },
    textposition: 'middle center',
    marker: {
      size: nodes.map((nd) => 10 + (nd.count / maxHub) * 16),
      color: nodes.map((nd) => (nd.hub_rank !== null && nd.hub_rank <= 5 ? '#f97316' : '#6366f1')),
      line: { color: '#111827', width: 1 },
    },
    hovertext: nodes.map((nd) => `Nº ${nd.id}${nd.hub_rank ? ` · Hub #${nd.hub_rank}` : ''}`),
    hoverinfo: 'text',
    showlegend: false,
  };

  return [...edgeTraces, nodeTrace];
});

const networkLayout = computed(() => ({
  xaxis: { visible: false, range: [-1.3, 1.3] },
  yaxis: { visible: false, range: [-1.3, 1.3], scaleanchor: 'x' },
  margin: { t: 16, r: 16, b: 16, l: 16 },
  showlegend: false,
}));

onMounted(load);
</script>
