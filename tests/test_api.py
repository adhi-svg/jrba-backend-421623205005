# AI-assisted (Copilot), checked by me.
from datetime import date

import pytest

import app as library_app
import loans


KEY = {"X-API-Key": "kalvi-dev-key"}
BOOK = {
    "title": "Kurinji Malar",
    "author": "Na. Parthasarathy",
    "category": "Tamil",
    "copies": 2,
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test_library.db"
    monkeypatch.setattr(library_app, "DB_PATH", str(database_path))
    library_app.init_db()
    return library_app.app.test_client()


def test_task_2_database_configuration(client):
    assert library_app.DB_PATH.endswith("test_library.db")
    assert library_app.app.debug is False
    with library_app.app.app_context():
        db = library_app.get_db()
        assert db.row_factory is library_app.sqlite3.Row
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_list_books_and_filters(client):
    assert client.get("/books").get_json()["count"] == 10
    assert client.get("/books?category=tamil").get_json()["count"] == 3
    search_response = client.get("/books?search=the")
    assert search_response.get_json()["count"] == 3
    assert client.get("/books?category=science&search=THE").get_json() == {
        "count": 1,
        "books": [
            {
                "id": 9,
                "title": "The Selfish Gene",
                "author": "Richard Dawkins",
                "category": "Science",
                "copies": 1,
                "available": 1,
            }
        ],
    }


def test_book_availability_and_missing_book(client):
    assert client.get("/books/1").get_json()["available"] == 1
    assert client.get("/books/7").get_json()["available"] == 0
    response = client.get("/books/99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Book not found"}


def test_create_update_and_delete_book(client):
    response = client.post("/books", json=BOOK, headers=KEY)
    assert response.status_code == 201
    created = response.get_json()
    assert created["id"] == 11
    assert created["available"] == 2

    updated = dict(BOOK, copies=4)
    response = client.put("/books/11", json=updated, headers=KEY)
    assert response.status_code == 200
    assert response.get_json()["copies"] == 4
    assert response.get_json()["available"] == 4

    response = client.delete("/books/11", headers=KEY)
    assert response.status_code == 204
    assert response.data == b""
    assert client.get("/books/11").status_code == 404


def test_cannot_delete_book_with_loans(client):
    response = client.delete("/books/1", headers=KEY)
    assert response.status_code == 409
    assert response.get_json() == {
        "error": "Book cannot be deleted because it has loans"
    }


def test_write_without_api_key_is_rejected(client):
    response = client.post("/books", json=BOOK)
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid or missing API key"}


def test_put_and_delete_require_api_key(client):
    assert client.put("/books/1", json=BOOK).status_code == 401
    response = client.delete("/books/2")
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid or missing API key"}


def test_write_requires_configured_api_key(client, monkeypatch):
    monkeypatch.setenv("LIBRARY_API_KEY", "assessment-key")
    assert client.get("/books").status_code == 200
    assert client.post("/books", json=BOOK, headers=KEY).status_code == 401
    response = client.post(
        "/books", json=BOOK, headers={"X-API-Key": "assessment-key"}
    )
    assert response.status_code == 201


def test_validation_reports_all_invalid_fields(client):
    response = client.post(
        "/books",
        json={"title": "", "author": "Kalki", "category": "Comics", "copies": -2},
        headers=KEY,
    )
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Validation failed"
    assert set(body["details"]) == {"title", "category", "copies"}


@pytest.mark.parametrize("value", ["5", True, False, -1, 51, 2.5, None])
def test_copies_must_be_an_integer_from_zero_to_fifty(client, value):
    response = client.post("/books", json=dict(BOOK, copies=value), headers=KEY)
    assert response.status_code == 400
    assert "copies" in response.get_json()["details"]


def test_validation_rejects_bad_strings_and_categories(client):
    too_long = "x" * 201
    response = client.post(
        "/books",
        json=dict(BOOK, title=too_long, author="  ", category="tamil"),
        headers=KEY,
    )
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"title", "author", "category"}


@pytest.mark.parametrize("copies", [0, 50])
def test_copies_inclusive_bounds_are_accepted(client, copies):
    response = client.post(
        "/books", json=dict(BOOK, copies=copies), headers=KEY
    )
    assert response.status_code == 201
    assert response.get_json()["copies"] == copies


def test_title_and_author_accept_two_hundred_characters(client):
    boundary_book = dict(BOOK, title="t" * 200, author="a" * 200)
    response = client.post("/books", json=boundary_book, headers=KEY)
    assert response.status_code == 201


def test_put_validates_all_fields(client):
    response = client.put(
        "/books/1",
        json={"title": "", "author": "", "category": "Comics", "copies": "5"},
        headers=KEY,
    )
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {
        "title", "author", "category", "copies"
    }


def test_non_json_write_body_is_rejected(client):
    response = client.post(
        "/books",
        data="hello",
        content_type="text/plain",
        headers=KEY,
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be JSON"}


def test_unknown_url_returns_json_404(client):
    response = client.get("/nothing")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}
    assert response.content_type.startswith("application/json")


def test_wrong_method_returns_json_405(client):
    response = client.delete("/books")
    assert response.status_code == 405
    assert response.get_json() == {"error": "Method not allowed"}
    assert response.content_type.startswith("application/json")


def test_internal_error_returns_generic_json(client, monkeypatch):
    def fail():
        raise RuntimeError("do not expose this detail")

    monkeypatch.setitem(library_app.app.view_functions, "health", fail)
    response = client.get("/health")
    assert response.status_code == 500
    assert response.get_json() == {"error": "Internal server error"}
    assert b"do not expose this detail" not in response.data
    assert b"Traceback" not in response.data


def test_search_filter_does_not_allow_sql_injection(client):
    response = client.get("/books?search=%27%20OR%20%271%27%3D%271")
    assert response.status_code == 200
    assert response.get_json()["count"] == 0


def test_due_date_is_fourteen_days_after_borrowing():
    assert loans.due_date("2026-12-06") == "2026-12-20"


def test_days_late_counts_only_days_after_due_date():
    assert loans.days_late("2026-11-03", "2026-11-08") == 5
    assert loans.days_late("2026-11-15", "2026-11-14") == 0
    assert loans.days_late("2026-11-15", "2026-11-15") == 0


def test_fine_is_capped_at_maximum():
    assert loans.calculate_fine("2026-10-01", "2026-11-25") == 100


def test_cannot_borrow_at_active_loan_limit():
    assert loans.can_borrow(2) is True
    assert loans.can_borrow(3) is False


def test_is_overdue_compares_dates_and_excludes_returned_loans():
    assert loans.is_overdue("2026-11-24", None, "2026-12-06") is True
    assert loans.is_overdue("2026-12-06", None, "2026-12-06") is False
    assert loans.is_overdue("2026-11-24", "2026-11-23", "2026-12-06") is False


def test_member_summary_counts_active_overdue_and_fines():
    member_loans = [
        {"due_on": "2026-11-24", "returned_on": None, "fine": 0},
        {"due_on": "2026-11-03", "returned_on": "2026-11-08", "fine": 10},
    ]
    assert loans.member_summary(member_loans, "2026-12-06") == {
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 10,
    }


def test_borrow_rejects_book_with_no_available_copies(client):
    response = client.post(
        "/loans",
        json={"book_id": 7, "member_id": 4, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert response.status_code == 409
    assert response.get_json() == {"error": "No copies available"}


def test_borrow_creates_loan_with_due_date(client):
    response = client.post(
        "/loans",
        json={"book_id": 6, "member_id": 4, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert response.status_code == 201
    assert response.get_json() == {
        "id": 9,
        "book_id": 6,
        "member_id": 4,
        "borrowed_on": "2026-12-06",
        "due_on": "2026-12-20",
        "returned_on": None,
        "fine": 0,
    }


def test_borrow_defaults_borrowed_date_to_today(client):
    response = client.post(
        "/loans", json={"book_id": 6, "member_id": 4}, headers=KEY
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["borrowed_on"] == date.today().isoformat()
    assert body["due_on"] == loans.due_date(body["borrowed_on"])


def test_return_saves_date_and_fine_and_rejects_second_return(client):
    response = client.post(
        "/loans/5/return", json={"returned_on": "2026-12-06"}, headers=KEY
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["returned_on"] == "2026-12-06"
    assert body["fine"] == 34

    response = client.post(
        "/loans/5/return", json={"returned_on": "2026-12-06"}, headers=KEY
    )
    assert response.status_code == 409
    assert response.get_json() == {"error": "Loan already returned"}


def test_return_defaults_returned_date_to_today(client):
    response = client.post("/loans/2/return", headers=KEY)
    assert response.status_code == 200
    body = response.get_json()
    assert body["returned_on"] == date.today().isoformat()
    assert body["fine"] == loans.calculate_fine(
        body["due_on"], date.today().isoformat()
    )


def test_member_summary_matches_seed_data(client):
    response = client.get("/members/2/summary?today=2026-12-06")
    assert response.status_code == 200
    assert response.get_json() == {
        "member_id": 2,
        "name": "Divya R",
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 10,
    }


def test_member_cannot_borrow_more_than_three_active_loans(client):
    first = client.post(
        "/loans",
        json={"book_id": 3, "member_id": 1, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    second = client.post(
        "/loans",
        json={"book_id": 5, "member_id": 1, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    third = client.post(
        "/loans",
        json={"book_id": 9, "member_id": 1, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 409
    assert third.get_json() == {"error": "Member already has 3 books on loan"}


def test_loan_endpoints_handle_missing_resources_and_require_api_key(client):
    missing_member = client.post(
        "/loans",
        json={"book_id": 1, "member_id": 99, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert missing_member.status_code == 404
    assert missing_member.get_json() == {"error": "Member not found"}

    missing_book = client.post(
        "/loans",
        json={"book_id": 99, "member_id": 1, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert missing_book.status_code == 404
    assert missing_book.get_json() == {"error": "Book not found"}

    missing_loan = client.post("/loans/99/return", headers=KEY)
    assert missing_loan.status_code == 404
    assert missing_loan.get_json() == {"error": "Loan not found"}

    missing_member_summary = client.get("/members/99/summary")
    assert missing_member_summary.status_code == 404
    assert missing_member_summary.get_json() == {"error": "Member not found"}
    assert client.post(
        "/loans", json={"book_id": 6, "member_id": 4}
    ).status_code == 401
