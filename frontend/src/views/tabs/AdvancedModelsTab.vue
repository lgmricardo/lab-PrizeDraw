<template>
  <div class="space-y-6">
    <div v-if="loading" class="flex justify-center py-16">
      <div class="text-center">
        <div class="w-10 h-10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-gray-400 text-sm">Treinando 5 modelos… 30–90 s</p>
      </div>
    </div>
    <div v-if="error" class="card border-red-900 text-red-400 text-sm">{{ error }}</div>

    <template v-if="!loading && data">
      <!-- Meta -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Sorteios</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_train_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Treino (80%)</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold text-white">{{ data.n_test_draws.toLocaleString('pt-BR') }}</p>
          <p class="text-xs text-gray-400 mt-1">Teste (20%)</p>
        </div>
        <div class="card text-center">
          <p class="text-2xl font-bold" :class="data.xgboost_available ? 'text-green-400' : 'text-gray-500'">
            {{ data.xgboost_available ? 'Ativo' : 'N/A' }}
          </p>
          <p class="text-xs text-gray-400 mt-1">XGBoost</p>
        </div>
      </div>

      <!-- AUC comparison chart + table -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Comparação de Modelos — AUC no conjunto de teste</h2>
        <p class="text-xs text-gray-500 mb-4">
          Todos os modelos convertem para AUC ≈ 0,50 — confirmação de que features históricas não carregam poder preditivo sobre sorteios i.i.d.
          A linha tracejada marca o baseline aleatório.
        </p>
        <PlotlyChart :data="aucBarData" :layout="aucBarLayout" />
        <div class="overflow-x-auto mt-4">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-800 text-left text-gray-400">
                <th class="pb-2 pr-4 font-medium">Modelo</th>
                <th class="pb-2 pr-4 font-medium text-right">AUC</th>
                <th class="pb-2 pr-4 font-medium text-right">Brier</th>
                <th class="pb-2 font-medium text-xs">Descrição</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(name, i) in data.model_comparison.names" :key="name" class="border-b border-gray-800/40">
                <td class="py-2 pr-4">
                  <span class="inline-block w-3 h-3 rounded-full mr-2" :style="{ background: colorOf(name) }"></span>
                  <span class="text-gray-200 font-medium">{{ name }}</span>
                </td>
                <td class="py-2 pr-4 text-right font-mono" :class="aucCls(data.model_comparison.auc[i])">
                  {{ data.model_comparison.auc[i].toFixed(3) }}
                </td>
                <td class="py-2 pr-4 text-right font-mono text-gray-400">
                  {{ data.model_comparison.brier[i].toFixed(4) }}
                </td>
                <td class="py-2 text-gray-500 text-xs">{{ data.model_comparison.descriptions[i] }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- ROC curves -->
      <div class="card">
        <h2 class="font-semibold text-white mb-1">Curvas ROC — todos os modelos</h2>
        <p class="text-xs text-gray-500 mb-3">
          Curvas sobrepostas próximas à diagonal (baseline aleatório). Um modelo útil ficaria no canto superior esquerdo.
          Aqui, todos os modelos — do mais simples (Naive Bayes) ao mais sofisticado (XGBoost) — ficam indistinguíveis do acaso.
        </p>
        <PlotlyChart :data="rocData" :layout="rocLayout" />
      </div>

      <!-- Feature importance XGBoost -->
      <div v-if="data.fi_xgboost" class="card">
        <h2 class="font-semibold text-white mb-1">Importância das Variáveis — XGBoost</h2>
        <p class="text-xs text-gray-500 mb-3">
          Proporção com que cada feature foi usada em splits das árvores do XGBoost.
          Uma distribuição relativamente uniforme sugere que nenhuma feature domina — consistente com ausência de padrão real.
          <strong class="text-white">Importante:</strong> "importância" mede uso das features, não poder preditivo.
          Uma feature pode ser usada com frequência e ainda assim não melhorar a AUC.
        </p>
        <PlotlyChart :data="fiData" :layout="fiLayout" />
      </div>

      <!-- Model cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div class="card" v-for="(name, i) in data.model_comparison.names.filter(n => n !== 'Baseline')" :key="name">
          <div class="flex items-center gap-2 mb-2">
            <span class="w-3 h-3 rounded-full flex-shrink-0" :style="{ background: colorOf(name) }"></span>
            <h3 class="font-semibold text-white text-sm">{{ name }}</h3>
          </div>
          <p class="text-xs text-gray-500 leading-relaxed">{{ descOf(name) }}</p>
          <div class="mt-2 flex gap-4">
            <div>
              <p class="text-lg font-bold font-mono text-gray-200">{{ aucOf(name).toFixed(3) }}</p>
              <p class="text-xs text-gray-600">AUC</p>
            </div>
            <div>
              <p class="text-lg font-bold font-mono text-gray-400">{{ brierOf(name).toFixed(4) }}</p>
              <p class="text-xs text-gray-600">Brier</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Explanation -->
      <div class="card border-brand-900/40 bg-brand-950/10">
        <h3 class="text-brand-400 font-semibold text-sm mb-2">Por que todos chegam a AUC ≈ 0,50?</h3>
        <div class="text-gray-300 text-sm leading-relaxed space-y-2">
          <p>
            <strong class="text-white">Naive Bayes</strong> assume independência condicional e estima probabilidades analiticamente.
            É o modelo mais simples — interpreta as frequências históricas diretamente como estimativas de probabilidade.
          </p>
          <p>
            <strong class="text-white">SVM (Linear)</strong> busca um hiperplano que separe "vai sair" de "não vai sair" no espaço das 6 features.
            Se não existe tal separação (e não existe para dados i.i.d.), a SVM se torna equivalente ao baseline.
          </p>
          <p>
            <strong class="text-white">MLP (Rede Neural)</strong> é uma rede totalmente conectada com 2 camadas ocultas (ReLU).
            Treina via backpropagation. Com dados sem estrutura, a rede aprende os pesos como mínimo local próximo ao baseline.
          </p>
          <p>
            <strong class="text-white">RNN (janela deslizante)</strong> adiciona os últimos 5 valores binários de cada número como features,
            simulando memória de curto prazo. Em um LSTM real (TensorFlow/PyTorch), o efeito seria o mesmo:
            a memória recorrente não encontra padrão onde não existe.
          </p>
          <p>
            <strong class="text-white">XGBoost</strong> usa gradient boosting de centenas de árvores de decisão fracas.
            É o algoritmo estado-da-arte para dados tabulares — e mesmo assim não supera o baseline,
            porque o problema não é de capacidade do modelo, mas de ausência de sinal nos dados.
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

const PALETTE: Record<string, string> = {
  'Baseline': '#6b7280', 'Naive Bayes': '#f97316', 'SVM (Linear)': '#a78bfa',
  'MLP (Rede Neural)': '#34d399', 'RNN (janela)': '#38bdf8', 'XGBoost': '#facc15',
};

const route = useRoute();
const lotteryId = computed(() => Number(route.params.id));
const { data, loading, error, load } = useAnalysis(() => analysisApi.advancedModels(lotteryId.value));

function colorOf(name: string) { return PALETTE[name] ?? '#6b7280'; }
function aucCls(auc: number) { return Math.abs(auc - 0.5) < 0.01 ? 'text-gray-300' : 'text-yellow-400'; }

function aucOf(name: string) {
  const i = data.value!.model_comparison.names.indexOf(name);
  return i >= 0 ? data.value!.model_comparison.auc[i] : 0;
}
function brierOf(name: string) {
  const i = data.value!.model_comparison.names.indexOf(name);
  return i >= 0 ? data.value!.model_comparison.brier[i] : 0;
}
function descOf(name: string) {
  const i = data.value!.model_comparison.names.indexOf(name);
  return i >= 0 ? data.value!.model_comparison.descriptions[i] : '';
}

// AUC horizontal bar
const aucBarData = computed(() => {
  if (!data.value) return [];
  const mc = data.value.model_comparison;
  return [{
    type: 'bar', orientation: 'h',
    x: mc.auc,
    y: mc.names,
    marker: { color: mc.names.map(colorOf) },
    text: mc.auc.map((v) => v.toFixed(3)),
    textposition: 'outside',
    hovertemplate: '%{y}: AUC=%{x:.3f}<extra></extra>',
  }];
});
const aucBarLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 260,
  margin: { l: 160, r: 70, t: 10, b: 40 },
  xaxis: { range: [0.45, 0.56], title: { text: 'AUC', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { color: '#6b7280', automargin: true },
  shapes: [{ type: 'line', x0: 0.5, x1: 0.5, y0: -0.5, y1: (data.value?.model_comparison.names.length ?? 1) - 0.5, line: { color: '#6b7280', dash: 'dash', width: 1.5 } }],
}));

// ROC curves
const rocData = computed(() => {
  if (!data.value) return [];
  const traces = data.value.roc_traces.map((t) => ({
    type: 'scatter', mode: 'lines',
    name: `${t.name} (${t.auc.toFixed(3)})`,
    x: t.fpr, y: t.tpr,
    line: { color: t.color, width: 2 },
  }));
  traces.push({
    type: 'scatter', mode: 'lines',
    name: 'Baseline (0.500)',
    x: [0, 1], y: [0, 1],
    line: { color: '#6b7280', dash: 'dash', width: 1 } as any,
  });
  return traces;
});
const rocLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 320,
  margin: { l: 50, r: 20, t: 10, b: 50 },
  xaxis: { title: { text: 'Falsos Positivos (FPR)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0, 1] },
  yaxis: { title: { text: 'Verdadeiros Positivos (TPR)', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151', range: [0, 1] },
  legend: { font: { color: '#9ca3af', size: 10 }, bgcolor: 'transparent' },
}));

// Feature importance
const fiData = computed(() => {
  if (!data.value?.fi_xgboost) return [];
  const fi = data.value.fi_xgboost;
  const sorted = fi.names.map((n, i) => ({ name: n, val: fi.values[i] })).sort((a, b) => a.val - b.val);
  return [{
    type: 'bar', orientation: 'h',
    x: sorted.map((s) => s.val),
    y: sorted.map((s) => s.name),
    marker: { color: '#facc15', opacity: 0.8 },
    hovertemplate: '%{y}: %{x:.4f}<extra></extra>',
  }];
});
const fiLayout = computed<Record<string, any>>(() => ({
  ...BASE_LAYOUT, height: 220,
  margin: { l: 140, r: 60, t: 10, b: 40 },
  xaxis: { title: { text: 'Importância', font: { color: '#9ca3af' } }, color: '#6b7280', gridcolor: '#374151' },
  yaxis: { color: '#6b7280', automargin: true },
  shapes: [{ type: 'line', x0: 1/6, x1: 1/6, y0: -0.5, y1: (data.value?.feature_names.length ?? 1) - 0.5, line: { color: '#6b7280', dash: 'dot', width: 1 } }],
}));

onMounted(load);
</script>
