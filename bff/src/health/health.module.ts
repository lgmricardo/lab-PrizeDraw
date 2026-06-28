import { Module } from '@nestjs/common';
import { BackendClientModule } from '../backend-client/backend-client.module';
import { HealthController } from './health.controller';

@Module({
  imports: [BackendClientModule],
  controllers: [HealthController],
})
export class HealthModule {}
