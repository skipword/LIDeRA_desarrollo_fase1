"""Comprueba que la conversión desde los CharField no pierde asignaciones existentes."""
from datetime import timedelta

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class ConservacionLineasTests(TransactionTestCase):
    antiguo = [('core', '0008_agenda_cientifica')]
    actual = [('core', '0010_retirar_linea_antigua')]

    def test_migracion_preserva_lineas_existentes(self):
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(self.antiguo)
        anteriores = ejecutor.loader.project_state(self.antiguo).apps

        Publicacion = anteriores.get_model('core', 'Publicacion')
        Proyecto = anteriores.get_model('core', 'Proyecto')
        Evento = anteriores.get_model('core', 'Evento')
        Investigador = anteriores.get_model('core', 'Investigador')

        pub = Publicacion.objects.create(
            titulo='Artículo previo', autores='Investigación', anio=2026,
            tipo='articulo', linea='clima',
        )
        pro = Proyecto.objects.create(
            titulo='Proyecto previo', slug='proyecto-previo',
            descripcion='Prueba de preservación', linea='muo',
        )
        eve = Evento.objects.create(
            titulo='Evento previo', slug='evento-previo',
            fecha_hora=timezone.now() + timedelta(days=1), linea='inst',
        )
        inv = Investigador.objects.create(nombres='María', apellidos='Prueba', slug='maria-prueba')

        # Reconstruir el ejecutor para obtener el estado actualizado de migraciones.
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(self.actual)
        modelos = ejecutor.loader.project_state(self.actual).apps
        NuevaLinea = modelos.get_model('core', 'Linea')
        NuevaPub = modelos.get_model('core', 'Publicacion')
        NuevoProyecto = modelos.get_model('core', 'Proyecto')
        NuevoEvento = modelos.get_model('core', 'Evento')
        NuevoInvestigador = modelos.get_model('core', 'Investigador')

        self.assertEqual(NuevaLinea.objects.count(), 5)
        self.assertEqual(list(NuevaPub.objects.get(pk=pub.pk).lineas.values_list('slug', flat=True)), ['clima'])
        self.assertEqual(list(NuevoProyecto.objects.get(pk=pro.pk).lineas.values_list('slug', flat=True)), ['muo'])
        self.assertEqual(list(NuevoEvento.objects.get(pk=eve.pk).lineas.values_list('slug', flat=True)), ['inst'])
        self.assertFalse(NuevoInvestigador.objects.get(pk=inv.pk).lineas.exists())

    def tearDown(self):
        # Una suite con más pruebas debe conservar el esquema de migraciones final.
        MigrationExecutor(connection).migrate(self.actual)
        super().tearDown()
