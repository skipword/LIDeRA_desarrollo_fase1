from django.urls import path
from . import views

app_name = 'core'
urlpatterns = [
    path('', views.home, name='home'),
    path('publicaciones/', views.publications, name='publicaciones'),
    path('equipo/', views.team, name='equipo'),
    path('equipo/<slug:slug>/', views.member_profile, name='perfil'),
    path('proyectos/', views.projects, name='proyectos'),
    path('noticias/', views.news, name='noticias'),
    path('noticias/<slug:slug>/', views.news_detail, name='noticia'),
    path('agenda/', views.agenda, name='agenda'),
    path('agenda/<slug:slug>/', views.event_detail, name='evento'),
    path('proyectos/<slug:slug>/', views.project_detail, name='proyecto'),
    
]
