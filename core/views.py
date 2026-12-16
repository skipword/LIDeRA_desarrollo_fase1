from itertools import groupby

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .data import AREAS, LINEA_CHOICES
from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


def context(section, title, **extra):
    return {'section': section, 'title': title, 'areas': AREAS, **extra}


def home(request):
    return render(request, 'core/home.html', context(
        'inicio', 'Inicio',
        ultimas_publicaciones=Publicacion.objects.all()[:3],
        ultimas_noticias=Noticia.objects.all()[:3],
        proximos_eventos=Evento.objects.filter(fecha_hora__gte=timezone.now())[:3],
        total_publicaciones=Publicacion.objects.count(),
        total_investigadores=Investigador.objects.count(),
        total_proyectos=Proyecto.objects.count(),
    ))


def publications(request):
    base = Publicacion.objects.all()
    q = request.GET.get('q', '').strip()
    tipo = request.GET.get('tipo', '').strip()
    anio = request.GET.get('anio', '').strip()
    linea = request.GET.get('linea', '').strip()
    ordenar = request.GET.get('ordenar', 'recientes').strip()

    if q:
        base = base.filter(Q(titulo__icontains=q) | Q(autores__icontains=q) |
                           Q(fuente__icontains=q) | Q(doi__icontains=q))

    valid_types = dict(Publicacion._meta.get_field('tipo').choices)
    if tipo in valid_types:
        base = base.filter(tipo=tipo)
    else:
        tipo = ''

    valid_lines = dict(LINEA_CHOICES)
    if linea in valid_lines:
        base = base.filter(linea=linea)
    else:
        linea = ''

    years = list(Publicacion.objects.values_list('anio', flat=True).order_by('-anio').distinct())
    if anio.isdigit() and int(anio) in years:
        base = base.filter(anio=int(anio))
    else:
        anio = ''

    if ordenar == 'antiguas':
        base = base.order_by('anio', 'titulo')
    elif ordenar == 'titulo':
        base = base.order_by('titulo', '-anio')
    else:
        ordenar = 'recientes'
        base = base.order_by('-anio', 'titulo')

    pagina = Paginator(base, 15).get_page(request.GET.get('page'))
    counts_type = {x['tipo']: x['n'] for x in Publicacion.objects.values('tipo').annotate(n=Count('id'))}
    counts_line = {x['linea']: x['n'] for x in Publicacion.objects.values('linea').annotate(n=Count('id'))}
    query = request.GET.copy()
    query.pop('page', None)

    return render(request, 'core/publications.html', context(
        'publicaciones', 'Publicaciones', pagina=pagina,
        total=pagina.paginator.count,
        filters={'q': q, 'tipo': tipo, 'anio': anio, 'linea': linea, 'ordenar': ordenar},
        tipos=[{'value': key, 'label': label, 'count': counts_type.get(key, 0)} for key, label in valid_types.items()],
        lineas=[{'value': key, 'label': label, 'count': counts_line.get(key, 0)} for key, label in LINEA_CHOICES],
        anios=years, page_query=query.urlencode(),
    ))


def team(request):
    q = request.GET.get('q', '').strip()
    qs = Investigador.objects.prefetch_related('publicaciones')
    if q:
        qs = qs.filter(Q(nombres__icontains=q) | Q(apellidos__icontains=q))
    members = sorted(qs, key=lambda x: (x.apellidos.casefold(), x.nombres.casefold()))
    groups = [
        {'letra': letter, 'miembros': list(group)}
        for letter, group in groupby(members, lambda x: x.apellidos[:1].upper() or '#')
    ]
    return render(request, 'core/team.html', context(
        'equipo', 'Equipo', grupos=groups, miembros=members, total=len(members), q=q,
    ))


def member_profile(request, slug):
    miembro = get_object_or_404(Investigador.objects.prefetch_related('publicaciones'), slug=slug)
    return render(request, 'core/profile.html', context('equipo', str(miembro), member=miembro))


def projects(request):
    linea = request.GET.get('linea', '')
    if linea not in dict(LINEA_CHOICES):
        linea = ''
    qs = Proyecto.objects.filter(linea=linea) if linea else Proyecto.objects.all()
    return render(request, 'core/projects.html', context(
        'proyectos', 'Proyectos', proyectos=qs,
        total=qs.count(), linea=linea,
    ))


def project_detail(request, slug):
    proyecto = get_object_or_404(Proyecto, slug=slug)
    return render(request, 'core/project.html', context('proyectos', proyecto.titulo, proyecto=proyecto))


def news(request):
    noticias = list(Noticia.objects.all())
    return render(request, 'core/news.html', context(
        'noticias', 'Noticias', destacada=noticias[0] if noticias else None,
        noticias=noticias[1:],
    ))


def news_detail(request, slug):
    noticia = get_object_or_404(Noticia, slug=slug)
    return render(request, 'core/news_detail.html', context('noticias', noticia.titulo, noticia=noticia))


def agenda(request):
    ahora = timezone.now()
    return render(request, 'core/agenda.html', context(
        'agenda', 'Agenda',
        proximos=Evento.objects.filter(fecha_hora__gte=ahora),
        anteriores=Evento.objects.filter(fecha_hora__lt=ahora).order_by('-fecha_hora')[:12],
    ))


def event_detail(request, slug):
    evento = get_object_or_404(Evento, slug=slug)
    return render(request, 'core/event_detail.html', context('agenda', evento.titulo, evento=evento))
