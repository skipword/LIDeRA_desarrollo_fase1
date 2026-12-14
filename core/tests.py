
from django.test import TestCase
from django.urls import reverse

from .models import Investigador


class CoreRoutingTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        Investigador.objects.create(
            nombres='Juan',
            apellidos='Pérez',
            slug='juan-perez'
        )

    def test_home(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)

    def test_sections(self):
        sections = [
            'publicaciones', 'equipo',
            'proyectos', 'noticias', 'agenda'
        ]

        for section in sections:
            response = self.client.get(reverse('core:' + section))
            self.assertEqual(response.status_code, 200)

    def test_team(self):
        response = self.client.get(reverse('core:equipo'))
        self.assertContains(response, 'Juan Pérez')

    def test_profile(self):
        response = self.client.get(
            reverse('core:perfil', args=['juan-perez'])
        )
        self.assertContains(response, 'Juan Pérez')
