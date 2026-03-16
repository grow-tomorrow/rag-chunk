/**
 * Pathological NestJS controller fixture.
 * 
 * This fixture intentionally tries to break the slicer with:
 * - Braces inside block comments
 * - Braces inside line comments
 * - Template strings with ${} and nested braces
 * - Decorator stacks before exported classes
 */

import { Controller, Get, Post } from '@nestjs/common';

// This is a line comment with braces { } that should be ignored
/* This is a block comment with braces { } that should be ignored */

@Controller('users')
export class UserController {
  @Get()
  findAll() {
    // Another comment with { braces }
    return [];
  }
}

// More comments /* with { nested } braces */

@Controller('products')
export class ProductController {
  @Post()
  create() {
    // Template string with ${} and braces
    const message = `Creating product with ${JSON.stringify({ id: 1, name: "test" })}`;
    return { message };
  }
}

/* Block comment
   with multiple lines
   and { braces } inside
*/

@Controller('orders')
export class OrderController {
  @Get(':id')
  findOne(id: string) {
    // Template string with nested braces
    const query = `SELECT * FROM orders WHERE id = ${id} AND status = '${"active"}'`;
    return { query };
  }
}

// Line comment with { } braces
@Controller('complex')
export class ComplexController {
  @Post()
  complex() {
    // String with braces that look like code
    const fakeCode = "function test() { return { value: 1 }; }";
    // Template with nested expressions
    const template = `Value: ${JSON.stringify({ nested: { deep: { value: 42 } } })}`;
    return { fakeCode, template };
  }
}

