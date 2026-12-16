"""Regresiones detectadas al integrar la agenda y las noticias."""
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


class IntegracionFrontendTests(TestCase):
    def test_ruta_de_calendario_existe(self):
        url = reverse('core:evento_ics', args=['evento-de-prueba'])
        self.assertEqual(url, '/agenda/evento-de-prueba/calendario.ics')

    def test_css_especificos_en_static(self):
        for path in ('lidera/agenda.css', 'lidera/noticias.css'):
            with self.subTest(path=path):
                self.assertTrue(finders.find(path), f'No se encontró {path}')

    def test_plantillas_cargan_css_especificos(self):
        for ruta, nombre_css in (
            ('core:agenda', 'lidera/agenda.css'),
            ('core:noticias', 'lidera/noticias.css'),
        ):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta))
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, nombre_css)
