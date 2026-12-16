from django.contrib import admin
from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


@admin.register(Investigador)
class InvestigadorAdmin(admin.ModelAdmin):
    list_display = ('apellidos', 'nombres', 'correo')
    search_fields = ('nombres', 'apellidos')
    prepopulated_fields = {'slug': ('nombres', 'apellidos')}


@admin.register(Publicacion)
class PublicacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'anio', 'tipo', 'linea')
    search_fields = ('titulo', 'autores', 'doi')
    list_filter = ('anio', 'tipo', 'linea')
    filter_horizontal = ('investigadores',)


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'linea')
    search_fields = ('titulo',)
    list_filter = ('linea',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha_hora', 'fecha_fin', 'tipo', 'modalidad', 'linea')
    list_filter = ('tipo', 'modalidad', 'linea')
    filter_horizontal = ('participantes',)
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}
