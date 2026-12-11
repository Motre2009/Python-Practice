from fastapi import FastAPI
from routers import books, users

app = FastAPI(title="Library API", version="1.0.0")

app.include_router(books.router)
app.include_router(users.router)
