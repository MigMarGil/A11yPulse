# a11y-simple

Lightweight web accessibility checker (WCAG-oriented) built with a Flask API and static frontend.

## Features

- Detects images without `alt`
- Detects links without an accessible name
- Detects form controls without labels
- Detects heading level jumps (e.g. `h1` to `h3`)
- Flags inline color styles for manual contrast review

## Tech Stack

- Python 3.10+
- Flask
- BeautifulSoup
- Vanilla HTML/CSS/JS frontend

## Quick Start

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python app.py
```

In a second terminal:

```bash
cd ..
python3 -m http.server 8080
```

Open `http://127.0.0.1:8080`.

## API

### `POST /analyze`

Request body:

```json
{
  "url": "https://example.com"
}
```

Response fields: `score`, `issues`, `total`, `summary`.

### `GET /health`

Returns service health status.

## Development

```bash
make install
make test
```

## Docker

```bash
make docker-build
make docker-run
```

## CI

GitHub Actions runs tests on every push and pull request.

## Limitations

This is a lightweight static HTML checker. It does not replace browser-based audits (axe-core, Lighthouse, Playwright).

## License

MIT (add a `LICENSE` file if you want to publish under MIT).
