from django.contrib import admin
from .models import Evento, Investigador, Noticia, Proyecto, Publicacion


@admin.register(Investigador)
class InvestigadorAdmin(admin.ModelAdmin):
    list_display = ('nombres', 'apellidos', 'correo')
    search_fields = ('nombres', 'apellidos')
    prepopulated_fields = {'slug': ('nombres', 'apellidos')}


@admin.register(Publicacion)
class PublicacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'anio', 'tipo')
    search_fields = ('titulo', 'autores')
    list_filter = ('anio', 'tipo')
    filter_horizontal = ('investigadores',)


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha_hora', 'lugar')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}
