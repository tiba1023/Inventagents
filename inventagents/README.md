# INVENTAGENTS - MVP

### Qué contiene
- MongoDB en Docker
- FastAPI (microservicio Inventory)
- Script de backup en contenedor
- Tests con pytest

### Comandos
- Levantar: `docker compose up --build`
- Ejecutar tests local: `pytest backend/app/tests -q`
- Ejecutar backup manual: `docker compose run --rm backup`

API base: http://localhost:8000
