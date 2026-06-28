import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  app.enableCors({
    origin: process.env.FRONTEND_URL || 'http://localhost:5173',
    methods: ['GET', 'POST', 'DELETE'],
  });
  const port = process.env.PORT || 3000;
  await app.listen(port);
  console.log(`BFF running on http://localhost:${port}`);
}
bootstrap();
