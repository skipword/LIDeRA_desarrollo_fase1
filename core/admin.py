
from django.contrib import admin

from .models import Evento, Investigador, Linea, Noticia, Proyecto, Publicacion


@admin.register(Linea)
class LineaAdmin(admin.ModelAdmin):
    list_display = ('orden', 'nombre', 'slug', 'resumen', 'color')
    list_display_links = ('nombre',)
    list_editable = ('orden',)
    search_fields = ('nombre', 'resumen', 'descripcion')
    ordering = ('orden', 'nombre')
    prepopulated_fields = {'slug': ('nombre',)}


class LineasAdminMixin:
    @admin.display(description='Líneas')
    def mostrar_lineas(self, obj):
        return ', '.join(linea.nombre for linea in obj.lineas.all()) or 'Sin asignar'

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('lineas')


@admin.register(Investigador)
class InvestigadorAdmin(LineasAdminMixin, admin.ModelAdmin):
    list_display = ('apellidos', 'nombres', 'mostrar_lineas', 'correo')
    search_fields = ('nombres', 'apellidos')
    list_filter = ('lineas',)
    filter_horizontal = ('lineas',)
    prepopulated_fields = {'slug': ('nombres', 'apellidos')}


@admin.register(Publicacion)
class PublicacionAdmin(LineasAdminMixin, admin.ModelAdmin):
    list_display = ('titulo', 'anio', 'tipo', 'mostrar_lineas')
    search_fields = ('titulo', 'autores', 'doi')
    list_filter = ('anio', 'tipo', 'lineas')
    filter_horizontal = ('investigadores', 'lineas')


@admin.register(Proyecto)
class ProyectoAdmin(LineasAdminMixin, admin.ModelAdmin):
    list_display = ('titulo', 'mostrar_lineas')
    search_fields = ('titulo',)
    list_filter = ('lineas',)
    filter_horizontal = ('lineas',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}


@admin.register(Evento)
class EventoAdmin(LineasAdminMixin, admin.ModelAdmin):
    list_display = (
        'titulo',
        'fecha_hora',
        'fecha_fin',
        'tipo',
        'modalidad',
        'mostrar_lineas',
    )
    list_filter = ('tipo', 'modalidad', 'lineas')
    filter_horizontal = ('participantes', 'lineas')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}
