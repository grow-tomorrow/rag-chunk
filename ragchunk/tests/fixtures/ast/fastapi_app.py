from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel

app = FastAPI()

# Simple route
@app.get("/api/users")
async def get_users():
    return {"users": []}

# Route with path parameter
@app.get("/api/users/{user_id}")
async def get_user(user_id: int):
    return {"user_id": user_id}

# POST route with body
@app.post("/api/users")
async def create_user(user: BaseModel):
    return {"created": user}

# Route with dependency
def get_db():
    return {"db": "connection"}

@app.get("/api/products")
async def get_products(db = Depends(get_db)):
    return {"products": []}

