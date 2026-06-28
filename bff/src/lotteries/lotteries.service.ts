import { Injectable } from '@nestjs/common';
import { BackendClientService } from '../backend-client/backend-client.service';

export interface Lottery {
  id: number;
  name: string;
  total_numbers: number;
  numbers_drawn: number;
  draws_per_week: number;
  draw_count: number;
  created_at: string;
}

export interface LotteryCreate {
  name: string;
  total_numbers: number;
  numbers_drawn: number;
  draws_per_week?: number;
}

@Injectable()
export class LotteriesService {
  constructor(private readonly backend: BackendClientService) {}

  async list(): Promise<Lottery[]> {
    return this.backend.get<Lottery[]>('/api/v1/lotteries');
  }

  async create(payload: LotteryCreate): Promise<Lottery> {
    return this.backend.post<Lottery>('/api/v1/lotteries', payload);
  }

  async get(id: number): Promise<Lottery> {
    return this.backend.get<Lottery>(`/api/v1/lotteries/${id}`);
  }

  async remove(id: number): Promise<void> {
    return this.backend.delete(`/api/v1/lotteries/${id}`);
  }
}
