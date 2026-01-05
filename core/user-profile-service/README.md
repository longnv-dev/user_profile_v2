# ADLP Assignment Service

## Overview

Task routing and batch management service for the ADLP platform.

## Built with adlp-common

This service uses the shared `adlp-common` library for:
- Configuration (`common.config`)
- Database patterns (`common.db`)
- Event handling (`common.events`)
- Redis caching (`common.cache`)
- Auth/JWT (`common.auth`)
- Logging (`common.logging`)
- API utilities (`common.api`)

## Quick Start

```bash
# Install dependencies
poetry install

# Start local services
docker-compose up -d

# Run migrations
alembic upgrade head

# Start API server
poetry run uvicorn assignment.api.main:app --reload

# Run tests
poetry run pytest
```

## Project Structure

```
src/assignment/
├── api/                 # FastAPI routes (uses common.api)
├── application/         # Commands, Queries, Event handlers
├── domain/             # Aggregates, Entities, Value Objects, Events (common.events.DomainEvent)
├── infrastructure/     # Repositories, Kafka, Redis, Outbox (all use common.*)
├── entrypoints/        # Consumer, Relay, Safety Net scripts
├── config.py           # Extends common.config.BaseSettings
└── exceptions.py       # Extends common.api exceptions
```

## Key Design Decisions

- **Gotcha #1**: `RequeueBatch` sets status to `QUEUED` (not `REWORK`)
- **Gotcha #2**: Cleanup `batch_eligible_labelers` on batch completion
- **Idempotency**: `UnlockBatch` is idempotent
