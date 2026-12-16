"""Pruebas adicionales de la fase 1: estáticos, plantillas y estilos."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import struct

from django.conf import settings
from django.test import SimpleTestCase

from .templatetags.asset_tags import asset_v


ROOT = Path(settings.BASE_DIR)


class Fase1Tests(SimpleTestCase):
    def test_cambio_mtime_actualiza_version_del_estatico(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'test.css'
            path.write_text('body { color: red; }', encoding='utf-8')
            with patch('core.templatetags.asset_tags.finders.find', return_value=str(path)):
                os.utime(path, ns=(1700000000000000000, 1700000000000000000))
                primero = asset_v('lidera/test.css')
                os.utime(path, ns=(1700000003000000000, 1700000003000000000))
                segundo = asset_v('lidera/test.css')
        self.assertIn('?v=', primero)
        self.assertNotEqual(primero, segundo)

    def test_toast_oculto_y_sin_regla_duplicada(self):
        publicaciones = (ROOT / 'static/lidera/publicaciones.css').read_text(encoding='utf-8')
        proyectos = (ROOT / 'static/lidera/proyectos.css').read_text(encoding='utf-8')
        self.assertIn('visibility: hidden', publicaciones)
        self.assertIn('opacity: 0', publicaciones)
        self.assertIn('.toast[data-show="true"]', publicaciones)
        self.assertNotIn('.section-proyectos .toast[data-show="false"]', proyectos)

    def test_logo_2x_y_dimension_explicita(self):
        logo = (ROOT / 'static/lidera/assets/logo-lidera.png').read_bytes()
        self.assertEqual(logo[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II', logo[16:24]), (84, 84))
        base = (ROOT / 'templates/core/base.html').read_text(encoding='utf-8')
        self.assertIn('width="42" height="42"', base)

    def test_fuentes_locales_y_sin_llamadas_externas(self):
        base = (ROOT / 'templates/core/base.html').read_text(encoding='utf-8')
        fonts = (ROOT / 'static/lidera/fonts.css').read_text(encoding='utf-8')
        self.assertNotIn('fonts.googleapis.com', base)
        self.assertNotIn('fonts.gstatic.com', base)
        self.assertIn('lidera/fonts.css', base)
        for family in ('Newsreader', 'Inter', 'IBM Plex Mono'):
            with self.subTest(family=family):
                self.assertIn(f"font-family: '{family}'", fonts)
        self.assertEqual(fonts.count('font-display: swap'), 10)

    def test_sin_plantillas_ni_png_obsoletos(self):
        for relative in (
            'templates/core/home_a.html', 'templates/core/home_b.html',
            'templates/core/list.html',
            'static/lidera/assets/nebula-main.png',
            'static/lidera/assets/nebula-soft.png',
        ):
            with self.subTest(relative=relative):
                self.assertFalse((ROOT / relative).exists(), relative)

        for base in (ROOT / 'templates', ROOT / 'static/lidera'):
            for path in base.rglob('*'):
                if path.suffix in {'.css', '.html', '.js'}:
                    text = path.read_text(encoding='utf-8')
                    self.assertNotIn('nebula-main.png', text, str(path))
                    self.assertNotIn('nebula-soft.png', text, str(path))
