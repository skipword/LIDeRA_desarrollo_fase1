from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .data import AREAS
from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


def base_context(section, title, **extra):
    return {'section': section, 'title': title, **extra}


def home(request):
    return render(request, 'core/home.html', base_context(
        'inicio', 'Inicio',
        areas=AREAS,
        ultimas_publicaciones=Publicacion.objects.all()[:3],
        ultimas_noticias=Noticia.objects.all()[:2],
        proximos_eventos=Evento.objects.filter(
            fecha_hora__gte=timezone.now()
        )[:2],
        total_publicaciones=Publicacion.objects.count(),
        total_investigadores=Investigador.objects.count(),
        total_proyectos=Proyecto.objects.count(),
    ))


def publications(request):
    qs = Publicacion.objects.all()
    q = request.GET.get('q', '').strip()
    tipo = request.GET.get('tipo', '').strip()
    anio = request.GET.get('anio', '').strip()

    if q:
        qs = qs.filter(
            Q(titulo__icontains=q) | Q(autores__icontains=q) |
            Q(fuente__icontains=q) | Q(doi__icontains=q)
        )

    tipos = dict(Publicacion._meta.get_field('tipo').choices)
    if tipo in tipos:
        qs = qs.filter(tipo=tipo)
    else:
        tipo = ''

    anios = list(
        Publicacion.objects.order_by('-anio')
        .values_list('anio', flat=True).distinct()
    )
    if anio.isdigit() and int(anio) in anios:
        qs = qs.filter(anio=int(anio))
    else:
        anio = ''

    pagina = Paginator(qs, 10).get_page(request.GET.get('page'))
    return render(request, 'core/publications.html', base_context(
        'publicaciones', 'Publicaciones',
        pagina=pagina,
        total=pagina.paginator.count,
        filtros={'q': q, 'tipo': tipo, 'anio': anio},
        tipos=tipos.items(),
        anios=anios,
    ))


def team(request):
    q = request.GET.get('q', '').strip()
    miembros = Investigador.objects.prefetch_related('publicaciones')
    if q:
        miembros = miembros.filter(
            Q(nombres__icontains=q) | Q(apellidos__icontains=q)
        )
    return render(request, 'core/team.html', base_context(
        'equipo', 'Equipo', miembros=miembros, q=q,
    ))


def member_profile(request, slug):
    miembro = get_object_or_404(
        Investigador.objects.prefetch_related('publicaciones'), slug=slug
    )
    return render(request, 'core/profile.html', base_context(
        'equipo', str(miembro), member=miembro,
    ))


def projects(request):
    return render(request, 'core/projects.html', base_context(
        'proyectos', 'Proyectos', proyectos=Proyecto.objects.all(),
    ))


def project_detail(request, slug):
    proyecto = get_object_or_404(Proyecto, slug=slug)
    return render(request, 'core/project.html', base_context(
        'proyectos', proyecto.titulo, proyecto=proyecto,
    ))


def news(request):
    noticias = list(Noticia.objects.all())
    return render(request, 'core/news.html', base_context(
        'noticias', 'Noticias',
        destacada=noticias[0] if noticias else None,
        noticias=noticias[1:],
    ))


def news_detail(request, slug):
    noticia = get_object_or_404(Noticia, slug=slug)
    return render(request, 'core/news_detail.html', base_context(
        'noticias', noticia.titulo, noticia=noticia,
    ))


def agenda(request):
    ahora = timezone.now()
    return render(request, 'core/agenda.html', base_context(
        'agenda', 'Agenda',
        proximos=Evento.objects.filter(fecha_hora__gte=ahora),
        anteriores=Evento.objects.filter(fecha_hora__lt=ahora)
        .order_by('-fecha_hora')[:8],
    ))


def event_detail(request, slug):
    evento = get_object_or_404(Evento, slug=slug)
    return render(request, 'core/event_detail.html', base_context(
        'agenda', evento.titulo, evento=evento,
    ))
