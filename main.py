import os, json
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from typing import Optional, List
import models
from database import engine, SessionLocal

# Cargar variables de entorno (.env)
load_dotenv()
API_KEY = os.getenv("API_KEY")

# Iniciar app 
app = FastAPI(title="Users API", version="1.0.0")

# Crear tablas
models.Base.metadata.create_all(bind=engine)

# Dependencia DB 
def get_db(): 
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

# Seguridad por header 
api_key_header = APIKeyHeader(name="X-API-Key", description="API key por header", auto_error=True)

async def get_api_key(api_key: str = Security(api_key_header)) -> str:
    if API_KEY and api_key == API_KEY:
        return api_key
    raise HTTPException(status_code=403, detail="Could not validate credentials")

# Esquema Pydantic 
class User(BaseModel):
    user_name: str = Field(min_length=1, max_length=100)
    user_id: int = Field(gt=-1, lt=101)
    user_email: str = Field(min_length=1, max_length=100)
    age: Optional[int] = None
    recommendations: Optional[List[str]] = []
    ZIP: Optional[str] = None

# Endpoints 
@app.get("/")
def root():
    return {"message": "Users API running. Go to /docs for Swagger UI"}

# Crear usuario
@app.post("/api/v1/users/", tags=["users"])
def create_user(user: User, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # Validar email único
    existing_email = db.query(models.User).filter(models.User.user_email == user.user_email).first()
    if existing_email:
        raise HTTPException(status_code=409, detail="Email already exists")

    user_model = models.User(
        user_id=user.user_id,
        user_name=user.user_name,
        user_email=user.user_email,
        age=user.age,
        ZIP=user.ZIP,
        recommendations=json.dumps(user.recommendations)
    )
    db.add(user_model)
    db.commit()
    db.refresh(user_model)

    return {
        "user_id": user_model.user_id,
        "user_name": user_model.user_name,
        "user_email": user_model.user_email,
        "age": user_model.age,
        "ZIP": user_model.ZIP,
        "recommendations": json.loads(user_model.recommendations or "[]")
    }

# Obtener usuario por user_id
@app.get("/api/v1/users/{user_id}", tags=["users"])
def get_user(user_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    user_model = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user_id": user_model.user_id,
        "user_name": user_model.user_name,
        "user_email": user_model.user_email,
        "age": user_model.age,
        "ZIP": user_model.ZIP,
        "recommendations": json.loads(user_model.recommendations or "[]")
    }

# Actualizar usuario por user_id
@app.put("/api/v1/users/{user_id}", tags=["users"])
def update_user(user_id: int, user: User, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    user_model = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")

    # Actualizar campos
    user_model.user_name = user.user_name
    user_model.user_email = user.user_email
    user_model.age = user.age
    user_model.ZIP = user.ZIP
    user_model.recommendations = json.dumps(user.recommendations)

    db.commit()
    db.refresh(user_model)

    return {
        "user_id": user_model.user_id,
        "user_name": user_model.user_name,
        "user_email": user_model.user_email,
        "age": user_model.age,
        "ZIP": user_model.ZIP,
        "recommendations": json.loads(user_model.recommendations or "[]")
    }

# Eliminar usuario por user_id
@app.delete("/api/v1/users/{user_id}", tags=["users"])
def delete_user(user_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    user_model = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user_model)
    db.commit()

    return {"deleted_user_id": user_id}