start:
	uv run python src/warehouse/manage.py runserver
migrate:
	uv run python src/warehouse/manage.py migrate
make-migrations:
	uv run python src/warehouse/manage.py makemigrations warehouse_backend
create-superuser:
	uv run python src/warehouse/manage.py createsuperuser
format:
	uv run python -m black .
test:
	uv run python -m pytest -c src/warehouse/pytest.ini -v