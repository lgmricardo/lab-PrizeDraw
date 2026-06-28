import { Body, Controller, Delete, Get, Param, ParseIntPipe, Post } from '@nestjs/common';
import { LotteriesService, LotteryCreate } from './lotteries.service';

@Controller('api/lotteries')
export class LotteriesController {
  constructor(private readonly service: LotteriesService) {}

  @Get()
  list() {
    return this.service.list();
  }

  @Post()
  create(@Body() body: LotteryCreate) {
    return this.service.create(body);
  }

  @Get(':id')
  get(@Param('id', ParseIntPipe) id: number) {
    return this.service.get(id);
  }

  @Delete(':id')
  remove(@Param('id', ParseIntPipe) id: number) {
    return this.service.remove(id);
  }
}
