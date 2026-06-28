import { HttpModule } from '@nestjs/axios';
import { CacheModule } from '@nestjs/cache-manager';
import { Module } from '@nestjs/common';
import { AnalysisModule } from './analysis/analysis.module';
import { BackendClientModule } from './backend-client/backend-client.module';
import { DrawsModule } from './draws/draws.module';
import { HealthModule } from './health/health.module';
import { LotteriesModule } from './lotteries/lotteries.module';

@Module({
  imports: [
    HttpModule,
    CacheModule.register({ ttl: 60_000, isGlobal: true }),
    BackendClientModule,
    HealthModule,
    LotteriesModule,
    DrawsModule,
    AnalysisModule,
  ],
})
export class AppModule {}
