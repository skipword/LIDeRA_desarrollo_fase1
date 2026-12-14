# LIDeRA — Fase 1 (Django + prototipos)

Este es un punto de partida para desarrollar la web real, basado en los prototipos Órbita editorial (A) y Galaxia contenida (B).

## Iniciar en Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py test
python manage.py runserver
```

Abre http://127.0.0.1:8000/ (diseño B). Para ver el diseño A, abre http://127.0.0.1:8000/?estilo=a. También puedes usar el selector integrado.

Si `py -3.12` no está instalado, utiliza `py` y comprueba `py --version` antes.

## Alcance

- Django renderiza páginas completas desde el servidor.
- Se incluyen las rutas de portada, publicaciones, equipo, perfil individual, proyectos, noticias y agenda.
- Diseño visual y recursos provenientes de los dos prototipos de LIDeRA.
- No hay modelos de contenido todavía. El contenido es de prueba y está centralizado en `core/data.py`.
- La maqueta está preparada para reemplazarlo en fase 2 con QuerySets reales.
- Las tarjetas del inicio son visuales; los listados interiores ya tienen enlaces funcionales.
- Los filtros HTMX, importación Crossref, carga de imágenes y permisos vendrán después.

## Estructura

- `config/` ajustes y URLs globales.
- `core/` vistas y rutas.
- `templates/core/` pantallas HTML.
- `static/lidera/` CSS, JS e imágenes locales.

## PostgreSQL (cuando estemos listos)

El `compose.yaml` proporciona un PostgreSQL local. Para utilizarlo, primero define una contraseña de desarrollo en `compose.yaml` y `.env`; ejecuta `docker compose up -d` y cambia `USE_POSTGRES=1` en `.env`. Después ejecuta `python manage.py migrate`. **No publiques los valores de ejemplo**.
