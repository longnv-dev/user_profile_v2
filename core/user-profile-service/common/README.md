# ADLP Common Library

Shared utilities, infrastructure adapters, and base classes for AI Data Labeling Platform microservices.

## Features

- **Async First**: Built with `asyncio` for high-performance I/O
- **Database**: SQLAlchemy 2.0+ with AsyncSession, Generic Repository, Unit of Work
- **Messaging**: Kafka Producer/Consumer with DLQ, Outbox Pattern
- **Caching**: Redis async client with distributed locking
- **Auth**: JWT verification with JWKS support
- **Observability**: Structured JSON logging with correlation IDs

## Installation

### From Git (Development)

```bash
poetry add git+https://github.com/myorg/adlp-common.git@v0.1.0
```

### From Wheel (Local/CI)

```bash
pip install dist/adlp_common-0.1.0-py3-none-any.whl
```

## Development

### Prerequisites

- Python 3.11+
- Poetry
- Docker (for integration tests)

### Setup

```bash
# Install dependencies
make install

# Run tests
make test

# Lint code
make lint

# Build wheel
make build
```

## Usage

```python
from common.db import BaseRepository
from common.utils import IDGenerator
from common.config import BaseSettings

# Generate UUIDv7
new_id = IDGenerator.next_uuid()

# Create a repository
class BatchRepository(BaseRepository[Batch, BatchCreate, BatchUpdate]):
    pass
```

## License

Internal use only.
