import { Module } from '@nestjs/common';
import { BackendClientModule } from '../backend-client/backend-client.module';
import { DrawsController } from './draws.controller';
import { DrawsService } from './draws.service';

@Module({
  imports: [BackendClientModule],
  controllers: [DrawsController],
  providers: [DrawsService],
  exports: [DrawsService],
})
export class DrawsModule {}
