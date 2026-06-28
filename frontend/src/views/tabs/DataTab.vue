<template>
  <div class="space-y-6">
    <!-- Import CSV card -->
    <div class="card">
      <h2 class="font-semibold text-white mb-1">Importar sorteios via CSV</h2>
      <p class="text-gray-400 text-sm mb-4">
        Faça upload do CSV exportado da Caixa ou qualquer CSV com as colunas:
        <code class="text-brand-400 text-xs">concurso, data, bola1, bola2, ...</code>
      </p>

      <div
        class="border-2 border-dashed border-gray-700 rounded-xl p-8 text-center hover:border-brand-600 transition-colors cursor-pointer"
        @click="fileInput?.click()"
        @dragover.prevent
        @drop.prevent="onDrop"
      >
        <input ref="fileInput" type="file" accept=".csv" class="hidden" @change="onFileChange" />
        <p class="text-3xl mb-2">📂</p>
        <p class="text-gray-300 text-sm font-medium">Clique ou arraste um arquivo CSV</p>
        <p class="text-gray-500 text-xs mt-1">Separado por vírgula ou ponto-e-vírgula</p>
      </div>

      <div v-if="selectedFile" class="mt-4 flex items-center justify-between bg-gray-800 rounded-lg px-4 py-3">
        <div>
          <p class="text-sm text-white font-medium">{{ selectedFile.name }}</p>
          <p class="text-xs text-gray-500">{{ (selectedFile.size / 1024).toFixed(1) }} KB</p>
        </div>
        <div class="flex gap-2">
          <button class="btn-primary" :disabled="importing" @click="handleImport">
            {{ importing ? 'Importando...' : 'Importar' }}
          </button>
          <button class="btn-secondary" @click="selectedFile = null">Remover</button>
        </div>
      </div>

      <!-- Import result -->
      <div v-if="importResult" class="mt-4 space-y-2">
        <div class="flex flex-wrap gap-3">
          <span class="badge-green">✓ {{ importResult.imported }} importados</span>
          <span v-if="importResult.skipped" class="badge-yellow">⊘ {{ importResult.skipped }} ignorados (duplicados)</span>
          <span v-if="importResult.errors.length" class="badge bg-red-900/50 text-red-300">
            ✕ {{ importResult.errors.length }} erros
          </span>
        </div>
        <ul v-if="importResult.errors.length" class="text-xs text-red-400 space-y-0.5 max-h-32 overflow-y-auto">
          <li v-for="err in importResult.errors" :key="err">{{ err }}</li>
        </ul>
      </div>
    </div>

    <!-- Manual entry card -->
    <div class="card">
      <h2 class="font-semibold text-white mb-4">Cadastro manual</h2>
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
        <div>
          <label class="label">Concurso</label>
          <input v-model.number="manualForm.contest_number" type="number" class="input" placeholder="2800" min="1" />
        </div>
        <div>
          <label class="label">Data</label>
          <input v-model="manualForm.draw_date" type="date" class="input" />
        </div>
        <div>
          <label class="label">Dezenas (separadas por espaço ou vírgula)</label>
          <input
            v-model="manualForm.numbersRaw"
            type="text"
            class="input"
            :placeholder="`${numbersPlaceholder}`"
          />
        </div>
      </div>
      <div v-if="manualError" class="text-red-400 text-sm mb-3">{{ manualError }}</div>
      <button class="btn-primary" :disabled="savingManual" @click="handleManualSave">
        {{ savingManual ? 'Salvando...' : 'Adicionar sorteio' }}
      </button>
    </div>

    <!-- Draws table -->
    <div class="card">
      <div class="flex items-center justify-between mb-4">
        <h2 class="font-semibold text-white">
          Sorteios registrados
          <span class="text-gray-500 font-normal text-sm ml-1">({{ draws.length }})</span>
        </h2>
        <button class="btn-secondary text-xs" @click="loadDraws">Atualizar</button>
      </div>

      <div v-if="loadingDraws" class="flex justify-center py-8">
        <div class="w-6 h-6 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      </div>

      <div v-else-if="draws.length === 0" class="text-center py-8 text-gray-500 text-sm">
        Nenhum sorteio cadastrado. Importe um CSV ou adicione manualmente.
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-800 text-left text-gray-400">
              <th class="pb-2 pr-4 font-medium">Concurso</th>
              <th class="pb-2 pr-4 font-medium">Data</th>
              <th class="pb-2 font-medium">Dezenas</th>
              <th class="pb-2 pl-4"></th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="draw in draws"
              :key="draw.id"
              class="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors"
            >
              <td class="py-2 pr-4 text-gray-300 font-mono">#{{ draw.contest_number }}</td>
              <td class="py-2 pr-4 text-gray-400">{{ formatDate(draw.draw_date) }}</td>
              <td class="py-2">
                <div class="flex flex-wrap gap-1">
                  <span
                    v-for="n in draw.numbers"
                    :key="n"
                    class="inline-flex items-center justify-center w-7 h-7 rounded-full bg-gray-800 text-gray-200 text-xs font-mono font-semibold"
                  >
                    {{ n.toString().padStart(2, '0') }}
                  </span>
                </div>
              </td>
              <td class="py-2 pl-4">
                <button class="text-gray-600 hover:text-red-400 transition-colors text-xs" @click="handleRemoveDraw(draw.id)">
                  Excluir
                </button>
              </td>
            </tr>
          </tbody>
        </table>

        <div v-if="draws.length === 100" class="mt-3 text-center">
          <button class="btn-secondary text-xs" @click="loadMore">Carregar mais</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { useRoute } from 'vue-router';
import { type Draw, type ImportResult, drawApi } from '@/composables/useApi';
import { useLotteryStore } from '@/stores/lottery';

const route = useRoute();
const lotteryStore = useLotteryStore();
const lotteryId = computed(() => Number(route.params.id));

const draws = ref<Draw[]>([]);
const loadingDraws = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);
const selectedFile = ref<File | null>(null);
const importing = ref(false);
const importResult = ref<ImportResult | null>(null);

const manualForm = reactive({ contest_number: null as number | null, draw_date: '', numbersRaw: '' });
const manualError = ref('');
const savingManual = ref(false);

const numbersPlaceholder = computed(() => {
  const n = lotteryStore.current?.numbers_drawn ?? 6;
  return Array.from({ length: n }, (_, i) => i + 1).join(' ');
});

function formatDate(d: string) {
  return new Date(d + 'T00:00:00').toLocaleDateString('pt-BR');
}

function onFileChange(e: Event) {
  selectedFile.value = (e.target as HTMLInputElement).files?.[0] ?? null;
  importResult.value = null;
}

function onDrop(e: DragEvent) {
  selectedFile.value = e.dataTransfer?.files?.[0] ?? null;
  importResult.value = null;
}

async function handleImport() {
  if (!selectedFile.value) return;
  importing.value = true;
  try {
    importResult.value = await drawApi.importCsv(lotteryId.value, selectedFile.value);
    if (importResult.value.imported > 0) {
      selectedFile.value = null;
      await loadDraws();
      await lotteryStore.fetchOne(lotteryId.value);
    }
  } catch (e: any) {
    importResult.value = {
      imported: 0,
      skipped: 0,
      errors: [e?.response?.data?.detail ?? 'Erro ao importar'],
    };
  } finally {
    importing.value = false;
  }
}

async function handleManualSave() {
  manualError.value = '';
  const rawNums = manualForm.numbersRaw.split(/[\s,]+/).map(Number).filter(Boolean);
  const expected = lotteryStore.current?.numbers_drawn ?? 6;
  if (!manualForm.contest_number) { manualError.value = 'Informe o concurso'; return; }
  if (!manualForm.draw_date) { manualError.value = 'Informe a data'; return; }
  if (rawNums.length !== expected) { manualError.value = `Informe exatamente ${expected} dezenas`; return; }

  savingManual.value = true;
  try {
    const draw = await drawApi.create(lotteryId.value, {
      contest_number: manualForm.contest_number,
      draw_date: manualForm.draw_date,
      numbers: rawNums,
    });
    draws.value.unshift(draw);
    manualForm.contest_number = null;
    manualForm.draw_date = '';
    manualForm.numbersRaw = '';
    await lotteryStore.fetchOne(lotteryId.value);
  } catch (e: any) {
    manualError.value = e?.response?.data?.detail ?? 'Erro ao salvar';
  } finally {
    savingManual.value = false;
  }
}

async function handleRemoveDraw(id: number) {
  if (!confirm('Excluir este sorteio?')) return;
  await drawApi.remove(lotteryId.value, id);
  draws.value = draws.value.filter((d) => d.id !== id);
  await lotteryStore.fetchOne(lotteryId.value);
}

let currentOffset = 0;

async function loadDraws() {
  loadingDraws.value = true;
  currentOffset = 0;
  try {
    draws.value = await drawApi.list(lotteryId.value, 0, 100);
  } finally {
    loadingDraws.value = false;
  }
}

async function loadMore() {
  currentOffset += 100;
  const more = await drawApi.list(lotteryId.value, currentOffset, 100);
  draws.value.push(...more);
}

onMounted(loadDraws);
</script>
