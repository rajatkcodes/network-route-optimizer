APPS := network routing history database utils route_optimizer_service
export HOST_UID := $(shell id -u)
export HOST_GID := $(shell id -g)
RUN := docker compose run --rm

.PHONY: start down build logs migrate makemigrations shell test lint security check clean

start:            ## API + MySQL + MongoDB on http://localhost:8010 (migrations run first)
	docker compose up -d web
	@echo "API: http://localhost:8010"

down:
	docker compose down --remove-orphans

build:
	docker compose build

logs:
	docker compose logs -f web

migrate:
	$(RUN) migrate

makemigrations:
	$(RUN) --no-deps web python manage.py makemigrations

shell:
	$(RUN) web python manage.py shell

test:             ## Full suite against real MySQL + MongoDB, with migration drift check
	$(RUN) web sh -c "python manage.py makemigrations --check --dry-run && \
		pytest --cov --cov-config=.coveragerc --cov-report=term-missing --cov-report=xml:/tmp/coverage.xml"

lint:
	$(RUN) --no-deps web pylint --rcfile=.pylintrc $(APPS)

security:
	$(RUN) --no-deps web bandit -q -r $(APPS)

check: lint security test

clean:
	docker compose down --remove-orphans --volumes
