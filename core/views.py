
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .data import AREAS, PUBLICATIONS
from .models import Investigador, Publicacion, Proyecto, Noticia, Evento


def style_of(request):
    style = request.GET.get('estilo', 'a')
    return style if style in {'a', 'b'} else 'a'


def context(request, **extras):
    return {
        'estilo': style_of(request),
        'areas': AREAS,
        'publications': PUBLICATIONS,
        **extras
    }





def home(request):
    template = 'core/home_a.html' if style_of(request) == 'a' else 'core/home_b.html'

    return render(request, template, context(
        request,
        ultimas_publicaciones=Publicacion.objects.all()[:3],
        ultimas_noticias=Noticia.objects.all()[:2],
        proximos_eventos=Evento.objects.filter(
            fecha_hora__gte=timezone.now()
        ).order_by('fecha_hora')[:2]
    ))





def publications(request):
    return render(request, 'core/list.html', context(
        request,
        section='publicaciones',
        title='Publicaciones',
        subtitle='Producción académica del laboratorio.',
        publications=Publicacion.objects.all()
    ))



def team(request):
    return render(request, 'core/list.html', context(
        request,
        section='equipo',
        title='Equipo',
        subtitle='Integrantes del laboratorio.',
        members=Investigador.objects.all()
    ))


def member_profile(request, slug):
    member = get_object_or_404(Investigador, slug=slug)
    return render(request, 'core/profile.html', context(
        request,
        member=member,
        title=str(member)
    ))


def projects(request):
    return render(request, 'core/list.html', context(
        request,
        section='proyectos',
        title='Proyectos',
        subtitle='Proyectos de investigación del laboratorio.',
        proyectos=Proyecto.objects.all()
    ))
    

def project_detail(request, slug):
    proyecto = get_object_or_404(Proyecto, slug=slug)

    return render(request, 'core/project.html', context(
        request,
        title=proyecto.titulo,
        proyecto=proyecto
    ))





def news(request):
    return render(request, 'core/list.html', context(
        request,
        section='noticias',
        title='Noticias',
        subtitle='Actividades y novedades del laboratorio.',
        noticias=Noticia.objects.all()
    ))


def news_detail(request, slug):
    noticia = get_object_or_404(Noticia, slug=slug)

    return render(request, 'core/news_detail.html', context(
        request,
        title=noticia.titulo,
        noticia=noticia
    ))



def agenda(request):
    ahora = timezone.now()

    return render(request, 'core/list.html', context(
        request,
        section='agenda',
        title='Agenda científica',
        subtitle='Eventos y actividades académicas del laboratorio.',
        proximos=Evento.objects.filter(
            fecha_hora__gte=ahora
        ),
        anteriores=Evento.objects.filter(
            fecha_hora__lt=ahora
        ).order_by('-fecha_hora')
    ))


def event_detail(request, slug):
    evento = get_object_or_404(Evento, slug=slug)

    return render(request, 'core/event_detail.html', context(
        request,
        title=evento.titulo,
        evento=evento
    ))
