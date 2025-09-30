.PHONY: help build start stop restart logs clean backup restore crawl

help: ## Show this help message
	@echo "SoftMania Assistant - Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Build all services
	docker-compose build --no-cache

start: ## Start all services
	docker-compose up -d

stop: ## Stop all services
	docker-compose down

restart: ## Restart all services
	docker-compose restart

logs: ## View logs from all services
	docker-compose logs -f

logs-backend: ## View backend logs only
	docker-compose logs -f backend

logs-frontend: ## View frontend logs only
	docker-compose logs -f frontend

logs-crawler: ## View crawler logs only
	docker-compose logs -f crawler

clean: ## Clean up containers, images, and volumes
	docker-compose down --volumes --remove-orphans
	docker system prune -f

backup: ## Create a backup
	./scripts/backup.sh

restore: ## Restore from backup (usage: make restore BACKUP=backup_file)
	./scripts/restore.sh $(BACKUP)

crawl: ## Trigger manual crawl
	@if [ -z "$(ADMIN_TOKEN)" ]; then \
		echo "Please set ADMIN_TOKEN environment variable"; \
		exit 1; \
	fi
	curl -X POST "http://localhost:8000/v1/reindex?admin_token=$(ADMIN_TOKEN)"

status: ## Check service status
	docker-compose ps
	@echo "\nHealth checks:"
	@curl -s http://localhost:8000/health | jq . || echo "Backend not responding"
	@curl -s http://localhost:8000/v1/info | jq . || echo "Backend API not responding"

deploy: ## Deploy the application
	./scripts/deploy.sh

dev: ## Start in development mode
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

prod: ## Start in production mode with nginx
	docker-compose --profile production up -d
