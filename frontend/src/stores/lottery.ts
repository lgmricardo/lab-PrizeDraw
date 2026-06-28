import { defineStore } from 'pinia';
import { ref } from 'vue';
import { type Lottery, lotteryApi } from '@/composables/useApi';

export const useLotteryStore = defineStore('lottery', () => {
  const lotteries = ref<Lottery[]>([]);
  const current = ref<Lottery | null>(null);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function fetchAll() {
    loading.value = true;
    error.value = null;
    try {
      lotteries.value = await lotteryApi.list();
    } catch (e: any) {
      error.value = e?.response?.data?.detail ?? 'Erro ao carregar loterias';
    } finally {
      loading.value = false;
    }
  }

  async function fetchOne(id: number) {
    loading.value = true;
    error.value = null;
    try {
      current.value = await lotteryApi.get(id);
    } catch (e: any) {
      error.value = e?.response?.data?.detail ?? 'Loteria não encontrada';
    } finally {
      loading.value = false;
    }
  }

  async function create(payload: Omit<Lottery, 'id' | 'draw_count' | 'created_at'>) {
    const created = await lotteryApi.create(payload);
    lotteries.value.unshift(created);
    return created;
  }

  async function remove(id: number) {
    await lotteryApi.remove(id);
    lotteries.value = lotteries.value.filter((l) => l.id !== id);
    if (current.value?.id === id) current.value = null;
  }

  return { lotteries, current, loading, error, fetchAll, fetchOne, create, remove };
});
