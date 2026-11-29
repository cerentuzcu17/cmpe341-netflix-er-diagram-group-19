
# Netflix ER Diagram

CMPE341 – Database Design and Management
Atılım University – Group 19

## About

This project was developed as part of the CMPE341 course. It includes a relational database for Netflix and a web application connected to it. The database covers user accounts, profiles, subscriptions, movies, series, genres, watchlists, and viewing history.

The database contains 10 tables and 47 attributes.

## Technologies

- PostgreSQL
- Python, FastAPI, and Psycopg 3
- Jinja2, HTML, CSS, and JavaScript
- Docker Compose

## Installation

Download the repository and run the following command in the project folder to start the application and PostgreSQL database:

```bash
docker compose up
```

Open http://localhost:8000 in your browser.

Database tables and sample data are automatically created on the first run.

## Example Accounts

| Role | Username | Password |
|---|---|---|
| Administrator | admin_demo | AdminDemo#2026 |
| User | user_demo | UserDemo#2026 |

These accounts are provided for local testing.

## Project Structure

| Folder | Description |
|---|---|
| `app/` | Web application files |
| `database/` | SQL files and query results |
| `docs/` | Project documentation |
| `tests/` | Database and application tests |

## SQL Queries

- Listing content titles and their genres (JOIN)
- Listing active subscriptions by plan (GROUP BY and ORDER BY)
- Finding titles with above-average viewing records (Subquery)

SQL queries: `database/03_queries.sql`

Query results: `database/query_results.txt`

## Tests

Run the following command to test the database and application:

```bash
docker compose run --rm app pytest
```

## Deployment

The application was deployed to Amazon EC2 using Ubuntu 24.04 LTS.

Public IP: 16.170.160.58

Website: https://streamcatalog.shop

Project and deployment documentation: [docs/project.md](docs/project.md)
