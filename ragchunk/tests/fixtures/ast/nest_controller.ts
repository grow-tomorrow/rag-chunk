import { Controller, Get, Post, Injectable, Module } from '@nestjs/common';

@Controller('users')
export class UserController {
  @Get()
  findAll() {
    return [];
  }

  @Post()
  create() {
    return { created: true };
  }
}

@Injectable()
export class UserService {
  findAll() {
    return [];
  }
}

@Module({
  controllers: [UserController],
  providers: [UserService],
})
export class UserModule {}

