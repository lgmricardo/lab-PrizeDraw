import { Controller, Get, Param, ParseFloatPipe, ParseIntPipe, Query } from '@nestjs/common';
import { AnalysisService } from './analysis.service';

@Controller('api/lotteries/:lotteryId/analysis')
export class AnalysisController {
  constructor(private readonly service: AnalysisService) {}

  @Get('overview')
  getOverview(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getOverview(lotteryId);
  }

  @Get('frequency')
  getFrequency(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getFrequency(lotteryId);
  }

  @Get('distribution')
  getDistribution(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getDistribution(lotteryId);
  }

  @Get('cooccurrence')
  getCooccurrence(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getCooccurrence(lotteryId);
  }

  @Get('statistical-tests')
  getStatisticalTests(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getStatisticalTests(lotteryId);
  }

  @Get('bayesian')
  getBayesian(
    @Param('lotteryId', ParseIntPipe) lotteryId: number,
    @Query('prior_strength', new ParseFloatPipe({ optional: true })) priorStrength = 1.0,
  ) {
    return this.service.getBayesian(lotteryId, priorStrength ?? 1.0);
  }

  @Get('models')
  getModels(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getModels(lotteryId);
  }

  @Get('validation')
  getValidation(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getValidation(lotteryId);
  }

  @Get('timeseries')
  getTimeSeries(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getTimeSeries(lotteryId);
  }

  @Get('advanced-models')
  getAdvancedModels(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getAdvancedModels(lotteryId);
  }

  @Get('rules')
  getRules(@Param('lotteryId', ParseIntPipe) lotteryId: number) {
    return this.service.getRules(lotteryId);
  }
}
