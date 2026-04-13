from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from models import Product
from database import SessionLocal, engine
import database_modles
import models
import auth
from sqlalchemy.orm import Session


app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

database_modles.Base.metadata.create_all(bind = engine)

@app.get("/")

def great():
    return "Hello guysss welcome... my name is shouryaaaa"

@app.post("/register", response_model=models.UserResponse)
def register(user: models.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(database_modles.User).filter(database_modles.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = auth.get_password_hash(user.password)
    new_user = database_modles.User(username=user.username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/token", response_model=models.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(database_modles.User).filter(database_modles.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

products = [
    Product(id = 1,name = "phone",description = "budget phone",price = 99,quantity = 10),
    Product(id = 2, name = "laptop",description = "gaming laptop",price = 993,quantity = 15),
    Product(id = 3, name = "Dildo", description="soft silicon dildo", price= 120, quantity=100),
]

def init_db():
    db = SessionLocal()

    count = db.query(database_modles.Product).count


    if count == 0:
        for product in products:
            db.add(database_modles.Product(**product.model_dump()))
        
        db.commit()

init_db()

@app.get("/products")

def get_all_products(db: Session = Depends(get_db)):
    db_products = db.query(database_modles.Product).all()

    return db_products


@app.get("/product/{id}")
def get_product_by_id(id: int, db: Session = Depends(get_db)):
    db_product = db.query(database_modles.Product).filter(database_modles.Product.id == id).first()
    if db_product:
        return db_product

    return "product not found"



@app.post("/products")
def add_product(product: Product,db: Session = Depends(get_db), current_user: database_modles.User = Depends(auth.get_current_user)):
    db.add(database_modles.Product(**product.model_dump()))
    db.commit()
    return product

@app.put("/products/{id}")
def update_product(id: int, product: Product, db: Session = Depends(get_db), current_user: database_modles.User = Depends(auth.get_current_user)):
    
    db_product = db.query(database_modles.Product).filter(database_modles.Product.id == id).first()
    if db_product:
        db_product.name = product.name
        db_product.description = product.description
        db_product.price = product.price
        db_product.quantity = product.quantity
        db.commit()
        return "Product updated"
    else:
        return "No product found"


@app.delete("/products/{id}")
def delete_product(id: int, db: Session = Depends(get_db), current_user: database_modles.User = Depends(auth.get_current_user)):
    

    db_product = db.query(database_modles.Product).filter(database_modles.Product.id == id).first()

    if db_product:
        db.delete(db_product)
        db.commit()
        return "Product deleted"
    else:
        return "No product found"