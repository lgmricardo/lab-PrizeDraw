<template>
  <div class="space-y-6">
    <div class="flex items-start justify-between gap-4 flex-wrap">
      <div>
        <h1 class="text-2xl font-bold text-white">Loterias</h1>
        <p class="text-gray-400 text-sm mt-1">Gerencie as loterias e acesse as análises</p>
      </div>
      <button class="btn-primary" @click="showForm = !showForm">
        {{ showForm ? 'Cancelar' : '+ Nova Loteria' }}
      </button>
    </div>

    <!-- Create form -->
    <div v-if="showForm" class="card space-y-4">
      <h2 class="font-semibold text-white">Cadastrar loteria</h2>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label class="label">Nome</label>
          <input v-model="form.name" type="text" class="input" placeholder="Mega-Sena" />
        </div>
        <div>
          <label class="label">Total de números</label>
          <input v-model.number="form.total_numbers" type="number" class="input" placeholder="60" min="1" />
        </div>
        <div>
          <label class="label">Dezenas por sorteio</label>
          <input v-model.number="form.numbers_drawn" type="number" class="input" placeholder="6" min="1" />
        </div>
        <div>
          <label class="label">Sorteios por semana</label>
          <input v-model.number="form.draws_per_week" type="number" class="input" placeholder="2" min="1" />
        </div>
      </div>
      <div v-if="formError" class="text-red-400 text-sm">{{ formError }}</div>
      <div class="flex gap-3">
        <button class="btn-primary" :disabled="creating" @click="handleCreate">
          {{ creating ? 'Salvando...' : 'Salvar' }}
        </button>
        <button class="btn-secondary" @click="showForm = false">Cancelar</button>
      </div>
    </div>

    <!-- Error state -->
    <div v-if="store.error" class="card border-red-900 text-red-400 text-sm">{{ store.error }}</div>

    <!-- Loading state -->
    <div v-if="store.loading" class="flex justify-center py-12">
      <div class="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <!-- Empty state -->
    <div v-else-if="store.lotteries.length === 0 && !store.loading" class="card text-center py-12">
      <p class="text-4xl mb-3">🎱</p>
      <p class="text-gray-400">Nenhuma loteria cadastrada ainda.</p>
      <p class="text-gray-500 text-sm mt-1">Clique em "Nova Loteria" para começar.</p>
    </div>

    <!-- Lottery grid -->
    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <div
        v-for="lottery in store.lotteries"
        :key="lottery.id"
        class="card hover:border-gray-600 transition-colors group"
      >
        <div class="flex items-start justify-between mb-3">
          <RouterLink :to="`/lotteries/${lottery.id}`" class="hover:text-brand-400 transition-colors">
            <h3 class="font-semibold text-white text-lg leading-tight">{{ lottery.name }}</h3>
          </RouterLink>
          <button
            class="opacity-0 group-hover:opacity-100 btn-danger transition-opacity"
            @click="handleRemove(lottery.id, lottery.name)"
          >
            Excluir
          </button>
        </div>
        <div class="flex flex-wrap gap-2 mb-4">
          <span class="badge-blue">{{ lottery.total_numbers }} números</span>
          <span class="badge-blue">{{ lottery.numbers_drawn }} dezenas</span>
          <span class="badge-green">{{ lottery.draw_count.toLocaleString('pt-BR') }} sorteios</span>
        </div>
        <RouterLink
          :to="`/lotteries/${lottery.id}`"
          class="btn-primary w-full justify-center"
        >
          Ver análises
        </RouterLink>
      </div>
    </div>

    <!-- Preset lotteries shortcut -->
    <div v-if="store.lotteries.length === 0 && !store.loading" class="card">
      <h3 class="font-medium text-white mb-3">Loterias predefinidas</h3>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="preset in presets"
          :key="preset.name"
          class="btn-secondary text-xs"
          @click="applyPreset(preset)"
        >
          {{ preset.name }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useLotteryStore } from '@/stores/lottery';

const store = useLotteryStore();
const showForm = ref(false);
const creating = ref(false);
const formError = ref('');

const form = reactive({
  name: '',
  total_numbers: 60,
  numbers_drawn: 6,
  draws_per_week: 2,
});

const presets = [
  { name: 'Mega-Sena', total_numbers: 60, numbers_drawn: 6, draws_per_week: 2 },
  { name: 'Lotofácil', total_numbers: 25, numbers_drawn: 15, draws_per_week: 5 },
  { name: 'Quina', total_numbers: 80, numbers_drawn: 5, draws_per_week: 5 },
  { name: '+Milionária', total_numbers: 50, numbers_drawn: 6, draws_per_week: 2 },
];

function applyPreset(preset: typeof presets[0]) {
  Object.assign(form, preset);
  showForm.value = true;
}

async function handleCreate() {
  formError.value = '';
  if (!form.name.trim()) {
    formError.value = 'Nome é obrigatório';
    return;
  }
  creating.value = true;
  try {
    await store.create({ ...form });
    showForm.value = false;
    form.name = '';
  } catch (e: any) {
    formError.value = e?.response?.data?.detail ?? 'Erro ao criar loteria';
  } finally {
    creating.value = false;
  }
}

async function handleRemove(id: number, name: string) {
  if (!confirm(`Excluir "${name}" e todos os seus sorteios?`)) return;
  await store.remove(id);
}

onMounted(() => store.fetchAll());
</script>
