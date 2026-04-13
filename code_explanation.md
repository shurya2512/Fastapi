# Code Explanation

This document provides a line-by-line and file-by-file explanation of the FastAPI project.

## 1. `database.py`
This file configures the connection to your PostgreSQL database.

* **Line 2-3:** `from sqlalchemy import create_engine`, `from sqlalchemy.orm import sessionmaker` - Imports SQLAlchemy tools needed to connect to the database and create sessions (conversations with the database).
* **Line 5:** `db_url = "postgresql://postgres:shourya06@localhost:5432/shourya"` - The connection string that tells SQLAlchemy exactly how to connect to your PostgreSQL database.
* **Line 6:** `engine = create_engine(db_url)` - The "engine" is the starting point for any SQLAlchemy application. It manages the connection pool and dialect setup.
* **Line 7:** `SessionLocal = sessionmaker(autocommit = False, autoflush = False, bind = engine)` - Creates a custom session factory configured to not commit automatically and bound to your engine for executing SQL queries.

## 2. `database_modles.py`
This file defines the SQLAlchemy ORM schema. It translates Python classes into database tables.

* **Line 1:** `from sqlalchemy import Column, Integer, Float, String` - Imports the data types you can use for database columns.
* **Line 2:** `from sqlalchemy.ext.declarative import declarative_base` - Imports the factory function that creates a base class for your declarative class definitions.
* **Line 4:** `Base = declarative_base()` - The base class that all your database models will inherit from.
* **Line 6:** `class Product(Base):` - Defines the `Product` model, representing a single table in the database.
* **Line 9:** `__tablename__ = "product"` - Explicitly sets the name of the database table to `product`.
* **Line 11-15:** Defines the columns of the `product` table. 
   - `id`: An integer primary key which is indexed for faster lookups.
   - `name`, `description`: String columns.
   - `price`: A float column.
   - `quantity`: An integer column.

## 3. `models.py`
This file defines the data validation shapes using Pydantic. Pydantic ensures the information coming in and going out of your API matches expected rules.

* **Line 2:** `from pydantic import BaseModel` - Imports the foundation for Pydantic models.
* **Line 4:** `class Product(BaseModel):` - Defines a Pydantic schema for an API request/response.
* **Line 5-9:** Lists the attributes that any incoming product data must have, along with their expected types. If a user posts data that doesn't match this (e.g., passing a string for a price), FastAPI will automatically reject the request.
* **Line 11-16:** (Commented out code) You don't need `__init__` in Pydantic models, they handle instantiation under the hood based on the types you specify.

## 4. `main.py`
This is the core of your FastAPI application defining all routes (endpoints).

* **Line 1-6:** Imports necessary libraries: FastAPI itself, CORS middleware, your models (`Product`), your database components (`SessionLocal`, `engine`), and your SQLAlchemy models (`database_modles`).
* **Line 9:** `app = FastAPI()` - Initializes your FastAPI application instance.
* **Line 11-15:** Sets up Cross-Origin Resource Sharing (CORS). It allows your frontend or other web origins (specifically `http://localhost:3000`) to request data from this API without being blocked by the browser.
* **Line 17:** `database_modles.Base.metadata.create_all(bind = engine)` - This creates the tables in your PostgreSQL database based on the structure defined in `database_modles.py` if they do not already exist.
* **Line 19-22:** `@app.get("/") def great():` - Creates a simple GET endpoint at the root URL (`/`) which returns a welcome string.
* **Line 24-28:** `products = [...]` - A list of dummy Pydantic `Product` objects used to seed the database initially.
* **Line 31-36:** `def get_db():` - A dependency function that provides a database session to your route handlers. It yields the session, allowing your request to use it, and ensures it's safely closed in the `finally` block when the request is done.
* **Line 38-50:** `def init_db():` - A function that attempts to populate your database with dummy data on boot.
   - *Note on a bug:* `count = db.query(database_modles.Product).count` currently assigns the `count` **function itself** instead of calling it. It should be `count()`. Currently, `count == 0` evaluates to False, so this initialization logic gets skipped.
   - `db.add(...)` creates a new SQLAlchemy row based on the Pydantic data using `**product.model_dump()` to unpack the dictionary.
* **Line 52-57:** `@app.get("/products")` - Fetches all products stored in the database table and returns a list of them. It injects the database dependency using `Depends(get_db)`.
* **Line 60-66:** `@app.get("/product/{id}")` - Fetches a specific product by its integer ID. If a product matches the query, it is returned. Otherwise, returns `"product not found"`.
* **Line 70-74:** `@app.post("/products")` - An endpoint to add a new product. It expects a JSON request body matching the Pydantic `Product` model. Unpacks it into the SQLAlchemy schema, commits to the database, and returns the newly added product.
* **Line 76-88:** `@app.put("/products/{id}")` - Updates an existing product. It finds the product by ID, overwrites the columns with data from the request body, commits the changes, and returns `"Product updated"`.
* **Line 76-88:** `@app.put("/products/{id}")` - Updates an existing product. It finds the product by ID, overwrites the columns with data from the request body, commits the changes, and returns `"Product updated"`.
* **Line 91-102:** `@app.delete("/products/{id}")` - Deletes a product by ID. If found, uses `db.delete(db_product)` and commits the transaction.

## 5. `auth.py` (New file for Authentication)
This file handles everything related to hashing passwords and generating/verifying JWT (JSON Web Tokens) for user sessions.

* **Line 1-10:** Imports libraries needed for cryptography (`passlib.context.CryptContext`), generating JWTs (`jose.jwt`), determining expiration times (`datetime`), and interacting with FastAPI's security constraints (`OAuth2PasswordBearer`, `Depends`, `HTTPException`).
* **Line 13-15:** Configuration variables. `SECRET_KEY` is a crucial string used to cryptographically sign your tokens (so users cannot forge them). `ALGORITHM` specifies the hashing algorithm (HS256). `ACCESS_TOKEN_EXPIRE_MINUTES` determines how long a user stays logged in before needing to re-authenticate.
* **Line 17:** `pwd_context = CryptContext(...)` - Initializes the password hashing context using the `bcrypt` algorithm.
* **Line 18:** `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")` - This tells FastAPI exactly which endpoint (`/token`) the frontend will call to get a token. It enables the automatically generated "Authorize" button in Swagger UI (`/docs`).
* **Line 27-31:** `verify_password` and `get_password_hash` - Utility functions that take a plain text password and securely salt & hash it for safe storage in the database, or compare an inputted password against the stored hash.
* **Line 33-41:** `create_access_token` - Creates the actual JWT string. It takes the user's data (like their username), adds an expiration timestamp (`exp`), and signs it using the `SECRET_KEY`.
* **Line 43-61:** `get_current_user` - A vital dependency function used to protect secure routes. 
   - It intercepts the incoming request's `Authorization: Bearer <token>` header.
   - It decodes the token using the `SECRET_KEY`.
   - If the token is valid, it extracts the username and looks up the User matching that username in the database.
   - If anything fails (expired token, invalid signature, user deleted in database), it throws an `HTTP 401 Unauthorized` exception.
   - If successful, it returns the actual `User` database object, granting the route access to the logged-in user's identity.

## Authentication Modifications in Existing Files

### In `database_modles.py`
* **Line 17-22:** `class User(Base):` - We created a new table called `users` to store registered users. It contains an auto-incrementing `id`, a unique `username`, and securely stores the `hashed_password` (we never store plain-text passwords!).

### In `models.py`
* **Line 18-34:** We added new Pydantic models to validate the data coming in and going out for authentication:
  - `UserCreate`: validates incoming data for registration (`username`, `password`).
  - `UserResponse`: determines what data is sent back after a user registers or is queried (sending `id` and `username`, but safely omitting the password).
  - `Token` & `TokenData`: define the structure of the JWT payload and responses.

### In `main.py`
* **Line 35-45:** `@app.post("/register")` - New route that accepts a `UserCreate` object from the request. It first queries the database to see if the username is taken. If not, it hashes the password and saves the new User into the Postgres database.
* **Line 47-60:** `@app.post("/token")` - The login endpoint. It expects an OAuth2 form containing a `username` and `password`. It searches for the user, verifies the password hash, and if successful, generates and returns a JWT access token.
* **Line 101, 107, 122:** (Product routes for `POST`, `PUT`, `DELETE`) - We injected a new dependency: `current_user: database_modles.User = Depends(auth.get_current_user)`. Because of this single parameter, FastAPI now inherently protects these endpoints. Only requests bearing a valid JWT token in their headers can create, edit, or delete products. Get routes (`/products`) remain unprotected so anyone can view them.
