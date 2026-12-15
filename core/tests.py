from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


class SitioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.miembro = Investigador.objects.create(
            nombres='Juan', apellidos='Pérez', slug='juan-perez'
        )
        cls.publicacion = Publicacion.objects.create(
            titulo='Estudio de prueba', autores='Juan Pérez',
            anio=2026, tipo='articulo', doi='10.1000/prueba'
        )
        cls.publicacion.investigadores.add(cls.miembro)
        cls.proyecto = Proyecto.objects.create(
            titulo='Proyecto de prueba', slug='proyecto-de-prueba',
            descripcion='Descripción de prueba.'
        )
        cls.noticia = Noticia.objects.create(
            titulo='Noticia de prueba', slug='noticia-de-prueba',
            contenido='Contenido de prueba.'
        )
        cls.evento = Evento.objects.create(
            titulo='Evento de prueba', slug='evento-de-prueba',
            fecha_hora=timezone.now() + timedelta(days=4),
        )

    def test_inicio(self):
        self.assertEqual(self.client.get(reverse('core:home')).status_code, 200)

    def test_todas_las_secciones(self):
        for nombre in ('publicaciones', 'equipo', 'proyectos', 'noticias', 'agenda'):
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse('core:' + nombre)).status_code, 200)

    def test_busqueda_de_publicaciones(self):
        respuesta = self.client.get(reverse('core:publicaciones'), {'q': 'Estudio'})
        self.assertContains(respuesta, 'Estudio de prueba')
        respuesta = self.client.get(reverse('core:publicaciones'), {'q': 'Inexistente'})
        self.assertNotContains(respuesta, 'Estudio de prueba')

    def test_filtros_publicaciones(self):
        respuesta = self.client.get(reverse('core:publicaciones'), {'anio': '2026', 'tipo': 'articulo'})
        self.assertContains(respuesta, 'Estudio de prueba')

    def test_integrantes_y_perfil(self):
        self.assertContains(self.client.get(reverse('core:equipo')), 'Juan Pérez')
        self.assertContains(self.client.get(reverse('core:perfil', args=['juan-perez'])), 'Juan Pérez')

    def test_detalles(self):
        for nombre, slug in [
            ('proyecto', 'proyecto-de-prueba'),
            ('noticia', 'noticia-de-prueba'),
            ('evento', 'evento-de-prueba'),
        ]:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse('core:' + nombre, args=[slug])).status_code, 200)

    def test_doi_url(self):
        self.assertEqual(self.publicacion.doi_url, 'https://doi.org/10.1000/prueba')
        self.publicacion.doi = 'https://doi.org/10.1000/prueba'
        self.assertEqual(self.publicacion.doi_url, 'https://doi.org/10.1000/prueba')
