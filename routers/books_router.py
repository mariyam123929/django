from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from starlette import status

from deps import require_roles, get_db
from helpers import paginate
from schemas import BookOut, BookCreate
from models import Book, Author, Role

router = APIRouter(prefix="/api/books", tags=["books"])


@router.post("/", response_model=BookOut, dependencies=[Depends(require_roles(Role.admin))], status_code=201)
def create_book(payload: BookCreate, db: Session = Depends(get_db)):

    author = db.query(Author).get(payload.author_id)
    if author is None:
        raise HTTPException(status_code=400, detail="Author not found")

    book = Book(
        title=payload.title.strip(),
        pages=payload.pages,
        author_id=payload.author_id
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get("/", response_model=dict, status_code=200)
def list_books(
        q: Optional[str] = Query(None),
        order: str = Query("title"),
        page: int = Query(1, ge=1),
        size: int = Query(10, ge=1, le=100),
        db: Session = Depends(get_db)
):

    query = db.query(Book)

    if q:
        query = query.filter(Book.title.ilike(f"%{q}%"))

    if order.lstrip("-") not in {"title", "id", "pages"}:
        order = "title"

    col = getattr(Book, order.lstrip("-"))
    if order.startswith("-"):
        col = col.desc()

    query = query.order_by(col)

    data = paginate(query, page=page, size=size)
    data["results"] = [BookOut.from_orm(b) for b in data["results"]]
    return data


@router.patch("/{book_id}", response_model=BookOut, dependencies=[Depends(require_roles(Role.admin))], status_code=200)
def update_book(book_id: int, payload: BookCreate, db: Session = Depends(get_db)):

    book = db.query(Book).get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    author = db.query(Author).get(payload.author_id)
    if author is None:
        raise HTTPException(status_code=400, detail="Author not found")

    book.title = payload.title.strip()
    book.pages = payload.pages
    book.author_id = payload.author_id

    db.commit()
    db.refresh(book)
    return BookOut.from_orm(book)


@router.delete("/{book_id}", dependencies=[Depends(require_roles(Role.admin))], status_code=204)
def delete_book(book_id: int, db: Session = Depends(get_db)):

    book = db.query(Book).get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    db.delete(book)
    db.commit()
    return None
)