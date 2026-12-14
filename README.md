# Kalvi Reading Room API

A small REST API for Kalvi Reading Room, a fictional community library in Madurai. It uses Flask and Python's built-in `sqlite3` module to manage books, members, and loans. Loan rules include a 14-day period, a ₹2-per-day late fine capped at ₹100, and a maximum of three active loans per member.

## Requirements

- Python 3.10 or newer
- pip

## Setup and run

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

The API starts at `http://127.0.0.1:5000` with debug mode disabled. On the first run, it creates the database at the path in `LIBRARY_DB` (default: `library.db`) and initializes it using `schema.sql` followed by `seed.sql`. SQLite foreign-key enforcement is enabled for application connections.

To use a different database, set `LIBRARY_DB` before starting the app:

```powershell
$env:LIBRARY_DB = "custom-library.db"
python app.py
```

## API key

GET endpoints are public. POST, PUT, and DELETE endpoints require the `X-API-Key` header. The expected key comes from `LIBRARY_API_KEY`; when that environment variable is unset, the development default is `kalvi-dev-key`.

For example, set a custom key in PowerShell before starting the app:

```powershell
$env:LIBRARY_API_KEY = "your-local-development-key"
python app.py
```

Send that same value in the `X-API-Key` header from Postman. Do not use a development key as a production secret.

## Endpoints

| Method | Path | Description | Success |
|---|---|---|---:|
| GET | `/health` | Check API health. | 200 |
| GET | `/books` | List books by ID; optional `category` and title `search` filters can be combined. Each book includes `available`. | 200 |
| GET | `/books/<id>` | Get one book and its available-copy count. | 200 |
| POST | `/books` | Create a book; requires the API key and a valid JSON body. | 201 |
| PUT | `/books/<id>` | Replace a book's title, author, category, and copies; requires the API key. | 200 |
| DELETE | `/books/<id>` | Delete a book with no loan records; requires the API key. | 204 |
| POST | `/loans` | Borrow an available book for a member; `borrowed_on` defaults to today. Requires the API key. | 201 |
| POST | `/loans/<id>/return` | Return an active loan and save its fine; `returned_on` defaults to today. Requires the API key. | 200 |
| GET | `/members/<id>/summary` | Get a member's active-loan count, overdue-loan count, and total fine; optional `today` defaults to today. | 200 |

### Book list filters

Filters are case-insensitive. `category` matches a full category name, while `search` matches part of a book title. For example:

```text
GET http://127.0.0.1:5000/books?category=science&search=THE
```

The seeded database returns one result:

```json
{
  "count": 1,
  "books": [
    {
      "id": 9,
      "title": "The Selfish Gene",
      "author": "Richard Dawkins",
      "category": "Science",
      "copies": 1,
      "available": 1
    }
  ]
}
```

### Example requests

Create a book in Postman using `POST http://127.0.0.1:5000/books`, a JSON body, and the `X-API-Key` header:

```json
{
  "title": "Kurinji Malar",
  "author": "Na. Parthasarathy",
  "category": "Tamil",
  "copies": 2
}
```

Borrow a book using `POST http://127.0.0.1:5000/loans` with the API key and this JSON body:

```json
{
  "book_id": 6,
  "member_id": 4,
  "borrowed_on": "2026-12-06"
}
```

Return loan 5 using `POST http://127.0.0.1:5000/loans/5/return` and a JSON body such as `{"returned_on":"2026-12-06"}`. To see a member's summary on that date, request `GET http://127.0.0.1:5000/members/2/summary?today=2026-12-06`.

Writes with a missing or incorrect key return 401. Invalid book input returns 400 with field details. Missing resources return 404, a book with loan records cannot be deleted (409), and a member with three active loans cannot borrow another book (409). Errors are returned as JSON.

## Database scripts

- `schema.sql` creates the tables and constraints.
- `seed.sql` loads the assessment's sample books, members, and loans.
- `queries.sql` contains the six assessment queries (Q1–Q6).

The application initializes the database automatically if the configured database file does not exist. To rebuild from the sample data, stop the application, remove the local database file, and start it again.

## Tests

Run the API and loan-rule tests from the project root:

```powershell
python -m pytest -v
```

GitHub Actions runs the same command on pushes and pull requests using Python 3.12.
