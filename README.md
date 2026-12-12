# Devatrix Week 2 — Containerized Visit Counter API

A small Flask API that counts visits using Redis. Docker Compose starts the API and Redis together, waits for Redis health before starting the API, and stores Redis data in a named volume.

## Features

- Flask endpoints: `/`, `/health`, and `/visits`
- Redis-backed persistent visit counter
- Environment-based configuration
- Pinned Python dependencies
- Non-root application runtime
- Docker and Compose health checks
- Private internal Docker network; Redis is not published to the host
- Named Redis volume for data persistence
- Graceful `503 Service Unavailable` responses when Redis is down

## Project structure

```text
devatrix-week-2/
├── src/
│   └── app.py
├── tests/
│   └── test_app.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── compose.yaml
├── requirements.txt
└── README.md
```

## Requirements

- Docker Engine
- Docker Compose v2 (`docker compose`)
- Git (for submission)

No local Python or Redis installation is required to run the containerized application.

## Run the application

1. Clone the repository and enter its directory.
2. Create a local environment file:

   ```bash
   cp .env.example .env
   ```

   On Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Build and start both services:

   ```bash
   docker compose up --build -d
   ```

4. Check service status and health:

   ```bash
   docker compose ps
   docker compose logs -f api
   docker compose logs -f redis
   ```

The API is available at `http://localhost:5000` by default. Change `API_PORT` in `.env` to use another host port.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Service information and current count |
| GET | `/health` | API and Redis readiness |
| GET | `/visits` | Increment and return the visit count |

Example requests:

```bash
curl http://localhost:5000/
curl http://localhost:5000/health
curl http://localhost:5000/visits
curl http://localhost:5000/visits
```

Expected example response from `/visits` (the count increases on each request):

```json
{"visits": 1}
```

Expected healthy response:

```json
{"dependency":"redis","status":"healthy"}
```

If Redis is unavailable, `/health` and `/visits` return HTTP `503` with a JSON error/status response. The application does not expose Redis credentials or internal connection details in its API responses.

## Testing

### Unit tests

The unit tests mock Redis so they can run without a Redis server:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

### Docker integration checks

Run these checks after `docker compose up --build -d`.

**1. Healthy startup**

```bash
docker compose ps
curl -i http://localhost:5000/health
```

Expected: both services report healthy; the API returns HTTP `200`.

**2. Visit counter increments**

```bash
curl http://localhost:5000/visits
curl http://localhost:5000/visits
```

Expected: the second count is one greater than the first.

**3. Redis outage handling**

Stop Redis temporarily:

```bash
docker compose stop redis
curl -i http://localhost:5000/health
curl -i http://localhost:5000/visits
```

Expected: both endpoints return HTTP `503`. The API container remains running and does not return a successful count while storage is unavailable.

**4. Redis recovery**

```bash
docker compose start redis
docker compose ps
curl -i http://localhost:5000/health
```

Expected: Redis becomes healthy and the API health endpoint returns HTTP `200` again. Retry after a few seconds if Redis is still starting.

**5. Restart and persistence**

```bash
curl http://localhost:5000/visits
docker compose restart
```

Wait for both services to become healthy, then call `/visits` again. The returned value should continue from the previous count (increased by one), because Redis uses the `redis-data` named volume and AOF persistence.

**6. Stop the stack**

```bash
docker compose down
```

This stops and removes the containers and network but keeps the named volume. To deliberately delete stored counter data too, use:

```bash
docker compose down -v
```

Do not use `-v` for the persistence test.

## Configuration

All settings have safe defaults in `compose.yaml`. `.env.example` documents the supported host-side configuration. Copy it to `.env` for local overrides. Real `.env` files are excluded by `.gitignore` and `.dockerignore`.

| Variable | Default | Purpose |
|---|---:|---|
| `API_PORT` | `5000` | Host port for the API |
| `REDIS_DB` | `0` | Redis database number |
| `REDIS_KEY` | `visit_count` | Redis key for the counter |
| `REDIS_CONNECT_TIMEOUT` | `2` | Redis connection timeout, seconds |
| `REDIS_SOCKET_TIMEOUT` | `2` | Redis socket timeout, seconds |
| `LOG_LEVEL` | `INFO` | Application log level |

Redis is only reachable by services on the internal Compose network. It has no `ports` mapping and is not directly exposed on the host.

## Known limits

- This is a learning/demo service, not a production deployment.
- The counter is global rather than per-user or per-session.
- `GET /visits` increments the count; clients should call it only when they intend to record a visit.
- No authentication, rate limiting, or TLS is configured.
- The Redis health check verifies Redis responds to `PING`; the API health check verifies that the API can reach Redis.
- The `internal: true` network intentionally isolates the services from external networks. Image pulls/builds happen before the containers run.

## Submission checklist

- [ ] Create a **new public** GitHub repository named `devatrix-week-2`.
- [ ] Push this project (do not commit `.env`).
- [ ] Run unit tests and Docker integration checks on your machine.
- [ ] Add your actual test results and sanitized terminal screenshots/logs to the repository.
- [ ] Submit the public repository URL in the Devatrix portal Classwork section.

**Important:** Do not claim Docker integration tests passed until you have run them locally. Include genuine screenshots or sanitized logs from your own run.
