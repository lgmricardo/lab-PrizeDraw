import { Module } from '@nestjs/common';
import { BackendClientModule } from '../backend-client/backend-client.module';
import { AnalysisController } from './analysis.controller';
import { AnalysisService } from './analysis.service';

@Module({
  imports: [BackendClientModule],
  controllers: [AnalysisController],
  providers: [AnalysisService],
})
export class AnalysisModule {}
