# europe-atlas-backend

FastAPI service for the European Geo-Ecological Atlas.

The endpoints, error envelope, simplification table, bbox parsing rules, and
data-file layout are all defined in
[`../ARCHITECTURE.md`](../ARCHITECTURE.md). This README only covers
day-to-day development.

## Requirements

- Python 3.11
- A populated `../data/processed/` tree (see ARCHITECTURE.md section 8)

## Install

Using `uv` (recommended):

```bash
uv sync
```

Using `pip`:

```bash
python -m venv .venv
. .venv/bin/activate          # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Run the dev server

```bash
uvicorn app.main:app --reload
```

The API listens on `http://localhost:8000`. Swagger UI is at `/docs`.

## Tests

```bash
pytest
```

The test suite uses a temporary processed-data directory built by
`tests/conftest.py`; no real GeoJSON files are required for the suite to pass.

## Lint

```bash
ruff check .
```

`pydocstyle` is enforced on `app/routers/` per ARCHITECTURE.md section 9.

## Configuration

Settings live in `app/config.py` and read environment variables prefixed
`ATLAS_`:

| Variable | Default | Description |
|---|---|---|
| `ATLAS_DATA_DIR` | `<repo>/data/processed` | Root for processed GeoJSON files. |
| `ATLAS_DEBUG` | `false` | Enables verbose logging. |
| `ATLAS_APP_VERSION` | (package version) | Override the reported version. |
