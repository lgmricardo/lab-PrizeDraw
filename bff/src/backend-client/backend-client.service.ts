import { HttpService } from '@nestjs/axios';
import { Injectable } from '@nestjs/common';
import { AxiosRequestConfig } from 'axios';
import { firstValueFrom } from 'rxjs';

@Injectable()
export class BackendClientService {
  constructor(private readonly http: HttpService) {}

  async get<T>(path: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await firstValueFrom(this.http.get<T>(path, config));
    return response.data;
  }

  async post<T>(path: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const response = await firstValueFrom(this.http.post<T>(path, data, config));
    return response.data;
  }

  async delete<T>(path: string): Promise<T> {
    const response = await firstValueFrom(this.http.delete<T>(path));
    return response.data;
  }
}
