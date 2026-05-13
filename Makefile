.PHONY: install test run docker-build docker-run

install:
	cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt

test:
	. backend/.venv/bin/activate && PYTHONPATH=. pytest -q

run:
	cd backend && . .venv/bin/activate && python app.py

docker-build:
	docker build -t a11y-simple:latest .

docker-run:
	docker run --rm -p 8000:8000 a11y-simple:latest
