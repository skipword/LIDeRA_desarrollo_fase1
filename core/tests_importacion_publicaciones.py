"""Pruebas sin internet: las respuestas Crossref/DataCite se simulan localmente."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .importacion_publicaciones import ErrorImportacion, normalizar_doi
from .models import Linea, Publicacion


EJEMPLO_BIB = b'''@article{referenciaA,
  title = {Una publicacion de ejemplo},
  author = {Perez, Juan and Gomez, Ana},
  journal = {Revista ilustrativa},
  year = {2025},
  doi = {10.1234/ejemplo-a}
}
@misc{referenciaB,
  title = {Una nota de arXiv de ejemplo},
  author = {Equipo de Prueba},
  year = {2024},
  archiveprefix = {arXiv},
  eprint = {2401.12345},
  doi = {10.48550/arXiv.2401.12345}
}
'''


class ImportacionPublicacionesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username='bibliotecario', email='bibliotecario@example.invalid', password='DemoSegura123!'
        )
        cls.linea = Linea.objects.get(slug='muo')

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse('admin:core_publicacion_importar')

    def _vista_previa_bib(self, contenido=EJEMPLO_BIB):
        return self.client.post(self.url, {
            'paso': 'previsualizar',
            'archivo_bib': SimpleUploadedFile('referencias.bib', contenido, content_type='text/plain'),
            'lineas': [self.linea.pk],
        })

    def test_admin_requiere_permiso(self):
        self.client.logout()
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, 302)

    def test_bibtex_previsualizacion_y_confirmacion(self):
        previa = self._vista_previa_bib()
        self.assertEqual(previa.status_code, 200)
        self.assertEqual(previa.context['nuevas'], 2)
        self.assertContains(previa, 'Una publicacion de ejemplo')
        respuesta = self.client.post(self.url, {
            'paso': 'confirmar', 'token': previa.context['token']
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Publicacion.objects.count(), 2)
        primera = Publicacion.objects.get(doi='10.1234/ejemplo-a')
        self.assertEqual(primera.anio, 2025)
        self.assertEqual(primera.autores, 'Perez, Juan, Gomez, Ana')
        self.assertEqual(list(primera.lineas.all()), [self.linea])
        segunda = Publicacion.objects.get(doi='10.48550/arxiv.2401.12345')
        self.assertEqual(segunda.tipo, 'preprint')
        self.assertEqual(segunda.enlace, 'https://arxiv.org/abs/2401.12345')

    def test_no_duplica_en_reimportaciones(self):
        primera = self._vista_previa_bib()
        self.client.post(self.url, {'paso': 'confirmar', 'token': primera.context['token']})
        repetida = self._vista_previa_bib()
        self.assertEqual(repetida.context['duplicadas'], 2)
        self.assertEqual(repetida.context['nuevas'], 0)
        self.assertEqual(Publicacion.objects.count(), 2)

    def test_no_duplica_doi_existente_en_formato_url(self):
        Publicacion.objects.create(
            titulo='Registro existente', autores='Autor Existente', anio=2025,
            doi='https://doi.org/10.1234/EJEMPLO-A',
        )
        previa = self._vista_previa_bib()
        self.assertEqual(previa.context['duplicadas'], 1)
        self.assertEqual(previa.context['nuevas'], 1)

    def test_doi_crossref_y_confirmacion(self):
        respuesta_api = {'message': {
            'title': ['Artículo ilustrativo obtenido por DOI'],
            'author': [{'given': 'Ana', 'family': 'Pérez'}],
            'published': {'date-parts': [[2026, 1, 1]]},
            'container-title': ['Revista ilustrativa'],
            'type': 'journal-article',
        }}
        with patch('core.importacion_publicaciones._fetch_json', return_value=respuesta_api) as consulta:
            previa = self.client.post(self.url, {
                'paso': 'previsualizar', 'doi': 'https://doi.org/10.1234/PRUEBA-CROSSREF',
            })
        self.assertEqual(consulta.call_count, 1)
        self.assertEqual(previa.context['nuevas'], 1)
        self.assertContains(previa, 'Artículo ilustrativo obtenido por DOI')
        self.client.post(self.url, {'paso': 'confirmar', 'token': previa.context['token']})
        self.assertEqual(Publicacion.objects.get().doi, '10.1234/prueba-crossref')
        self.assertEqual(Publicacion.objects.get().tipo, 'articulo')

    def test_doi_datacite_fallback(self):
        respuesta_datacite = {'data': {'attributes': {
            'titles': [{'title': 'Preprint ilustrativo'}],
            'creators': [{'name': 'Persona Investigadora'}],
            'publicationYear': 2026,
            'publisher': 'arXiv',
            'types': {'resourceType': 'Preprint', 'resourceTypeGeneral': 'Preprint'},
        }}}
        with patch('core.importacion_publicaciones._fetch_json', side_effect=[None, respuesta_datacite]) as consulta:
            previa = self.client.post(self.url, {'paso': 'previsualizar', 'doi': '10.48550/arXiv.2401.12345'})
        self.assertEqual(consulta.call_count, 2)
        self.assertEqual(previa.context['nuevas'], 1)
        self.assertEqual(previa.context['preview'][0]['tipo'], 'preprint')

    def test_descarta_bibtex_sin_anio_sin_inventarlo(self):
        bib = b'@article{x, title={Sin anio}, author={Autor de ejemplo}}'
        previa = self._vista_previa_bib(bib)
        self.assertEqual(previa.context['nuevas'], 0)
        self.assertEqual(previa.context['revisar'], 1)
        self.assertEqual(Publicacion.objects.count(), 0)

    def test_limita_extension_y_tamanio(self):
        res = self.client.post(self.url, {
            'paso': 'previsualizar',
            'archivo_bib': SimpleUploadedFile('archivo.txt', b'contenido'),
        })
        self.assertContains(res, 'Selecciona un archivo .bib')
        res = self._vista_previa_bib(b'x' * (256 * 1024 + 1))
        self.assertContains(res, 'no debe superar 256 KB')

    def test_token_manipulado_no_guarda_datos(self):
        res = self.client.post(self.url, {'paso': 'confirmar', 'token': 'inválido'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Publicacion.objects.count(), 0)

    def test_normalizador_rechaza_dominio_externo(self):
        with self.assertRaises(ErrorImportacion):
            normalizar_doi('https://dominio-malicioso.example/10.1000/xyz')
