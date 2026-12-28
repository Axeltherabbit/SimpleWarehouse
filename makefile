start:
	uv run python src/warehouse/manage.py runserver
migrate:
	uv run python src/warehouse/manage.py migrate
make-migrations:
	uv run python src/warehouse/manage.py makemigrations warehouse_backend
create-superuser:
	uv run python src/warehouse/manage.py createsuperuser
format:
	uv run ruff check --select I,F401 --fix .
	uv run python -m black .
db:
	sudo docker compose up -d
teardown:
	sudo docker compose down
test:
	uv run python -m pytest -c src/warehouse/pytest.ini -v $(if $(PATTERN),-k "$(PATTERN)")

ifeq ($(firstword $(MAKECMDGOALS)),test)
PATTERN := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))

$(PATTERN):
	@:
endif