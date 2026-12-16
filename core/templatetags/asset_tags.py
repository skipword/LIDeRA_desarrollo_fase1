"""URLs de estáticos con versión automática basada en mtime_ns."""
from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


def _mtime_version(relative_path):
    location = finders.find(relative_path)
    if isinstance(location, (list, tuple)):
        location = location[0] if location else None
    if not location:
        location = Path(settings.BASE_DIR) / 'static' / relative_path
    try:
        return Path(location).stat().st_mtime_ns
    except OSError:
        return None


@register.simple_tag
def asset_v(relative_path):
    """Devuelve /static/ruta.css?v=<mtime>; cambia al editar el archivo.

    En desarrollo, Django sirve directamente desde STATICFILES_DIRS. En
    producción, collectstatic sigue siendo necesario como de costumbre.
    """
    url = static(relative_path)
    version = _mtime_version(relative_path)
    if version is None:
        return url
    separator = '&' if '?' in url else '?'
    return f'{url}{separator}v={version}'
