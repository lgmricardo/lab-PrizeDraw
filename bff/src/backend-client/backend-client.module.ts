import { HttpModule } from '@nestjs/axios';
import { Module } from '@nestjs/common';
import { BackendClientService } from './backend-client.service';

@Module({
  imports: [
    HttpModule.register({
      baseURL: process.env.BACKEND_URL || 'http://localhost:8000',
      timeout: 60_000,
    }),
  ],
  providers: [BackendClientService],
  exports: [BackendClientService],
})
export class BackendClientModule {}
