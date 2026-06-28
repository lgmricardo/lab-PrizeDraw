import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 15_000,
});

export interface Lottery {
  id: number;
  name: string;
  total_numbers: number;
  numbers_drawn: number;
  draws_per_week: number;
  draw_count: number;
  created_at: string;
}

export interface Draw {
  id: number;
  lottery_id: number;
  contest_number: number;
  draw_date: string;
  numbers: number[];
  created_at: string;
}

export interface ImportResult {
  imported: number;
  skipped: number;
  errors: string[];
}

export const lotteryApi = {
  list: () => api.get<Lottery[]>('/lotteries').then((r) => r.data),
  create: (payload: Omit<Lottery, 'id' | 'draw_count' | 'created_at'>) =>
    api.post<Lottery>('/lotteries', payload).then((r) => r.data),
  get: (id: number) => api.get<Lottery>(`/lotteries/${id}`).then((r) => r.data),
  remove: (id: number) => api.delete(`/lotteries/${id}`),
};

export const drawApi = {
  list: (lotteryId: number, skip = 0, limit = 100) =>
    api.get<Draw[]>(`/lotteries/${lotteryId}/draws`, { params: { skip, limit } }).then((r) => r.data),
  create: (lotteryId: number, payload: Omit<Draw, 'id' | 'lottery_id' | 'created_at'>) =>
    api.post<Draw>(`/lotteries/${lotteryId}/draws`, payload).then((r) => r.data),
  importCsv: (lotteryId: number, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post<ImportResult>(`/lotteries/${lotteryId}/draws/import`, form).then((r) => r.data);
  },
  remove: (lotteryId: number, drawId: number) => api.delete(`/lotteries/${lotteryId}/draws/${drawId}`),
};
