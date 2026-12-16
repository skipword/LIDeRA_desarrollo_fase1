from datetime import date, timezone as datetime_timezone
from itertools import groupby

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Evento, Investigador, Linea, Noticia, Proyecto, Publicacion


def context(section, title, **extra):
    # Los textos, orden y colores de la órbita siempre proceden de la base de datos.
    areas = [
        {
            'code': linea.slug,
            'name': linea.nombre,
            'short': linea.resumen,
            'descripcion': linea.descripcion,
            'color': linea.color,
            'color_tinta': linea.color_tinta,
        }
        for linea in Linea.objects.all()
    ]
    return {'section': section, 'title': title, 'areas': areas, **extra}


def home(request):
    return render(request, 'core/home.html', context(
        'inicio', 'Inicio',
        ultimas_publicaciones=Publicacion.objects.prefetch_related('lineas')[:3],
        ultimas_noticias=Noticia.objects.all()[:3],
        proximos_eventos=Evento.objects.filter(
            Q(fecha_hora__gte=timezone.now()) | Q(fecha_fin__gte=timezone.now())
        ).order_by('fecha_hora')[:3],
        total_publicaciones=Publicacion.objects.count(),
        total_investigadores=Investigador.objects.count(),
        total_proyectos=Proyecto.objects.count(),
    ))


def publications(request):
    base = Publicacion.objects.prefetch_related('lineas')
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

    if linea and Linea.objects.filter(slug=linea).exists():
        base = base.filter(lineas__slug=linea)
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
    counts_type = {
        item['tipo']: item['n']
        for item in Publicacion.objects.values('tipo').annotate(n=Count('id'))
    }
    lineas = [
        {
            'value': item.slug,
            'label': item.nombre,
            'count': item.n,
            'color': item.color,
            'color_tinta': item.color_tinta,
        }
        for item in Linea.objects.annotate(n=Count('publicaciones', distinct=True))
    ]
    query = request.GET.copy()
    query.pop('page', None)

    return render(request, 'core/publications.html', context(
        'publicaciones', 'Publicaciones', pagina=pagina,
        total=pagina.paginator.count,
        filters={'q': q, 'tipo': tipo, 'anio': anio, 'linea': linea, 'ordenar': ordenar},
        tipos=[{'value': key, 'label': label, 'count': counts_type.get(key, 0)} for key, label in valid_types.items()],
        lineas=lineas, anios=years, page_query=query.urlencode(),
    ))


def team(request):
    q = request.GET.get('q', '').strip()
    qs = Investigador.objects.prefetch_related('publicaciones', 'lineas')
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
    miembro = get_object_or_404(
        Investigador.objects.prefetch_related('publicaciones', 'lineas'), slug=slug
    )
    return render(request, 'core/profile.html', context('equipo', str(miembro), member=miembro))


def projects(request):
    linea = request.GET.get('linea', '').strip()
    if linea and not Linea.objects.filter(slug=linea).exists():
        linea = ''
    qs = Proyecto.objects.prefetch_related('lineas')
    if linea:
        qs = qs.filter(lineas__slug=linea)
    return render(request, 'core/projects.html', context(
        'proyectos', 'Proyectos', proyectos=qs,
        total=qs.count(), linea=linea,
    ))


def project_detail(request, slug):
    proyecto = get_object_or_404(Proyecto.objects.prefetch_related('lineas'), slug=slug)
    return render(request, 'core/project.html', context('proyectos', proyecto.titulo, proyecto=proyecto))


def news(request):
    noticias = list(Noticia.objects.order_by('-fecha', '-id'))
    return render(request, 'core/news.html', context(
        'noticias', 'Noticias',
        destacada=noticias[0] if noticias else None,
        noticias=noticias[1:],
        total=len(noticias),
    ))


def news_detail(request, slug):
    noticia = get_object_or_404(Noticia, slug=slug)
    relacionadas = Noticia.objects.exclude(pk=noticia.pk).order_by('-fecha', '-id')[:3]
    return render(request, 'core/news_detail.html', context(
        'noticias', noticia.titulo, noticia=noticia, relacionadas=relacionadas,
    ))


def _eventos_activos(ahora):
    return Evento.objects.filter(Q(fecha_hora__gte=ahora) | Q(fecha_fin__gte=ahora))


def _agrupar_eventos(eventos):
    """Meses listos para la plantilla, en el orden de la consulta."""
    def mes_de(evento):
        local = timezone.localtime(evento.fecha_hora)
        return local.year, local.month

    return [
        {'mes': date(ano, mes, 1), 'eventos': list(grupo)}
        for (ano, mes), grupo in groupby(eventos, key=mes_de)
    ]


def agenda(request):
    ahora = timezone.now()
    estado = request.GET.get('estado', 'proximos')
    if estado not in ('proximos', 'pasados'):
        estado = 'proximos'
    tipo = request.GET.get('tipo', '').strip()
    linea = request.GET.get('linea', '').strip()
    if tipo not in dict(Evento.TIPOS):
        tipo = ''
    if linea and not Linea.objects.filter(slug=linea).exists():
        linea = ''

    base = Evento.objects.prefetch_related('participantes', 'lineas')
    if tipo:
        base = base.filter(tipo=tipo)
    if linea:
        base = base.filter(lineas__slug=linea)

    vigentes = base.filter(
        Q(fecha_hora__gte=ahora) | Q(fecha_fin__gte=ahora)
    ).order_by('fecha_hora', 'pk')
    pasados = base.filter(fecha_hora__lt=ahora).exclude(
        fecha_fin__gte=ahora
    ).order_by('-fecha_hora', '-pk')

    if estado == 'pasados':
        eventos = list(pasados)
        destacado = None
    else:
        eventos = list(vigentes)
        destacado = eventos[0] if eventos else None
        eventos = eventos[1:]

    return render(request, 'core/agenda.html', context(
        'agenda', 'Agenda',
        estado=estado, tipo=tipo, linea=linea,
        tipos=Evento.TIPOS,
        lineas=list(Linea.objects.values_list('slug', 'nombre')),
        grupos=_agrupar_eventos(eventos), destacado=destacado,
        total_vigentes=vigentes.count(), total_pasados=pasados.count(),
        total_filtrados=vigentes.count() if estado == 'proximos' else pasados.count(),
    ))


def event_detail(request, slug):
    evento = get_object_or_404(
        Evento.objects.prefetch_related('participantes', 'lineas'), slug=slug
    )
    return render(request, 'core/event_detail.html', context(
        'agenda', evento.titulo, evento=evento,
    ))


def _ical_utc(fecha):
    if timezone.is_naive(fecha):
        fecha = timezone.make_aware(fecha, timezone.get_current_timezone())
    return fecha.astimezone(datetime_timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def _ical_escape(valor):
    return str(valor).replace('\\', '\\\\').replace('\n', '\\n').replace(',', '\\,').replace(';', '\\;')


def _ical_fold(texto):
    """Pliega líneas a 75 octetos, compatible con RFC 5545."""
    lineas = []
    for linea in texto.split('\n'):
        fragmento = ''
        for letra in linea:
            if len((fragmento + letra).encode('utf-8')) > 75:
                lineas.append(fragmento)
                fragmento = ' ' + letra
            else:
                fragmento += letra
        lineas.append(fragmento)
    return '\r\n'.join(lineas) + '\r\n'


def event_ics(request, slug):
    evento = get_object_or_404(Evento, slug=slug)
    campos = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//LIDeRA//Agenda Cientifica//ES',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        'BEGIN:VEVENT',
        f'UID:lidera-evento-{evento.pk}@lidera',
        f'DTSTAMP:{_ical_utc(timezone.now())}',
        f'DTSTART:{_ical_utc(evento.fecha_hora)}',
        f'DTEND:{_ical_utc(evento.fin_calendario)}',
        f'SUMMARY:{_ical_escape(evento.titulo)}',
        f'DESCRIPTION:{_ical_escape(evento.descripcion)}',
        f'LOCATION:{_ical_escape(evento.lugar)}',
    ]
    if evento.enlace:
        campos.append(f'URL:{evento.enlace}')
    campos.extend(['END:VEVENT', 'END:VCALENDAR'])
    respuesta = HttpResponse(
        _ical_fold('\n'.join(campos)), content_type='text/calendar; charset=utf-8'
    )
    respuesta['Content-Disposition'] = f'attachment; filename="lidera-{evento.slug}.ics"'
    return respuesta
