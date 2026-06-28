import { Injectable } from '@nestjs/common';
import { BackendClientService } from '../backend-client/backend-client.service';

export interface Draw {
  id: number;
  lottery_id: number;
  contest_number: number;
  draw_date: string;
  numbers: number[];
  created_at: string;
}

export interface DrawCreate {
  contest_number: number;
  draw_date: string;
  numbers: number[];
}

export interface ImportResult {
  imported: number;
  skipped: number;
  errors: string[];
}

@Injectable()
export class DrawsService {
  constructor(private readonly backend: BackendClientService) {}

  async list(lotteryId: number, skip = 0, limit = 100): Promise<Draw[]> {
    return this.backend.get<Draw[]>(`/api/v1/lotteries/${lotteryId}/draws?skip=${skip}&limit=${limit}`);
  }

  async create(lotteryId: number, payload: DrawCreate): Promise<Draw> {
    return this.backend.post<Draw>(`/api/v1/lotteries/${lotteryId}/draws`, payload);
  }

  async importCsv(lotteryId: number, formData: FormData): Promise<ImportResult> {
    return this.backend.post<ImportResult>(`/api/v1/lotteries/${lotteryId}/draws/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  }

  async remove(lotteryId: number, drawId: number): Promise<void> {
    return this.backend.delete(`/api/v1/lotteries/${lotteryId}/draws/${drawId}`);
  }
}
