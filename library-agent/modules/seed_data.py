"""
seed_data.py — Populate the database with sample library data.
Run once at startup when the database is empty.
"""

import json
from datetime import date, timedelta
from modules.database import db, Book, User, BorrowRecord
from modules.auth import hash_password


SAMPLE_BOOKS = [
    # ── Computer Science ────────────────────────────────────────
    {
        "title": "Introduction to Algorithms",
        "author": "Thomas H. Cormen, Charles E. Leiserson",
        "isbn": "978-0262046305",
        "publisher": "MIT Press",
        "year": 2022, "edition": "4th",
        "category": "textbook", "subject": "Algorithms & Data Structures",
        "department": "Computer Science & Engineering",
        "description": "The bible of algorithms — comprehensive coverage of algorithms with rigorous mathematical analysis.",
        "total_copies": 5, "available_copies": 3,
        "location": "Rack A1-01", "rating": 4.9, "borrow_count": 120,
        "tags": json.dumps(["algorithms", "data structures", "computer science", "programming"]),
    },
    {
        "title": "Clean Code: A Handbook of Agile Software Craftsmanship",
        "author": "Robert C. Martin",
        "isbn": "978-0132350884",
        "publisher": "Prentice Hall",
        "year": 2008, "edition": "1st",
        "category": "reference", "subject": "Software Engineering",
        "department": "Computer Science & Engineering",
        "description": "A guide to writing readable, maintainable, and professional code.",
        "total_copies": 4, "available_copies": 2,
        "location": "Rack A1-04", "rating": 4.8, "borrow_count": 95,
        "tags": json.dumps(["software engineering", "clean code", "programming", "agile"]),
    },
    {
        "title": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell, Peter Norvig",
        "isbn": "978-0134610993",
        "publisher": "Pearson",
        "year": 2020, "edition": "4th",
        "category": "textbook", "subject": "Artificial Intelligence",
        "department": "Computer Science & Engineering",
        "description": "The leading textbook on AI — covers search, logic, learning, and perception.",
        "total_copies": 6, "available_copies": 4,
        "location": "Rack A2-01", "rating": 4.9, "borrow_count": 145,
        "tags": json.dumps(["artificial intelligence", "machine learning", "AI", "computer science"]),
    },
    {
        "title": "Database System Concepts",
        "author": "Abraham Silberschatz, Henry F. Korth",
        "isbn": "978-1260515046",
        "publisher": "McGraw-Hill",
        "year": 2019, "edition": "7th",
        "category": "textbook", "subject": "Database Management Systems",
        "department": "Computer Science & Engineering",
        "description": "Comprehensive introduction to DBMS concepts, SQL, and transaction management.",
        "total_copies": 5, "available_copies": 1,
        "location": "Rack A1-08", "rating": 4.7, "borrow_count": 110,
        "tags": json.dumps(["database", "SQL", "DBMS", "computer science"]),
    },
    {
        "title": "Computer Networks",
        "author": "Andrew S. Tanenbaum, David J. Wetherall",
        "isbn": "978-0132126953",
        "publisher": "Pearson",
        "year": 2010, "edition": "5th",
        "category": "textbook", "subject": "Computer Networks",
        "department": "Computer Science & Engineering",
        "description": "A detailed look at how networks are built, managed, and secured.",
        "total_copies": 4, "available_copies": 0,
        "location": "Rack A2-03", "rating": 4.7, "borrow_count": 88,
        "tags": json.dumps(["networking", "TCP/IP", "protocols", "computer science"]),
    },
    {
        "title": "Deep Learning",
        "author": "Ian Goodfellow, Yoshua Bengio, Aaron Courville",
        "isbn": "978-0262035613",
        "publisher": "MIT Press",
        "year": 2016, "edition": "1st",
        "category": "reference", "subject": "Deep Learning",
        "department": "Data Science & Artificial Intelligence",
        "description": "The definitive textbook on deep learning and neural networks.",
        "total_copies": 3, "available_copies": 2,
        "location": "Rack B1-01", "rating": 4.9, "borrow_count": 102,
        "tags": json.dumps(["deep learning", "neural networks", "AI", "machine learning"]),
        "is_ebook": True, "ebook_url": "https://www.deeplearningbook.org",
    },
    # ── Electronics & Communication ──────────────────────────────
    {
        "title": "Electronic Devices and Circuit Theory",
        "author": "Robert L. Boylestad, Louis Nashelsky",
        "isbn": "978-0132622264",
        "publisher": "Pearson",
        "year": 2012, "edition": "11th",
        "category": "textbook", "subject": "Electronic Devices",
        "department": "Electronics & Communication Engineering",
        "description": "Comprehensive coverage of electronic devices from basic to advanced circuits.",
        "total_copies": 6, "available_copies": 4,
        "location": "Rack C1-01", "rating": 4.6, "borrow_count": 85,
        "tags": json.dumps(["electronics", "circuits", "devices", "ECE"]),
    },
    {
        "title": "Signals and Systems",
        "author": "Alan V. Oppenheim, Alan S. Willsky",
        "isbn": "978-0138147570",
        "publisher": "Pearson",
        "year": 1996, "edition": "2nd",
        "category": "textbook", "subject": "Signals and Systems",
        "department": "Electronics & Communication Engineering",
        "description": "Fundamental treatment of signals, Fourier analysis, and system analysis.",
        "total_copies": 4, "available_copies": 2,
        "location": "Rack C1-03", "rating": 4.8, "borrow_count": 76,
        "tags": json.dumps(["signals", "systems", "Fourier", "ECE", "DSP"]),
    },
    # ── Mathematics ─────────────────────────────────────────────
    {
        "title": "Higher Engineering Mathematics",
        "author": "B.S. Grewal",
        "isbn": "978-8174091955",
        "publisher": "Khanna Publishers",
        "year": 2020, "edition": "44th",
        "category": "textbook", "subject": "Engineering Mathematics",
        "department": "Mathematics & Statistics",
        "description": "A comprehensive reference for engineering mathematics covering calculus, algebra, and statistics.",
        "total_copies": 10, "available_copies": 7,
        "location": "Rack D1-01", "rating": 4.7, "borrow_count": 200,
        "tags": json.dumps(["mathematics", "calculus", "algebra", "statistics", "engineering"]),
    },
    {
        "title": "Introduction to Probability and Statistics",
        "author": "William Mendenhall",
        "isbn": "978-1337554428",
        "publisher": "Cengage Learning",
        "year": 2019, "edition": "14th",
        "category": "textbook", "subject": "Probability & Statistics",
        "department": "Mathematics & Statistics",
        "description": "Clear introduction to probability theory and statistical inference.",
        "total_copies": 5, "available_copies": 3,
        "location": "Rack D1-04", "rating": 4.5, "borrow_count": 68,
        "tags": json.dumps(["probability", "statistics", "data analysis", "mathematics"]),
    },
    # ── Business & Management ────────────────────────────────────
    {
        "title": "Principles of Management",
        "author": "Harold Koontz, Heinz Weihrich",
        "isbn": "978-0070681880",
        "publisher": "McGraw-Hill",
        "year": 2015, "edition": "12th",
        "category": "textbook", "subject": "Management",
        "department": "Business Administration & Management",
        "description": "Foundational management principles for business students.",
        "total_copies": 7, "available_copies": 5,
        "location": "Rack E1-01", "rating": 4.4, "borrow_count": 90,
        "tags": json.dumps(["management", "business", "MBA", "leadership"]),
    },
    {
        "title": "Financial Accounting",
        "author": "Carl S. Warren, James M. Reeve",
        "isbn": "978-1337272094",
        "publisher": "Cengage",
        "year": 2018, "edition": "15th",
        "category": "textbook", "subject": "Accounting",
        "department": "Business Administration & Management",
        "description": "Introduction to financial accounting concepts, reporting, and analysis.",
        "total_copies": 5, "available_copies": 4,
        "location": "Rack E1-05", "rating": 4.3, "borrow_count": 60,
        "tags": json.dumps(["accounting", "finance", "business", "balance sheet"]),
    },
    # ── Physics ──────────────────────────────────────────────────
    {
        "title": "University Physics",
        "author": "Hugh D. Young, Roger A. Freedman",
        "isbn": "978-0321696861",
        "publisher": "Pearson",
        "year": 2019, "edition": "15th",
        "category": "textbook", "subject": "Physics",
        "department": "Physics & Chemistry",
        "description": "The gold standard physics textbook used in universities worldwide.",
        "total_copies": 8, "available_copies": 6,
        "location": "Rack F1-01", "rating": 4.8, "borrow_count": 175,
        "tags": json.dumps(["physics", "mechanics", "electromagnetism", "thermodynamics"]),
    },
    # ── Data Science ─────────────────────────────────────────────
    {
        "title": "Python for Data Analysis",
        "author": "Wes McKinney",
        "isbn": "978-1098104030",
        "publisher": "O'Reilly Media",
        "year": 2022, "edition": "3rd",
        "category": "reference", "subject": "Data Science",
        "department": "Data Science & Artificial Intelligence",
        "description": "Practical data wrangling with pandas, NumPy, and Jupyter from the creator of pandas.",
        "total_copies": 4, "available_copies": 3,
        "location": "Rack B1-05", "rating": 4.8, "borrow_count": 115,
        "tags": json.dumps(["python", "data science", "pandas", "NumPy", "data analysis"]),
        "is_ebook": True, "ebook_url": "https://wesmckinney.com/book/",
    },
    {
        "title": "The Elements of Statistical Learning",
        "author": "Trevor Hastie, Robert Tibshirani, Jerome Friedman",
        "isbn": "978-0387848570",
        "publisher": "Springer",
        "year": 2009, "edition": "2nd",
        "category": "reference", "subject": "Machine Learning",
        "department": "Data Science & Artificial Intelligence",
        "description": "A rigorous treatment of statistical machine learning methods.",
        "total_copies": 2, "available_copies": 1,
        "location": "Rack B2-02", "rating": 4.9, "borrow_count": 55,
        "tags": json.dumps(["machine learning", "statistics", "regression", "classification"]),
        "is_ebook": True, "ebook_url": "https://hastie.su.domains/ElemStatLearn/",
    },
]

SAMPLE_USERS = [
    {
        "student_id": "STU001", "name": "Alice Johnson",
        "email": "alice@university.edu", "password": "password123",
        "department": "Computer Science & Engineering",
        "semester": 5, "course": "B.Tech CSE",
        "interests": json.dumps(["algorithms", "AI", "web development"]),
        "role": "student",
    },
    {
        "student_id": "STU002", "name": "Bob Williams",
        "email": "bob@university.edu", "password": "password123",
        "department": "Data Science & Artificial Intelligence",
        "semester": 3, "course": "B.Tech AI&DS",
        "interests": json.dumps(["machine learning", "python", "deep learning"]),
        "role": "student",
    },
    {
        "student_id": "LIB001", "name": "Dr. Sarah Chen",
        "email": "librarian@university.edu", "password": "librarian123",
        "department": "Library", "semester": 0, "course": "Staff",
        "interests": json.dumps([]),
        "role": "librarian",
    },
]


def seed_database(app):
    """Populate the database with sample data if empty."""
    with app.app_context():
        if Book.query.count() == 0:
            for bdata in SAMPLE_BOOKS:
                book = Book(
                    title=bdata["title"],
                    author=bdata["author"],
                    isbn=bdata.get("isbn"),
                    publisher=bdata.get("publisher"),
                    year=bdata.get("year"),
                    edition=bdata.get("edition"),
                    category=bdata.get("category", "textbook"),
                    subject=bdata.get("subject"),
                    department=bdata.get("department"),
                    description=bdata.get("description"),
                    total_copies=bdata.get("total_copies", 1),
                    available_copies=bdata.get("available_copies", 1),
                    location=bdata.get("location"),
                    rating=bdata.get("rating", 0.0),
                    borrow_count=bdata.get("borrow_count", 0),
                    tags=bdata.get("tags", "[]"),
                    is_ebook=bdata.get("is_ebook", False),
                    ebook_url=bdata.get("ebook_url"),
                )
                db.session.add(book)
            db.session.commit()
            print(f"[SEED] Added {len(SAMPLE_BOOKS)} books.")

        if User.query.count() == 0:
            for udata in SAMPLE_USERS:
                user = User(
                    student_id=udata["student_id"],
                    name=udata["name"],
                    email=udata["email"],
                    password_hash=hash_password(udata["password"]),
                    department=udata["department"],
                    semester=udata["semester"],
                    course=udata["course"],
                    interests=udata["interests"],
                    role=udata["role"],
                )
                db.session.add(user)
            db.session.commit()
            print(f"[SEED] Added {len(SAMPLE_USERS)} users.")

            # Add a sample borrow record for Alice
            alice = User.query.filter_by(student_id="STU001").first()
            book1 = Book.query.filter_by(isbn="978-0262046305").first()
            if alice and book1:
                record = BorrowRecord(
                    user_id=alice.id, book_id=book1.id,
                    borrow_date=date.today() - timedelta(days=5),
                    due_date=date.today() + timedelta(days=9),
                    status="borrowed",
                )
                db.session.add(record)
                db.session.commit()
                print("[SEED] Added sample borrow record.")
