from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


class SitioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.miembro = Investigador.objects.create(
            nombres='Juan', apellidos='Pérez', slug='juan-perez',
            especializacion='Clima espacial y muografía',
        )
        cls.publicacion = Publicacion.objects.create(
            titulo='Estudio de prueba', autores='Juan Pérez',
            anio=2026, tipo='articulo', linea='clima',
            doi='10.1000/prueba',
        )
        cls.publicacion.investigadores.add(cls.miembro)
        cls.proyecto = Proyecto.objects.create(
            titulo='Proyecto de prueba', slug='proyecto-de-prueba',
            descripcion='Descripción de prueba.', linea='muo',
        )
        cls.noticia = Noticia.objects.create(
            titulo='Noticia de prueba', slug='noticia-de-prueba',
            contenido='Contenido de prueba.',
        )
        cls.evento = Evento.objects.create(
            titulo='Evento de prueba', slug='evento-de-prueba',
            fecha_hora=timezone.now() + timedelta(days=4),
        )

    def test_todas_las_paginas(self):
        rutas = ('home', 'publicaciones', 'equipo', 'proyectos', 'noticias', 'agenda')
        for nombre in rutas:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse('core:' + nombre)).status_code, 200)

    def test_busqueda_publicaciones(self):
        url = reverse('core:publicaciones')
        self.assertContains(self.client.get(url, {'q': 'Estudio'}), 'Estudio de prueba')
        self.assertNotContains(self.client.get(url, {'q': 'Inexistente'}), 'Estudio de prueba')

    def test_filtros_publicaciones(self):
        url = reverse('core:publicaciones')
        for filtro in ({'anio': '2026'}, {'tipo': 'articulo'}, {'linea': 'clima'}):
            with self.subTest(filtro=filtro):
                self.assertContains(self.client.get(url, filtro), 'Estudio de prueba')
        self.assertNotContains(self.client.get(url, {'linea': 'muo'}), 'Estudio de prueba')

    def test_proyectos_filtrados(self):
        url = reverse('core:proyectos')
        self.assertContains(self.client.get(url, {'linea': 'muo'}), 'Proyecto de prueba')
        self.assertNotContains(self.client.get(url, {'linea': 'clima'}), 'Proyecto de prueba')

    def test_equipo_igualitario_y_perfil(self):
        team = self.client.get(reverse('core:equipo'))
        self.assertContains(team, 'Juan Pérez')
        self.assertContains(team, 'data-profile-open')
        self.assertNotContains(team, 'Director del laboratorio')
        profile = self.client.get(reverse('core:perfil', args=['juan-perez']))
        self.assertContains(profile, 'Clima espacial y muografía')

    def test_detalles(self):
        for nombre, slug in [
            ('proyecto', 'proyecto-de-prueba'),
            ('noticia', 'noticia-de-prueba'),
            ('evento', 'evento-de-prueba'),
        ]:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.get(reverse('core:' + nombre, args=[slug])).status_code, 200)

    def test_agenda_filtros_y_detalle(self):
        url = reverse('core:agenda')
        self.assertContains(self.client.get(url), 'Evento de prueba')
        self.evento.tipo = 'congreso'
        self.evento.modalidad = 'hibrida'
        self.evento.linea = 'clima'
        self.evento.save()
        self.assertContains(self.client.get(url, {'tipo': 'congreso', 'linea': 'clima'}), 'Evento de prueba')
        self.assertNotContains(self.client.get(url, {'tipo': 'escuela'}), 'Evento de prueba')
        detalle = self.client.get(reverse('core:evento', args=[self.evento.slug]))
        self.assertContains(detalle, 'Híbrida')
        self.assertContains(detalle, 'Google Calendar')

    def test_exportacion_ics(self):
        respuesta = self.client.get(reverse('core:evento_ics', args=[self.evento.slug]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('text/calendar', respuesta['Content-Type'])
        self.assertIn('BEGIN:VEVENT', respuesta.content.decode('utf-8'))
        self.assertIn('SUMMARY:Evento de prueba', respuesta.content.decode('utf-8'))

    def test_evento_varios_dias_y_participantes(self):
        self.evento.fecha_fin = self.evento.fecha_hora + timedelta(days=3)
        self.evento.participantes.add(self.miembro)
        self.evento.save()
        listado = self.client.get(reverse('core:agenda'))
        self.assertContains(listado, 'Juan Pérez')
        self.assertContains(listado, 'Google Calendar')
        self.assertTrue(self.evento.fin_calendario > self.evento.fecha_hora)

    def test_publicaciones_doi_sin_copiar_cita(self):
        respuesta = self.client.get(reverse('core:publicaciones'))
        self.assertContains(respuesta, 'https://doi.org/10.1000/prueba')
        self.assertContains(respuesta, 'Clima espacial')
        self.assertNotContains(respuesta, 'Copiar cita')

    def test_doi_url(self):
        self.assertEqual(self.publicacion.doi_url, 'https://doi.org/10.1000/prueba')
        self.publicacion.doi = 'https://doi.org/10.1000/prueba'
        self.assertEqual(self.publicacion.doi_url, 'https://doi.org/10.1000/prueba')
