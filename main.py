from typing import Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Book
from agent import run_agent


# Create database tables
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Week 6 Book Tracker AI Agent API",
    description="A FastAPI backend for managing books and running an AI agent with tool use.",
    version="1.0.0",
)


# CORS settings for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# Pydantic Schemas
# -----------------------------

class BookCreate(BaseModel):
    title: str
    author: str
    status: str = "want_to_read"
    rating: Optional[int] = None


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    status: Optional[str] = None
    rating: Optional[int] = None


class AgentRequest(BaseModel):
    message: str


# -----------------------------
# Root Endpoint
# -----------------------------

@app.get("/")
def read_root():
    return {
        "message": "Week 6 Book Tracker AI Agent API is running.",
        "docs": "/docs",
        "agent_endpoint": "/ai/agent",
    }


# -----------------------------
# Book CRUD Endpoints
# -----------------------------

@app.get("/books")
def get_books(status: Optional[str] = None, db: Session = Depends(get_db)):
    """
    Get all books. Optionally filter by status:
    reading, read, or want_to_read.
    """
    query = db.query(Book)

    if status:
        query = query.filter(Book.status == status)

    books = query.all()

    return [
        {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "status": book.status,
            "rating": book.rating,
        }
        for book in books
    ]


@app.get("/books/{book_id}")
def get_book_by_id(book_id: int, db: Session = Depends(get_db)):
    """
    Get one book by ID.
    """
    book = db.query(Book).filter(Book.id == book_id).first()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "status": book.status,
        "rating": book.rating,
    }


@app.post("/books")
def add_book(book_data: BookCreate, db: Session = Depends(get_db)):
    """
    Add a new book.
    """
    new_book = Book(
        title=book_data.title,
        author=book_data.author,
        status=book_data.status,
        rating=book_data.rating,
    )

    db.add(new_book)
    db.commit()
    db.refresh(new_book)

    return {
        "id": new_book.id,
        "title": new_book.title,
        "author": new_book.author,
        "status": new_book.status,
        "rating": new_book.rating,
    }


@app.patch("/books/{book_id}")
def update_book_status(book_id: int, book_data: BookUpdate, db: Session = Depends(get_db)):
    """
    Update a book's status, rating, title, or author.
    This endpoint is used by the AI agent tool update_book_status.
    """
    book = db.query(Book).filter(Book.id == book_id).first()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if book_data.title is not None:
        book.title = book_data.title

    if book_data.author is not None:
        book.author = book_data.author

    if book_data.status is not None:
        book.status = book_data.status

    if book_data.rating is not None:
        book.rating = book_data.rating

    db.commit()
    db.refresh(book)

    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "status": book.status,
        "rating": book.rating,
    }


@app.put("/books/{book_id}")
def update_book_put(book_id: int, book_data: BookUpdate, db: Session = Depends(get_db)):
    """
    PUT version of book update.
    This is included as a backup because some labs use PUT instead of PATCH.
    """
    book = db.query(Book).filter(Book.id == book_id).first()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if book_data.title is not None:
        book.title = book_data.title

    if book_data.author is not None:
        book.author = book_data.author

    if book_data.status is not None:
        book.status = book_data.status

    if book_data.rating is not None:
        book.rating = book_data.rating

    db.commit()
    db.refresh(book)

    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "status": book.status,
        "rating": book.rating,
    }


@app.delete("/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    """
    Delete a book by ID.
    """
    book = db.query(Book).filter(Book.id == book_id).first()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    deleted_book = {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "status": book.status,
        "rating": book.rating,
    }

    db.delete(book)
    db.commit()

    return {
        "deleted": True,
        "book": deleted_book,
    }


# -----------------------------
# Week 5 Simple AI Endpoints
# -----------------------------

@app.post("/ai/chat")
def ai_chat(request: AgentRequest):
    """
    Simple chat endpoint.
    Kept here so the Week 5 frontend chat page still works.
    """
    result = run_agent(request.message)

    return {
        "response": result["response"],
    }


@app.post("/ai/recommend")
def ai_recommend(request: AgentRequest):
    """
    Simple recommendation endpoint.
    Kept here so the Week 5 recommendation mode still works.
    """
    recommendation_prompt = (
        "Give a book recommendation based on this request: "
        + request.message
    )

    result = run_agent(recommendation_prompt)

    return {
        "response": result["response"],
    }


# -----------------------------
# Week 6 AI Agent Endpoint
# -----------------------------

@app.post("/ai/agent")
def book_agent(request: AgentRequest):
    """
    Week 6 AI Agent endpoint.

    This endpoint runs an agent loop.
    The agent can call tools:
    - get_books
    - get_book_by_id
    - add_book
    - update_book_status
    - delete_book

    It returns both the final response and the agent_steps log.
    """
    result = run_agent(request.message)

    return {
        "response": result["response"],
        "agent_steps": result["agent_steps"],
    }