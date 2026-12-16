from datetime import timedelta

from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Evento, Investigador, Linea, Noticia, Proyecto, Publicacion


class SitioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.clima = Linea.objects.get(slug='clima')
        cls.muo = Linea.objects.get(slug='muo')
        cls.miembro = Investigador.objects.create(
            nombres='Juan', apellidos='Pérez', slug='juan-perez',
            especializacion='Clima espacial y muografía',
        )
        cls.miembro.lineas.add(cls.clima)
        cls.publicacion = Publicacion.objects.create(
            titulo='Estudio de prueba', autores='Juan Pérez',
            anio=2026, tipo='articulo', doi='10.1000/prueba',
        )
        cls.publicacion.lineas.add(cls.clima)
        cls.publicacion.investigadores.add(cls.miembro)
        cls.proyecto = Proyecto.objects.create(
            titulo='Proyecto de prueba', slug='proyecto-de-prueba',
            descripcion='Descripción de prueba.',
        )
        cls.proyecto.lineas.add(cls.muo)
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
        self.assertContains(profile, 'Clima espacial')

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
        self.evento.save()
        self.evento.lineas.add(self.clima)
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

    def test_una_publicacion_puede_tener_varias_lineas(self):
        self.publicacion.lineas.add(self.muo)
        for slug in ('clima', 'muo'):
            with self.subTest(slug=slug):
                respuesta = self.client.get(reverse('core:publicaciones'), {'linea': slug})
                self.assertContains(respuesta, 'Estudio de prueba')
                self.assertEqual(respuesta.context['total'], 1)

    def test_proyecto_puede_tener_varias_lineas(self):
        self.proyecto.lineas.add(self.clima)
        for slug in ('muo', 'clima'):
            with self.subTest(slug=slug):
                self.assertContains(self.client.get(reverse('core:proyectos'), {'linea': slug}), 'Proyecto de prueba')
        self.assertContains(self.client.get(reverse('core:proyecto', args=[self.proyecto.slug])), 'Clima espacial')

    def test_linea_editada_actualiza_inicio_y_estilos(self):
        self.clima.nombre = 'Clima espacial (edición de prueba)'
        self.clima.color = '#123abc'
        self.clima.save()
        respuesta = self.client.get(reverse('core:home'))
        self.assertContains(respuesta, 'Clima espacial (edición de prueba)')
        self.assertContains(respuesta, '--c: #123abc')
        self.assertContains(respuesta, 'lidera-lines')

    def test_lineas_admin_y_equipo(self):
        self.assertTrue(admin.site.is_registered(Linea))
        respuesta = self.client.get(reverse('core:equipo'))
        self.assertContains(respuesta, 'data-line="clima"')
        self.assertContains(respuesta, 'Clima espacial')

    def test_evento_filtra_por_varias_lineas(self):
        self.evento.lineas.add(self.clima, self.muo)
        for slug in ('clima', 'muo'):
            with self.subTest(slug=slug):
                self.assertContains(self.client.get(reverse('core:agenda'), {'linea': slug}), 'Evento de prueba')

    def test_colores_y_largo_de_texto_de_linea(self):
        self.assertEqual(Linea.objects.count(), 5)
        self.assertTrue(self.clima.color_tinta.startswith('#'))
        self.assertEqual(len(self.clima.color_tinta), 7)
