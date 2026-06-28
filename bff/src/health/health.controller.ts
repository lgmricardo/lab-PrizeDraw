import { Controller, Get } from '@nestjs/common';
import { BackendClientService } from '../backend-client/backend-client.service';

@Controller('health')
export class HealthController {
  constructor(private readonly backend: BackendClientService) {}

  @Get()
  async check() {
    try {
      const backendHealth = await this.backend.get<{ status: string; service: string }>('/health');
      return {
        status: 'ok',
        service: 'bff',
        dependencies: { backend: backendHealth },
      };
    } catch {
      return {
        status: 'degraded',
        service: 'bff',
        dependencies: { backend: { status: 'unreachable' } },
      };
    }
  }
}
