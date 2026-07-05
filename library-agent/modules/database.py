"""
database.py — SQLAlchemy models and database initialization
for Library AI Agent.
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import json

db = SQLAlchemy()


# ─────────────────────────────────────────────────────────────
#  User / Student model
# ─────────────────────────────────────────────────────────────
class User(db.Model):
    __tablename__ = "users"

    id             = db.Column(db.Integer, primary_key=True)
    student_id     = db.Column(db.String(20), unique=True, nullable=False)
    name           = db.Column(db.String(100), nullable=False)
    email          = db.Column(db.String(120), unique=True, nullable=False)
    password_hash  = db.Column(db.String(256), nullable=False)
    department     = db.Column(db.String(100))
    semester       = db.Column(db.Integer, default=1)
    course         = db.Column(db.String(100))
    interests      = db.Column(db.Text, default="[]")   # JSON list
    role           = db.Column(db.String(20), default="student")  # student | librarian | admin
    avatar_url     = db.Column(db.String(256), default="")
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)
    last_login     = db.Column(db.DateTime)

    borrows        = db.relationship("BorrowRecord", backref="user", lazy=True)
    reservations   = db.relationship("Reservation", backref="user", lazy=True)
    chat_sessions  = db.relationship("ChatSession", backref="user", lazy=True)

    def get_interests(self):
        try:
            return json.loads(self.interests or "[]")
        except Exception:
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "name": self.name,
            "email": self.email,
            "department": self.department,
            "semester": self.semester,
            "course": self.course,
            "interests": self.get_interests(),
            "role": self.role,
            "avatar_url": self.avatar_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────────────────────────
#  Book model
# ─────────────────────────────────────────────────────────────
class Book(db.Model):
    __tablename__ = "books"

    id             = db.Column(db.Integer, primary_key=True)
    title          = db.Column(db.String(300), nullable=False)
    author         = db.Column(db.String(200))
    isbn           = db.Column(db.String(20), unique=True)
    publisher      = db.Column(db.String(200))
    year           = db.Column(db.Integer)
    edition        = db.Column(db.String(20))
    category       = db.Column(db.String(100))          # textbook | reference | journal | ebook
    subject        = db.Column(db.String(200))
    department     = db.Column(db.String(100))
    description    = db.Column(db.Text)
    cover_url      = db.Column(db.String(256), default="")
    total_copies   = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)
    location       = db.Column(db.String(100))          # shelf/rack info
    tags           = db.Column(db.Text, default="[]")   # JSON list of keywords
    rating         = db.Column(db.Float, default=0.0)
    borrow_count   = db.Column(db.Integer, default=0)
    is_ebook       = db.Column(db.Boolean, default=False)
    ebook_url      = db.Column(db.String(512))
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)

    borrows        = db.relationship("BorrowRecord", backref="book", lazy=True)
    reservations   = db.relationship("Reservation", backref="book", lazy=True)

    def get_tags(self):
        try:
            return json.loads(self.tags or "[]")
        except Exception:
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "isbn": self.isbn,
            "publisher": self.publisher,
            "year": self.year,
            "edition": self.edition,
            "category": self.category,
            "subject": self.subject,
            "department": self.department,
            "description": self.description,
            "cover_url": self.cover_url,
            "total_copies": self.total_copies,
            "available_copies": self.available_copies,
            "location": self.location,
            "tags": self.get_tags(),
            "rating": self.rating,
            "borrow_count": self.borrow_count,
            "is_ebook": self.is_ebook,
            "ebook_url": self.ebook_url,
        }


# ─────────────────────────────────────────────────────────────
#  Borrow Record model
# ─────────────────────────────────────────────────────────────
class BorrowRecord(db.Model):
    __tablename__ = "borrow_records"

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id        = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    borrow_date    = db.Column(db.Date, default=date.today)
    due_date       = db.Column(db.Date)
    return_date    = db.Column(db.Date)
    status         = db.Column(db.String(20), default="borrowed")  # borrowed | returned | overdue
    fine_amount    = db.Column(db.Float, default=0.0)
    fine_paid      = db.Column(db.Boolean, default=False)
    renewed_count  = db.Column(db.Integer, default=0)

    def to_dict(self):
        book = Book.query.get(self.book_id)
        return {
            "id": self.id,
            "user_id": self.user_id,
            "book_id": self.book_id,
            "book_title": book.title if book else "Unknown",
            "book_author": book.author if book else "",
            "borrow_date": self.borrow_date.isoformat() if self.borrow_date else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "status": self.status,
            "fine_amount": self.fine_amount,
            "fine_paid": self.fine_paid,
        }


# ─────────────────────────────────────────────────────────────
#  Reservation model
# ─────────────────────────────────────────────────────────────
class Reservation(db.Model):
    __tablename__ = "reservations"

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id        = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    reserved_at    = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at     = db.Column(db.DateTime)
    status         = db.Column(db.String(20), default="pending")  # pending | ready | cancelled | expired
    queue_position = db.Column(db.Integer, default=1)

    def to_dict(self):
        book = Book.query.get(self.book_id)
        return {
            "id": self.id,
            "user_id": self.user_id,
            "book_id": self.book_id,
            "book_title": book.title if book else "Unknown",
            "reserved_at": self.reserved_at.isoformat() if self.reserved_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "status": self.status,
            "queue_position": self.queue_position,
        }


# ─────────────────────────────────────────────────────────────
#  Chat Session model
# ─────────────────────────────────────────────────────────────
class ChatSession(db.Model):
    __tablename__ = "chat_sessions"

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    session_token  = db.Column(db.String(64), unique=True, nullable=False)
    messages       = db.Column(db.Text, default="[]")   # JSON list of {role, content, ts}
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at     = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def get_messages(self):
        try:
            return json.loads(self.messages or "[]")
        except Exception:
            return []

    def add_message(self, role: str, content: str):
        msgs = self.get_messages()
        msgs.append({"role": role, "content": content, "ts": datetime.utcnow().isoformat()})
        # Keep only last 40 turns to stay within token budget
        self.messages = json.dumps(msgs[-40:])
        self.updated_at = datetime.utcnow()
