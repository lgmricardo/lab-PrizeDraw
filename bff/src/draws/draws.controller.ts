import {
  Body,
  Controller,
  Delete,
  Get,
  Param,
  ParseIntPipe,
  Post,
  Query,
  Req,
  UploadedFile,
  UseInterceptors,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import { Request } from 'express';
import { DrawCreate, DrawsService } from './draws.service';

@Controller('api/lotteries/:lotteryId/draws')
export class DrawsController {
  constructor(private readonly service: DrawsService) {}

  @Get()
  list(
    @Param('lotteryId', ParseIntPipe) lotteryId: number,
    @Query('skip') skip = 0,
    @Query('limit') limit = 100,
  ) {
    return this.service.list(lotteryId, Number(skip), Number(limit));
  }

  @Post()
  create(@Param('lotteryId', ParseIntPipe) lotteryId: number, @Body() body: DrawCreate) {
    return this.service.create(lotteryId, body);
  }

  @Post('import')
  @UseInterceptors(FileInterceptor('file'))
  async importCsv(
    @Param('lotteryId', ParseIntPipe) lotteryId: number,
    @UploadedFile() file: Express.Multer.File,
    @Req() req: Request,
  ) {
    const FormData = (await import('form-data')).default;
    const form = new FormData();
    form.append('file', file.buffer, { filename: file.originalname, contentType: file.mimetype });
    return this.service.importCsv(lotteryId, form as unknown as globalThis.FormData);
  }

  @Delete(':drawId')
  remove(
    @Param('lotteryId', ParseIntPipe) lotteryId: number,
    @Param('drawId', ParseIntPipe) drawId: number,
  ) {
    return this.service.remove(lotteryId, drawId);
  }
}
