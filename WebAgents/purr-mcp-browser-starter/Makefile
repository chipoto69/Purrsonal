.PHONY: help setup dev test docker-up docker-down logs clean

help:
	@echo "Available commands:"
	@echo "  make setup        - Install dependencies and Playwright"
	@echo "  make dev          - Run MCP server (standalone)"
	@echo "  make dev-agents   - Run agents locally with Redis"
	@echo "  make docker-up    - Start all services with Docker"
	@echo "  make docker-down  - Stop all Docker services"
	@echo "  make test         - Test the fetch endpoint"
	@echo "  make logs         - Show Docker logs"
	@echo "  make clean        - Clean artifacts"

setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && playwright install chromium

dev:
	USE_REDIS_AGENTS=0 uvicorn server.mcp_server:app --reload --port 8765

dev-agents:
	@echo "Starting agents locally..."
	@echo "Make sure Redis is running on localhost:6379"
	python agents/fetcher/agent_a.py &
	python agents/analyst/agent_b.py &
	@echo "Agents started. Press Ctrl+C to stop."
	@wait

docker-up:
	docker-compose up --build

docker-down:
	docker-compose down

test:
	@curl -s -X POST localhost:8765/mcp/fetch \
		-H "Content-Type: application/json" \
		-d '{"url": "https://example.com", "render_js": false}' | python -m json.tool

test-js:
	@curl -s -X POST localhost:8765/mcp/fetch \
		-H "Content-Type: application/json" \
		-d '{"url": "https://example.com", "render_js": true, "screenshot": true}' | python -m json.tool

logs:
	docker-compose logs -f

clean:
	rm -rf out/html/* out/md/* out/screenshots/* out/analysis/* logs/*.log
