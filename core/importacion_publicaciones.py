"""Importación bibliográfica pequeña y síncrona para LIDeRA.

No guarda archivos BibTeX, no descarga PDF y únicamente consulta APIs DOI
con hosts fijos (Crossref / DataCite) desde vistas protegidas de Django Admin.
"""

import json
import re
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

import bibtexparser
from bibtexparser.bparser import BibTexParser
from django.core.exceptions import ValidationError

from .models import Publicacion

MAX_BIB_BYTES = 256 * 1024
MAX_ENTRADAS = 60
MAX_API_BYTES = 2 * 1024 * 1024
DOI_PATTERN = re.compile(r'^10\.\d{4,9}/\S+$', re.IGNORECASE)
ARXIV_PATTERN = re.compile(r'^(?:\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)$', re.IGNORECASE)


class ErrorImportacion(Exception):
    """Entrada bibliográfica o servicio DOI que requiere intervención humana."""


def normalizar_doi(value):
    """Acepta un DOI, doi:... o un enlace de doi.org; nunca URLs arbitrarias."""
    doi = str(value or '').strip()
    if doi.lower().startswith('doi:'):
        doi = doi[4:].strip()
    elif doi.lower().startswith(('http://', 'https://')):
        try:
            url = urlsplit(doi)
            valido = url.hostname in {'doi.org', 'dx.doi.org'} and not url.username and not url.password and not url.port
        except ValueError:
            valido = False
        if not valido:
            raise ErrorImportacion('Introduce un DOI o una URL de doi.org, no otra dirección.')
        doi = unquote(url.path.lstrip('/'))
    doi = doi.strip().rstrip('.,;')
    if not DOI_PATTERN.fullmatch(doi) or len(doi) > 150 or any(ord(c) < 32 for c in doi):
        raise ErrorImportacion('El DOI no tiene un formato válido (ejemplo: 10.1000/xyz).')
    return doi.lower()


def _texto(value):
    """Normaliza espacios y protectores BibTeX sin alterar letras ni inventar datos."""
    value = re.sub(r'[{}]', '', str(value or ''))
    return re.sub(r'\s+', ' ', value.replace('~', ' ')).strip()


def _anio(value):
    match = re.search(r'(?<!\d)(\d{4})(?!\d)', str(value or ''))
    year = int(match.group(1)) if match else 0
    return year if 1500 <= year <= date.today().year + 2 else None


def _tipo_bib(tipo):
    if tipo in ('article',):
        return 'articulo'
    if tipo in ('inproceedings', 'conference', 'proceedings'):
        return 'ponencia'
    if tipo in ('phdthesis', 'mastersthesis', 'thesis'):
        return 'tesis'
    if tipo in ('unpublished', 'preprint'):
        return 'preprint'
    return 'otro'


def _limpiar_registro(data):
    """Validación explícita: no truncar títulos ni inventar años/autores."""
    row = {key: data.get(key, '') for key in ('titulo', 'autores', 'anio', 'tipo', 'fuente', 'doi', 'enlace')}
    row['titulo'] = _texto(row['titulo'])
    row['autores'] = _texto(row['autores'])
    row['fuente'] = _texto(row['fuente'])
    row['tipo'] = row['tipo'] if row['tipo'] in dict(Publicacion._meta.get_field('tipo').choices) else 'otro'
    row['anio'] = _anio(row['anio'])
    row['enlace'] = str(row['enlace'] or '').strip()
    errores = []
    if not row['titulo'] or len(row['titulo']) > 300:
        errores.append('Título vacío o de más de 300 caracteres')
    if not row['autores'] or len(row['autores']) > 5000:
        errores.append('Autores vacíos o demasiado extensos')
    if row['anio'] is None:
        errores.append('Año inexistente o inválido')
    if len(row['fuente']) > 200:
        errores.append('Fuente de más de 200 caracteres')
    if row['doi']:
        try:
            row['doi'] = normalizar_doi(row['doi'])
        except ErrorImportacion:
            errores.append('DOI inválido')
            row['doi'] = ''
    if row['enlace']:
        try:
            parts = urlsplit(row['enlace'])
            if parts.scheme not in ('http', 'https') or not parts.hostname or len(row['enlace']) > 200:
                errores.append('URL externa inválida o demasiado larga')
                row['enlace'] = ''
        except ValueError:
            errores.append('URL externa inválida')
            row['enlace'] = ''
    row['error'] = '; '.join(errores)
    return row


def leer_bibtex(archivo):
    if not archivo.name.lower().endswith('.bib'):
        raise ErrorImportacion('Selecciona un archivo .bib.')
    if archivo.size > MAX_BIB_BYTES:
        raise ErrorImportacion('El archivo BibTeX no debe superar 256 KB.')
    try:
        contenido = archivo.read(MAX_BIB_BYTES + 1).decode('utf-8-sig')
    except UnicodeError as exc:
        raise ErrorImportacion('El BibTeX debe estar codificado en UTF-8.') from exc
    if len(contenido.encode('utf-8')) > MAX_BIB_BYTES:
        raise ErrorImportacion('El archivo BibTeX no debe superar 256 KB.')
    try:
        parser = BibTexParser(common_strings=True)
        database = bibtexparser.loads(contenido, parser=parser)
        entradas = database.entries
    except Exception as exc:
        raise ErrorImportacion('No se pudo interpretar el archivo BibTeX.') from exc
    if not entradas:
        raise ErrorImportacion('El archivo no contiene referencias BibTeX reconocibles.')
    if len(entradas) > MAX_ENTRADAS:
        raise ErrorImportacion(f'Importa máximo {MAX_ENTRADAS} referencias por archivo.')

    records = []
    for entry in entradas:
        tipo = entry.get('ENTRYTYPE', '').lower()
        journal = _texto(entry.get('journal') or entry.get('booktitle') or entry.get('school') or entry.get('publisher'))
        eprint = _texto(entry.get('eprint'))
        archive = _texto(entry.get('archiveprefix') or entry.get('eprinttype')).lower()
        enlace = _texto(entry.get('url'))
        if not enlace and eprint and ('arxiv' in archive or 'arxiv' in journal.lower()) and ARXIV_PATTERN.fullmatch(eprint):
            enlace = f'https://arxiv.org/abs/{eprint}'
        if tipo in ('misc', 'unpublished') and ('arxiv' in archive or 'arxiv' in journal.lower()):
            tipo = 'preprint'
        autor = _texto(re.sub(r'\s+and\s+', ', ', entry.get('author', ''), flags=re.IGNORECASE))
        records.append(_limpiar_registro({
            'titulo': entry.get('title'),
            'autores': autor,
            'anio': entry.get('year') or entry.get('date'),
            'tipo': _tipo_bib(tipo),
            'fuente': journal,
            'doi': entry.get('doi'),
            'enlace': enlace,
        }))
    return records


def _fetch_json(url):
    request = Request(url, headers={
        'Accept': 'application/json',
        'User-Agent': 'LIDeRA-Bibliografia/1.0 (metadata import for academic admin)',
    })
    try:
        with urlopen(request, timeout=9) as response:
            contenido = response.read(MAX_API_BYTES + 1)
            if len(contenido) > MAX_API_BYTES:
                raise ErrorImportacion('La respuesta del proveedor DOI es demasiado grande.')
            return json.loads(contenido.decode('utf-8'))
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise ErrorImportacion(f'El proveedor de metadatos respondió con HTTP {exc.code}.') from exc
    except (URLError, TimeoutError, ValueError, UnicodeError) as exc:
        raise ErrorImportacion('No se pudo consultar el DOI. Revisa la conexión e inténtalo de nuevo.') from exc


def _primer_texto(value):
    if isinstance(value, list):
        value = value[0] if value else ''
    return _texto(value) if isinstance(value, str) else ''


def obtener_por_doi(entrada):
    doi = normalizar_doi(entrada)
    doi_path = quote(doi, safe='/')
    crossref = _fetch_json(f'https://api.crossref.org/works/{doi_path}')
    if crossref and isinstance(crossref.get('message'), dict):
        meta = crossref['message']
        autores = ', '.join(
            _texto(a.get('name') or f"{a.get('given', '')} {a.get('family', '')}")
            for a in meta.get('author', []) if isinstance(a, dict)
        )
        year = None
        for campo in ('published', 'published-print', 'published-online', 'issued', 'created'):
            partes = (meta.get(campo) or {}).get('date-parts') or []
            if partes and partes[0]:
                year = partes[0][0]
                break
        tipo = meta.get('type', '')
        clase = ('articulo' if tipo == 'journal-article' else
                 'ponencia' if tipo == 'proceedings-article' else
                 'tesis' if tipo == 'dissertation' else
                 'preprint' if tipo in ('posted-content', 'preprint') else 'otro')
        return _limpiar_registro({
            'titulo': _primer_texto(meta.get('title')),
            'autores': autores,
            'anio': year,
            'tipo': clase,
            'fuente': _primer_texto(meta.get('container-title') or meta.get('publisher')),
            'doi': doi,
            'enlace': f'https://doi.org/{doi}',
        })

    datacite = _fetch_json(f'https://api.datacite.org/dois/{doi_path}')
    if datacite and isinstance(datacite.get('data'), dict):
        meta = datacite['data'].get('attributes') or {}
        autores = ', '.join(
            _texto(a.get('name') or a.get('creatorName') or f"{a.get('givenName', '')} {a.get('familyName', '')}")
            for a in meta.get('creators', []) if isinstance(a, dict)
        )
        titulos = meta.get('titles') or []
        titulo = _texto(titulos[0].get('title')) if titulos and isinstance(titulos[0], dict) else ''
        recurso = meta.get('types') or {}
        clase = (str(recurso.get('resourceType', '')) + ' ' + str(recurso.get('resourceTypeGeneral', ''))).lower()
        tipo = ('preprint' if 'preprint' in clase or 'arxiv' in str(meta.get('publisher', '')).lower()
                else 'tesis' if 'dissertation' in clase else 'articulo' if 'journalarticle' in clase else 'otro')
        return _limpiar_registro({
            'titulo': titulo,
            'autores': autores,
            'anio': meta.get('publicationYear'),
            'tipo': tipo,
            'fuente': meta.get('publisher'),
            'doi': doi,
            'enlace': f'https://doi.org/{doi}',
        })

    raise ErrorImportacion('No encontramos metadatos para ese DOI en Crossref ni en DataCite.')


def _titulo_clave(titulo, anio):
    return (re.sub(r'\W+', '', str(titulo or '').casefold()), anio)


def previsualizar(registros):
    """Recalcula duplicados también en la confirmación; nunca sobrescribe registros."""
    existentes = list(Publicacion.objects.values('doi', 'titulo', 'anio'))
    doies = set()
    titulos = set()
    for row in existentes:
        try:
            if row['doi']:
                doies.add(normalizar_doi(row['doi']))
        except ErrorImportacion:
            pass
        titulos.add(_titulo_clave(row['titulo'], row['anio']))

    vistos_doi = set()
    vistos_titulo = set()
    vista = []
    for registro in registros:
        row = dict(registro)
        doi = row.get('doi') or ''
        titulo = _titulo_clave(row.get('titulo'), row.get('anio'))
        if row.get('error'):
            row['estado'] = 'revisar'
            row['motivo'] = row['error']
        elif (doi and (doi in doies or doi in vistos_doi)) or titulo in vistos_titulo:
            row['estado'] = 'duplicado'
            row['motivo'] = 'DOI o referencia repetida.'
        elif titulo in titulos:
            row['estado'] = 'duplicado' if not doi else 'revisar'
            row['motivo'] = 'Ya existe una publicación con el mismo título y año; revisa antes de registrarla.'
        else:
            row['estado'] = 'nuevo'
            row['motivo'] = ''
        vista.append(row)
        if not row.get('error'):
            if doi:
                vistos_doi.add(doi)
            vistos_titulo.add(titulo)
    return vista
