"""
app.py — Flask backend for Library AI Agent
Main application entry point with all REST API routes.
"""

import os
import uuid
import json
from datetime import datetime, date, timedelta

from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager, jwt_required, get_jwt_identity, create_access_token
)
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

# ── App Factory ──────────────────────────────────────────────
def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")

    # Config
    app.config["SECRET_KEY"]                 = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    app.config["JWT_SECRET_KEY"]             = os.getenv("JWT_SECRET_KEY", "dev-jwt-key")
    app.config["SQLALCHEMY_DATABASE_URI"]    = os.getenv("DATABASE_URL", "sqlite:///library.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_ACCESS_TOKEN_EXPIRES"]   = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 86400))
    )

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Lazy imports to avoid circular dependency
    from modules.database import db, User, Book, BorrowRecord, Reservation, ChatSession
    from modules.auth import hash_password, check_password, generate_token
    from modules.agent import get_agent
    from modules.seed_data import seed_database

    db.init_app(app)
    JWTManager(app)

    with app.app_context():
        db.create_all()
        seed_database(app)

    # ─────────────────────────────────────────────────────────
    # Serve frontend
    # ─────────────────────────────────────────────────────────
    @app.route("/")
    def index():
        return send_from_directory("templates", "index.html")

    @app.route("/static/<path:filename>")
    def static_files(filename):
        return send_from_directory("static", filename)

    # ─────────────────────────────────────────────────────────
    # AUTH routes
    # ─────────────────────────────────────────────────────────
    @app.route("/api/auth/register", methods=["POST"])
    def register():
        data = request.get_json(silent=True) or {}
        required = ["student_id", "name", "email", "password"]
        if not all(k in data for k in required):
            return jsonify({"error": "Missing required fields"}), 400

        if User.query.filter_by(email=data["email"]).first():
            return jsonify({"error": "Email already registered"}), 409
        if User.query.filter_by(student_id=data["student_id"]).first():
            return jsonify({"error": "Student ID already registered"}), 409

        user = User(
            student_id=data["student_id"],
            name=data["name"],
            email=data["email"],
            password_hash=hash_password(data["password"]),
            department=data.get("department", ""),
            semester=int(data.get("semester", 1)),
            course=data.get("course", ""),
            interests=json.dumps(data.get("interests", [])),
            role="student",
        )
        db.session.add(user)
        db.session.commit()

        token = generate_token(user.id, user.role)
        return jsonify({"token": token, "user": user.to_dict()}), 201

    @app.route("/api/auth/login", methods=["POST"])
    def login():
        data = request.get_json(silent=True) or {}
        email    = data.get("email", "").strip().lower()
        password = data.get("password", "")

        user = User.query.filter_by(email=email).first()
        if not user or not check_password(password, user.password_hash):
            return jsonify({"error": "Invalid email or password"}), 401

        user.last_login = datetime.utcnow()
        db.session.commit()
        token = generate_token(user.id, user.role)
        return jsonify({"token": token, "user": user.to_dict()})

    @app.route("/api/auth/me", methods=["GET"])
    @jwt_required()
    def get_me():
        uid  = int(get_jwt_identity())
        user = User.query.get_or_404(uid)
        return jsonify(user.to_dict())

    @app.route("/api/auth/update-profile", methods=["PUT"])
    @jwt_required()
    def update_profile():
        uid  = int(get_jwt_identity())
        user = User.query.get_or_404(uid)
        data = request.get_json(silent=True) or {}

        allowed = ["name", "department", "semester", "course", "interests", "avatar_url"]
        for field in allowed:
            if field in data:
                val = data[field]
                if field == "interests":
                    val = json.dumps(val) if isinstance(val, list) else val
                setattr(user, field, val)

        db.session.commit()
        return jsonify(user.to_dict())

    # ─────────────────────────────────────────────────────────
    # BOOKS routes
    # ─────────────────────────────────────────────────────────
    @app.route("/api/books", methods=["GET"])
    def get_books():
        q          = request.args.get("q", "").strip()
        department = request.args.get("department", "")
        category   = request.args.get("category", "")
        available  = request.args.get("available", "")
        page       = int(request.args.get("page", 1))
        per_page   = int(request.args.get("per_page", 12))

        query = Book.query

        if q:
            pattern = f"%{q}%"
            query = query.filter(
                db.or_(
                    Book.title.ilike(pattern),
                    Book.author.ilike(pattern),
                    Book.isbn.ilike(pattern),
                    Book.subject.ilike(pattern),
                    Book.tags.ilike(pattern),
                    Book.description.ilike(pattern),
                )
            )
        if department:
            query = query.filter(Book.department.ilike(f"%{department}%"))
        if category:
            query = query.filter(Book.category == category)
        if available == "true":
            query = query.filter(Book.available_copies > 0)

        query = query.order_by(Book.borrow_count.desc())
        total = query.count()
        books = query.offset((page - 1) * per_page).limit(per_page).all()

        return jsonify({
            "books": [b.to_dict() for b in books],
            "total": total,
            "page": page,
            "pages": (total + per_page - 1) // per_page,
        })

    @app.route("/api/books/<int:book_id>", methods=["GET"])
    def get_book(book_id):
        book = Book.query.get_or_404(book_id)
        return jsonify(book.to_dict())

    @app.route("/api/books/popular", methods=["GET"])
    def popular_books():
        books = Book.query.order_by(Book.borrow_count.desc()).limit(8).all()
        return jsonify([b.to_dict() for b in books])

    @app.route("/api/books/new-arrivals", methods=["GET"])
    def new_arrivals():
        books = Book.query.order_by(Book.created_at.desc()).limit(8).all()
        return jsonify([b.to_dict() for b in books])

    # ─────────────────────────────────────────────────────────
    # RECOMMENDATIONS route
    # ─────────────────────────────────────────────────────────
    @app.route("/api/books/recommend", methods=["GET"])
    @jwt_required()
    def recommend_books():
        uid  = int(get_jwt_identity())
        user = User.query.get_or_404(uid)

        # Find books matching the student's department
        dept_books = Book.query.filter(
            Book.department.ilike(f"%{user.department}%")
        ).order_by(Book.rating.desc()).limit(10).all()

        # If fewer than 4, add popular books from any department
        if len(dept_books) < 4:
            extra = Book.query.order_by(Book.borrow_count.desc()).limit(8).all()
            seen  = {b.id for b in dept_books}
            dept_books += [b for b in extra if b.id not in seen]

        return jsonify([b.to_dict() for b in dept_books[:8]])

    # ─────────────────────────────────────────────────────────
    # BORROW routes
    # ─────────────────────────────────────────────────────────
    @app.route("/api/borrow", methods=["POST"])
    @jwt_required()
    def borrow_book():
        uid  = int(get_jwt_identity())
        user = User.query.get_or_404(uid)
        data = request.get_json(silent=True) or {}
        book_id = data.get("book_id")
        if not book_id:
            return jsonify({"error": "book_id required"}), 400

        book = Book.query.get_or_404(book_id)

        max_books = int(os.getenv("MAX_BOOKS_PER_STUDENT", 5))
        active_borrows = BorrowRecord.query.filter_by(
            user_id=uid, status="borrowed"
        ).count()
        if active_borrows >= max_books:
            return jsonify({"error": f"Maximum borrow limit ({max_books}) reached"}), 400

        if book.available_copies < 1:
            return jsonify({"error": "No copies available. Please reserve the book."}), 400

        # Check not already borrowed
        existing = BorrowRecord.query.filter_by(
            user_id=uid, book_id=book_id, status="borrowed"
        ).first()
        if existing:
            return jsonify({"error": "You have already borrowed this book"}), 400

        borrow_days = int(os.getenv("MAX_BORROW_DAYS", 14))
        record = BorrowRecord(
            user_id=uid,
            book_id=book_id,
            borrow_date=date.today(),
            due_date=date.today() + timedelta(days=borrow_days),
            status="borrowed",
        )
        book.available_copies -= 1
        book.borrow_count     += 1
        db.session.add(record)
        db.session.commit()
        return jsonify({"message": "Book borrowed successfully", "record": record.to_dict()}), 201

    @app.route("/api/borrow/return/<int:record_id>", methods=["POST"])
    @jwt_required()
    def return_book(record_id):
        uid    = int(get_jwt_identity())
        record = BorrowRecord.query.get_or_404(record_id)

        if record.user_id != uid:
            return jsonify({"error": "Unauthorized"}), 403
        if record.status == "returned":
            return jsonify({"error": "Book already returned"}), 400

        today        = date.today()
        record.return_date = today
        record.status      = "returned"

        if today > record.due_date:
            days_late         = (today - record.due_date).days
            fine_per_day      = float(os.getenv("FINE_PER_DAY", 0.50))
            record.fine_amount = round(days_late * fine_per_day, 2)

        book = Book.query.get(record.book_id)
        if book:
            book.available_copies = min(book.available_copies + 1, book.total_copies)

        db.session.commit()
        return jsonify({"message": "Book returned successfully", "record": record.to_dict()})

    @app.route("/api/borrow/renew/<int:record_id>", methods=["POST"])
    @jwt_required()
    def renew_book(record_id):
        uid    = int(get_jwt_identity())
        record = BorrowRecord.query.get_or_404(record_id)

        if record.user_id != uid:
            return jsonify({"error": "Unauthorized"}), 403
        if record.status != "borrowed":
            return jsonify({"error": "Cannot renew — book not currently borrowed"}), 400
        if record.renewed_count >= 2:
            return jsonify({"error": "Maximum renewal limit (2) reached"}), 400

        borrow_days          = int(os.getenv("MAX_BORROW_DAYS", 14))
        record.due_date      = record.due_date + timedelta(days=borrow_days)
        record.renewed_count += 1
        db.session.commit()
        return jsonify({"message": "Book renewed successfully", "record": record.to_dict()})

    @app.route("/api/borrow/my-books", methods=["GET"])
    @jwt_required()
    def my_books():
        uid     = int(get_jwt_identity())
        records = BorrowRecord.query.filter_by(user_id=uid).order_by(
            BorrowRecord.borrow_date.desc()
        ).all()
        return jsonify([r.to_dict() for r in records])

    # ─────────────────────────────────────────────────────────
    # RESERVATIONS routes
    # ─────────────────────────────────────────────────────────
    @app.route("/api/reserve", methods=["POST"])
    @jwt_required()
    def reserve_book():
        uid  = int(get_jwt_identity())
        data = request.get_json(silent=True) or {}
        book_id = data.get("book_id")
        if not book_id:
            return jsonify({"error": "book_id required"}), 400

        book = Book.query.get_or_404(book_id)

        existing = Reservation.query.filter_by(
            user_id=uid, book_id=book_id, status="pending"
        ).first()
        if existing:
            return jsonify({"error": "You already have a pending reservation for this book"}), 400

        queue_pos = Reservation.query.filter_by(book_id=book_id, status="pending").count() + 1
        expiry    = datetime.utcnow() + timedelta(hours=48)

        reservation = Reservation(
            user_id=uid, book_id=book_id,
            expires_at=expiry, status="pending",
            queue_position=queue_pos,
        )
        db.session.add(reservation)
        db.session.commit()
        return jsonify({
            "message": "Reservation confirmed",
            "reservation": reservation.to_dict(),
            "queue_position": queue_pos,
        }), 201

    @app.route("/api/reserve/cancel/<int:res_id>", methods=["DELETE"])
    @jwt_required()
    def cancel_reservation(res_id):
        uid = int(get_jwt_identity())
        res = Reservation.query.get_or_404(res_id)
        if res.user_id != uid:
            return jsonify({"error": "Unauthorized"}), 403
        res.status = "cancelled"
        db.session.commit()
        return jsonify({"message": "Reservation cancelled"})

    @app.route("/api/reserve/my-reservations", methods=["GET"])
    @jwt_required()
    def my_reservations():
        uid   = int(get_jwt_identity())
        resos = Reservation.query.filter_by(user_id=uid).order_by(
            Reservation.reserved_at.desc()
        ).all()
        return jsonify([r.to_dict() for r in resos])

    # ─────────────────────────────────────────────────────────
    # DASHBOARD stats
    # ─────────────────────────────────────────────────────────
    @app.route("/api/dashboard/stats", methods=["GET"])
    @jwt_required()
    def dashboard_stats():
        uid = int(get_jwt_identity())

        active_borrows  = BorrowRecord.query.filter_by(user_id=uid, status="borrowed").count()
        total_borrowed  = BorrowRecord.query.filter_by(user_id=uid).count()
        total_fines     = db.session.query(
            db.func.sum(BorrowRecord.fine_amount)
        ).filter_by(user_id=uid, fine_paid=False).scalar() or 0.0

        pending_reservations = Reservation.query.filter_by(user_id=uid, status="pending").count()

        # Overdue check
        today    = date.today()
        overdue  = BorrowRecord.query.filter(
            BorrowRecord.user_id == uid,
            BorrowRecord.status == "borrowed",
            BorrowRecord.due_date < today,
        ).count()

        # Library-wide stats (public)
        total_books      = Book.query.count()
        available_books  = Book.query.filter(Book.available_copies > 0).count()

        return jsonify({
            "active_borrows": active_borrows,
            "total_borrowed": total_borrowed,
            "total_fines": round(float(total_fines), 2),
            "pending_reservations": pending_reservations,
            "overdue_books": overdue,
            "library_total_books": total_books,
            "library_available_books": available_books,
        })

    # ─────────────────────────────────────────────────────────
    # CHAT / AI routes
    # ─────────────────────────────────────────────────────────
    @app.route("/api/chat/start", methods=["POST"])
    @jwt_required()
    def start_chat():
        uid     = int(get_jwt_identity())
        token   = str(uuid.uuid4())
        session = ChatSession(user_id=uid, session_token=token)
        db.session.add(session)
        db.session.commit()
        return jsonify({"session_token": token, "session_id": session.id})

    @app.route("/api/chat/message", methods=["POST"])
    @jwt_required()
    def chat_message():
        uid  = int(get_jwt_identity())
        user = User.query.get_or_404(uid)
        data = request.get_json(silent=True) or {}

        message       = data.get("message", "").strip()
        session_token = data.get("session_token", "")

        if not message:
            return jsonify({"error": "Message cannot be empty"}), 400

        # Get or create chat session
        session = ChatSession.query.filter_by(session_token=session_token, user_id=uid).first()
        if not session:
            session = ChatSession(user_id=uid, session_token=session_token or str(uuid.uuid4()))
            db.session.add(session)

        # Build library context from search results
        library_context = _build_library_context(message, user)

        # Get conversation history
        history = session.get_messages()

        # Call the AI agent
        agent    = get_agent()
        response = agent.chat(
            user_message=message,
            history=history,
            user_profile=user.to_dict(),
            library_context=library_context,
        )

        # Persist messages
        session.add_message("user", message)
        session.add_message("assistant", response)
        db.session.commit()

        return jsonify({
            "response": response,
            "session_token": session.session_token,
        })

    @app.route("/api/chat/history", methods=["GET"])
    @jwt_required()
    def chat_history():
        uid           = int(get_jwt_identity())
        session_token = request.args.get("session_token", "")
        session       = ChatSession.query.filter_by(
            session_token=session_token, user_id=uid
        ).first()
        if not session:
            return jsonify({"messages": []})
        return jsonify({"messages": session.get_messages()})

    @app.route("/api/chat/clear", methods=["DELETE"])
    @jwt_required()
    def clear_chat():
        uid           = int(get_jwt_identity())
        session_token = request.args.get("session_token", "")
        session       = ChatSession.query.filter_by(
            session_token=session_token, user_id=uid
        ).first()
        if session:
            session.messages = "[]"
            db.session.commit()
        return jsonify({"message": "Chat cleared"})

    # ─────────────────────────────────────────────────────────
    # HEALTH check
    # ─────────────────────────────────────────────────────────
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "library": os.getenv("LIBRARY_NAME", "SmartLib AI"),
            "version": "1.0.0",
        })

    # ─────────────────────────────────────────────────────────
    # Helper: build library context for AI prompt
    # ─────────────────────────────────────────────────────────
    def _build_library_context(message: str, user) -> str:
        msg_lower = message.lower()
        context_parts = []

        # Smart keyword extraction and search
        search_terms = []
        keywords = ["algorithms", "python", "database", "network", "ai", "machine learning",
                    "data", "electronics", "physics", "mathematics", "management", "accounting",
                    "programming", "software", "signal", "circuit", "calculus", "statistics"]

        for kw in keywords:
            if kw in msg_lower:
                search_terms.append(kw)

        # Also use user department
        if user.department and not search_terms:
            search_terms.append(user.department.split("&")[0].strip().lower())

        # Search relevant books
        if search_terms:
            for term in search_terms[:2]:
                pattern = f"%{term}%"
                books = Book.query.filter(
                    db.or_(
                        Book.title.ilike(pattern),
                        Book.subject.ilike(pattern),
                        Book.tags.ilike(pattern),
                        Book.department.ilike(pattern),
                    )
                ).order_by(Book.rating.desc()).limit(5).all()

                if books:
                    lines = [f"Books matching '{term}' in library:"]
                    for b in books:
                        avail = (f"{b.available_copies} copies available"
                                 if b.available_copies > 0 else "Not available (can reserve)")
                        lines.append(
                            f"  - \"{b.title}\" by {b.author} | "
                            f"Subject: {b.subject} | {avail} | Location: {b.location}"
                        )
                    context_parts.append("\n".join(lines))

        # Add currently borrowed books
        active = BorrowRecord.query.filter_by(user_id=user.id, status="borrowed").all()
        if active:
            borrowed_titles = [Book.query.get(r.book_id).title for r in active
                               if Book.query.get(r.book_id)]
            context_parts.append(
                f"Student currently has borrowed: {', '.join(borrowed_titles)}"
            )

        return "\n\n".join(context_parts)

    return app


# ─────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────
app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
