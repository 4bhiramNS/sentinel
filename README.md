# Sentinel

An automated API monitoring and incident management platform
built using Python and FastAPI.

Sentinel aims to continuously monitor websites and APIs,
detect service failures, track response times, manage incidents
and notify users about service disruptions.

## Current Features

- RESTful monitor management API
- Create, retrieve, update and delete monitors
- Configurable monitoring intervals
- Enable and disable monitors
- Pydantic request and response validation
- Modular API architecture
- Repository design pattern
- Dependency injection
- Temporary in-memory storage
- Automated testing with Pytest
- Interactive Swagger API documentation

## Planned Features

- PostgreSQL database integration
- Asynchronous HTTP monitoring engine
- Concurrent endpoint monitoring
- Automated monitoring scheduler
- Incident detection and recovery
- Email and webhook notifications
- Uptime and latency analytics
- Docker containerization

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Backend programming |
| FastAPI | REST API framework |
| Pydantic | Data validation |
| Uvicorn | ASGI server |
| HTTPX | HTTP requests and testing |
| Pytest | Automated testing |
| Ruff | Linting and formatting |

## Project Structure

```text
sentinel/
├── app/
│   ├── main.py
│   ├── dependencies.py
│   ├── api/
│   │   └── monitors.py
│   ├── schemas/
│   │   └── monitor.py
│   └── repositories/
│       └── memory_monitor.py
├── tests/
│   ├── test_main.py
│   ├── test_monitor_schema.py
│   └── test_monitor_api.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/4bhiramNS/sentinel.git
cd sentinel
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

```bash
python -m uvicorn app.main:app --reload
```

API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | Application information |
| GET | /health | Application health |
| POST | /monitors | Register a monitor |
| GET | /monitors | Retrieve all monitors |
| GET | /monitors/{monitor_id} | Retrieve a monitor |
| PATCH | /monitors/{monitor_id} | Update a monitor |
| DELETE | /monitors/{monitor_id} | Delete a monitor |

## Example Request

POST /monitors

```json
{
    "name": "Google",
    "url": "https://google.com",
    "interval_seconds": 60
}
```

## Running Tests

```bash
python -m pytest -v
```

The test suite covers application endpoints, schema validation,
CRUD operations, boundary values, error handling and test isolation.

## Code Quality

```bash
python -m ruff check app tests
python -m ruff format app tests
```

## Current Limitations

The application currently uses an in-memory repository.
Stored monitors are lost when the server restarts.

Actual periodic HTTP monitoring and PostgreSQL persistence
are under development.

## Development Workflow

- master: Stable application code
- ABbranch: Backend development

Completed features are integrated through reviewed pull requests.
All relevant tests must pass before merging.

## Project Status

Active development.
