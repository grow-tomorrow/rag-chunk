from pydantic import BaseModel, validator, Field
from typing import Optional

# Simple model
class User(BaseModel):
    username: str
    email: str

# Model with validator
class Product(BaseModel):
    name: str
    price: float

    @validator('price')
    def validate_price(cls, v):
        if v < 0:
            raise ValueError('Price must be positive')
        return v

# Model with Field
class Order(BaseModel):
    order_id: int = Field(..., description="Order identifier")
    total: float = Field(gt=0, description="Order total")

