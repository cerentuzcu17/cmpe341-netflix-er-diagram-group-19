# Project Documentation

## Database

The database was created using PostgreSQL 17 according to the ER diagram and relational model. It consists of 10 tables, 47 attributes, and 274 sample records.

Primary keys, foreign keys, constraints, and triggers have been added to ensure that the data conforms to the business rules defined in the project.

### Database Files

| File | Description |
|---|---|
| `01_schema.sql` | Creates tables and constraints |
| `02_seed.sql` | Adds sample data to tables |
| `03_queries.sql` | Contains three queries prepared for the project |
| `query_results.txt` | Shows the results of the queries |
| `verification.sql` | Checks the database structure and constraints |

## Web Application

The web application was developed using Python, FastAPI, Psycopg 3, Jinja2, HTML, CSS, and JavaScript.

The application has two different user roles:

- **User:** Can manage profiles, browse movies and TV shows, add or remove content from watchlists, and view subscription details and viewing history.
- **Administrator:** Can add, update, and delete records related to movies, TV shows, episodes, genres, subscription plans, and subscriptions.

Passwords are hashed using Argon2id, and parameterized SQL queries are used to prevent SQL injection.

Since the main purpose of the project is database management, video playback simulation was performed instead of actual video streaming.

## Deployment

The project was deployed to an Amazon EC2 server with the following configuration:

- Operating system: Ubuntu 24.04 LTS
- Region: Stockholm
- Public IP: 16.170.160.58
- Domain: streamcatalog.shop

After connecting to the server via SSH, Docker, Docker Compose, and Git were installed. Then, the project files were downloaded from GitHub.

The database password and session secret were added to the `.env` file on the server.

The following command was used to start the application and the PostgreSQL database:

```bash
sudo docker compose up -d --build
```

A Docker volume was used to preserve the database records when the containers were restarted. The PostgreSQL port is not directly accessible from the internet.

## Domain Setup

The domain name streamcatalog.shop was purchased from Namecheap. An A record was added to the DNS settings to link the domain name to the EC2 server.

Caddy was used to enable HTTPS and route requests to the application.

### Caddy Configuration

```caddyfile
streamcatalog.shop {
    reverse_proxy 127.0.0.1:8000
}

http://16.170.160.58 {
    redir https://streamcatalog.shop{uri} permanent
}
```

After deployment, the following command was used to check if the application was working and if the database connection was correct:

```bash
curl https://streamcatalog.shop/health
```

The command returned the following result:

```json
{"status":"ok","database":"ok"}
```

Application address: https://streamcatalog.shop

## Tests

Tests for the database and web application are located in the `tests/` directory.

The following command can be used to run the tests locally:

```bash
docker compose run --rm app pytest
```

All 304 tests passed during local testing.