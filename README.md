
# Netflix ER Diagram

CMPE341 – Group 19

## About

A relational database and web application based on Netflix's core features (including accounts, profiles, subscriptions, movies, series, genres, watchlists, and viewing history).

The database consists of 10 tables and 47 attributes.

## Technologies

- PostgreSQL
- Python
- FastAPI
- Psycopg
- Jinja2
- HTML, CSS, JavaScript
- Docker

## Setup

```bash
git clone https://github.com/cerentuzcu17/cmpe341-netflix-er-diagram-group-19.git
cd cmpe341-netflix-er-diagram-group-19
docker compose up
```

Application: http://localhost:8000

## Demo Accounts

| Role | Username | Password |
|---|---|---|
| Administrator | admin_demo | AdminDemo#2026 |
| User | user_demo | UserDemo#2026 |

The user named user_demo has profiles for Deniz (18+), Selin (16+) and Kids (7+). Other example users (ece_demo, mert_demo, zeynep_demo, can_demo, elif_demo)
can use the password ViewerDemo#2026.

## Project Structure

```text
app/          Web application
database/     SQL files
docs/         Project documentation
tests/        Tests
```

## SQL Queries

- Titles and their genres (JOIN)
- Active subscriptions per plan (GROUP BY, ORDER BY)
- Titles with above-average viewing counts (Subquery)

Queries: `database/03_queries.sql`

Results: `database/query_results.txt`

## Tests

```bash
docker compose run --rm app pytest
```

## Deployment

[Deployment instructions](docs/deployment.md)
