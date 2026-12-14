# AI-assisted (Copilot), checked by me.
import os
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, g, jsonify, request

import loans

app = Flask(__name__)
DB_PATH = os.environ.get("LIBRARY_DB", "library.db")
ALLOWED_CATEGORIES = {"Tamil", "Fiction", "Biography", "Science"}

BOOK_COLUMNS = "b.id, b.title, b.author, b.category, b.copies"
BOOK_AVAILABILITY = "b.copies - COUNT(l.id) AS available"
BOOK_JOINS = """
FROM books AS b
LEFT JOIN loans AS l
    ON l.book_id = b.id
   AND l.returned_on IS NULL
"""
BOOK_GROUPING = """
GROUP BY b.id, b.title, b.author, b.category, b.copies
"""


def get_db():
    """Return the request's SQLite connection with foreign keys enabled."""
    if "db" not in g:
        db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        g.db = db
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    """Close the request's database connection, if one was opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the tables and load the supplied sample data."""
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("PRAGMA foreign_keys = ON")
        base_dir = Path(__file__).resolve().parent
        db.executescript((base_dir / "schema.sql").read_text(encoding="utf-8"))
        db.executescript((base_dir / "seed.sql").read_text(encoding="utf-8"))
    finally:
        db.close()


@app.before_request
def require_api_key():
    if request.method not in {"POST", "PUT", "DELETE"}:
        return None

    if request.routing_exception is not None:
        return None

    expected_key = os.environ.get("LIBRARY_API_KEY", "kalvi-dev-key")
    if request.headers.get("X-API-Key") != expected_key:
        return jsonify({"error": "Invalid or missing API key"}), 401
    return None


@app.errorhandler(404)
def handle_not_found(_error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def handle_method_not_allowed(_error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def handle_internal_server_error(_error):
    return jsonify({"error": "Internal server error"}), 500


def _validated_book_payload():
    if not request.is_json:
        return None, (jsonify({"error": "Request body must be JSON"}), 400)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "Request body must be JSON"}), 400)

    errors = {}
    for field in ("title", "author"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors[field] = "Must be non-empty text"
        elif len(value) > 200:
            errors[field] = "Must be at most 200 characters"

    category = data.get("category")
    if not isinstance(category, str) or category not in ALLOWED_CATEGORIES:
        errors["category"] = "Must be Tamil, Fiction, Biography, or Science"

    copies = data.get("copies")
    if type(copies) is not int or not 0 <= copies <= 50:
        errors["copies"] = "Must be an integer from 0 to 50"

    if errors:
        return None, (
            jsonify({"error": "Validation failed", "details": errors}),
            400,
        )
    return data, None


def _request_json_object(allow_empty=False):
    if allow_empty and not request.get_data(cache=True):
        return {}, None
    if not request.is_json:
        return None, (jsonify({"error": "Request body must be JSON"}), 400)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "Request body must be JSON"}), 400)
    return data, None


def _parse_iso_date(value):
    if not isinstance(value, str):
        return None
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed_date if parsed_date.isoformat() == value else None


def _loan_by_id(db, loan_id):
    row = db.execute(
        """
        SELECT id, book_id, member_id, borrowed_on, due_on, returned_on, fine
        FROM loans
        WHERE id = ?
        """,
        (loan_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def _book_select():
    return f"SELECT {BOOK_COLUMNS}, {BOOK_AVAILABILITY} {BOOK_JOINS}"


def _book_by_id(db, book_id):
    query = (
        f"{_book_select()} "
        f"{BOOK_GROUPING} "
        "HAVING b.id = ?"
    )
    row = db.execute(query, (book_id,)).fetchone()
    return dict(row) if row is not None else None


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/books")
def list_books():
    conditions = []
    parameters = []

    category = request.args.get("category")
    if category is not None:
        conditions.append("b.category = ? COLLATE NOCASE")
        parameters.append(category)

    search = request.args.get("search")
    if search is not None:
        conditions.append("b.title LIKE ? COLLATE NOCASE")
        parameters.append(f"%{search}%")

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = (
        f"{_book_select()} "
        f"{where_clause} "
        f"{BOOK_GROUPING} "
        "ORDER BY b.id"
    )
    books = [dict(row) for row in get_db().execute(query, parameters).fetchall()]
    return jsonify({"count": len(books), "books": books})


@app.get("/books/<int:book_id>")
def get_book(book_id):
    book = _book_by_id(get_db(), book_id)
    if book is None:
        return jsonify({"error": "Book not found"}), 404
    return jsonify(book)


@app.post("/books")
def create_book():
    data, error_response = _validated_book_payload()
    if error_response is not None:
        return error_response

    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO books (title, author, category, copies)
        VALUES (?, ?, ?, ?)
        """,
        (data["title"], data["author"], data["category"], data["copies"]),
    )
    db.commit()
    return jsonify(_book_by_id(db, cursor.lastrowid)), 201


@app.put("/books/<int:book_id>")
def update_book(book_id):
    db = get_db()
    if db.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
        return jsonify({"error": "Book not found"}), 404

    data, error_response = _validated_book_payload()
    if error_response is not None:
        return error_response

    db.execute(
        """
        UPDATE books
        SET title = ?, author = ?, category = ?, copies = ?
        WHERE id = ?
        """,
        (data["title"], data["author"], data["category"], data["copies"], book_id),
    )
    db.commit()
    return jsonify(_book_by_id(db, book_id))


@app.delete("/books/<int:book_id>")
def delete_book(book_id):
    db = get_db()
    if db.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone() is None:
        return jsonify({"error": "Book not found"}), 404

    has_loans = db.execute(
        "SELECT 1 FROM loans WHERE book_id = ? LIMIT 1", (book_id,)
    ).fetchone()
    if has_loans is not None:
        return jsonify(
            {"error": "Book cannot be deleted because it has loans"}
        ), 409

    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    return "", 204


@app.post("/loans")
def create_loan():
    data, error_response = _request_json_object()
    if error_response is not None:
        return error_response

    book_id = data.get("book_id")
    member_id = data.get("member_id")
    if (
        type(book_id) is not int
        or book_id <= 0
        or type(member_id) is not int
        or member_id <= 0
    ):
        return (
            jsonify({"error": "book_id and member_id must be positive integers"}),
            400,
        )

    borrowed_on = data.get("borrowed_on", date.today().isoformat())
    borrowed_date = _parse_iso_date(borrowed_on)
    if borrowed_date is None:
        return jsonify({"error": "borrowed_on must be YYYY-MM-DD"}), 400

    db = get_db()
    member = db.execute(
        "SELECT id FROM members WHERE id = ?", (member_id,)
    ).fetchone()
    if member is None:
        return jsonify({"error": "Member not found"}), 404

    book = _book_by_id(db, book_id)
    if book is None:
        return jsonify({"error": "Book not found"}), 404
    if book["available"] <= 0:
        return jsonify({"error": "No copies available"}), 409

    active_loans = db.execute(
        """
        SELECT COUNT(*)
        FROM loans
        WHERE member_id = ? AND returned_on IS NULL
        """,
        (member_id,),
    ).fetchone()[0]
    if not loans.can_borrow(active_loans):
        return jsonify({"error": "Member already has 3 books on loan"}), 409

    cursor = db.execute(
        """
        INSERT INTO loans (book_id, member_id, borrowed_on, due_on)
        VALUES (?, ?, ?, ?)
        """,
        (book_id, member_id, borrowed_date.isoformat(), loans.due_date(borrowed_on)),
    )
    db.commit()
    return jsonify(_loan_by_id(db, cursor.lastrowid)), 201


@app.post("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    data, error_response = _request_json_object(allow_empty=True)
    if error_response is not None:
        return error_response

    returned_on = data.get("returned_on", date.today().isoformat())
    returned_date = _parse_iso_date(returned_on)
    if returned_date is None:
        return jsonify({"error": "returned_on must be YYYY-MM-DD"}), 400

    db = get_db()
    loan = _loan_by_id(db, loan_id)
    if loan is None:
        return jsonify({"error": "Loan not found"}), 404
    if loan["returned_on"] is not None:
        return jsonify({"error": "Loan already returned"}), 409

    fine = loans.calculate_fine(loan["due_on"], returned_date.isoformat())
    db.execute(
        "UPDATE loans SET returned_on = ?, fine = ? WHERE id = ?",
        (returned_date.isoformat(), fine, loan_id),
    )
    db.commit()
    return jsonify(_loan_by_id(db, loan_id))


@app.get("/members/<int:member_id>/summary")
def get_member_summary(member_id):
    today_value = request.args.get("today", date.today().isoformat())
    today = _parse_iso_date(today_value)
    if today is None:
        return jsonify({"error": "today must be YYYY-MM-DD"}), 400

    db = get_db()
    member = db.execute(
        "SELECT id, name FROM members WHERE id = ?", (member_id,)
    ).fetchone()
    if member is None:
        return jsonify({"error": "Member not found"}), 404

    member_loans = [
        dict(row)
        for row in db.execute(
            """
            SELECT due_on, returned_on, fine
            FROM loans
            WHERE member_id = ?
            """,
            (member_id,),
        ).fetchall()
    ]
    summary = loans.member_summary(member_loans, today.isoformat())
    return jsonify(
        {"member_id": member["id"], "name": member["name"], **summary}
    )


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
