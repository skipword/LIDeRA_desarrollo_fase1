from django.contrib import admin, messages
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse

from .forms_importacion import ImportacionPublicacionesForm
from .importacion_publicaciones import (
    ErrorImportacion, leer_bibtex, obtener_por_doi, previsualizar,
)
from .models import Evento, Investigador, Linea, Noticia, Proyecto, Publicacion

SALT_IMPORTACION = 'lidera.importacion.publicaciones.v1'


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
    change_list_template = 'admin/core/publicacion/change_list.html'

    def get_urls(self):
        urls_personales = [
            path('importar/', self.admin_site.admin_view(self.importar_view), name='core_publicacion_importar'),
        ]
        return urls_personales + super().get_urls()

    def importar_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied

        form = ImportacionPublicacionesForm()
        preview = None
        token = ''
        if request.method == 'POST' and request.POST.get('paso') == 'confirmar':
            try:
                firmado = signing.loads(
                    request.POST.get('token', ''), salt=SALT_IMPORTACION, max_age=15 * 60,
                )
                if not isinstance(firmado, dict) or not isinstance(firmado.get('registros'), list):
                    raise signing.BadSignature('Datos de importación incorrectos.')
                registros = firmado['registros']
                if len(registros) > 60:
                    raise signing.BadSignature('Demasiadas referencias.')
                lineas_ids = firmado.get('lineas', [])
                lineas = list(Linea.objects.filter(pk__in=lineas_ids))
                if len(lineas) != len(set(lineas_ids)):
                    raise signing.BadSignature('Las líneas seleccionadas ya no existen.')
                guardadas = 0
                omitidas = 0
                with transaction.atomic():
                    for row in previsualizar(registros):
                        if row['estado'] != 'nuevo':
                            omitidas += 1
                            continue
                        fields = {key: row[key] for key in ('titulo', 'autores', 'anio', 'tipo', 'fuente', 'doi', 'enlace')}
                        publicacion = Publicacion(**fields)
                        publicacion.full_clean()
                        publicacion.save()
                        if lineas:
                            publicacion.lineas.set(lineas)
                        guardadas += 1
                self.message_user(
                    request, f'Importación terminada: {guardadas} publicaciones registradas y {omitidas} omitidas.',
                    level=messages.SUCCESS,
                )
                return HttpResponseRedirect(reverse('admin:core_publicacion_changelist'))
            except (signing.BadSignature, signing.SignatureExpired):
                self.message_user(request, 'La vista previa expiró o fue modificada. Vuelve a importar el archivo o DOI.', level=messages.ERROR)
            except (ValidationError, IntegrityError, KeyError, TypeError, ValueError) as exc:
                # Ningún registro queda guardado si ocurre un error de validación.
                self.message_user(request, f'No se pudo confirmar la importación: {exc}', level=messages.ERROR)

        elif request.method == 'POST' and request.POST.get('paso') == 'previsualizar':
            form = ImportacionPublicacionesForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    if form.cleaned_data['archivo_bib']:
                        registros = leer_bibtex(form.cleaned_data['archivo_bib'])
                    else:
                        registros = [obtener_por_doi(form.cleaned_data['doi'])]
                    preview = previsualizar(registros)
                    token = signing.dumps({
                        'registros': registros,
                        'lineas': list(form.cleaned_data['lineas'].values_list('pk', flat=True)),
                    }, salt=SALT_IMPORTACION, compress=True)
                except ErrorImportacion as exc:
                    form.add_error(None, str(exc))

        datos = {
            **self.admin_site.each_context(request),
            'title': 'Importar publicaciones (BibTeX o DOI)',
            'opts': self.model._meta,
            'form': form,
            'preview': preview,
            'token': token,
            'nuevas': sum(1 for item in (preview or []) if item['estado'] == 'nuevo'),
            'duplicadas': sum(1 for item in (preview or []) if item['estado'] == 'duplicado'),
            'revisar': sum(1 for item in (preview or []) if item['estado'] == 'revisar'),
        }
        return TemplateResponse(request, 'admin/core/publicacion/importar.html', datos)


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
    list_display = ('titulo', 'fecha_hora', 'fecha_fin', 'tipo', 'modalidad', 'mostrar_lineas')
    list_filter = ('tipo', 'modalidad', 'lineas')
    filter_horizontal = ('participantes', 'lineas')
    search_fields = ('titulo',)
    prepopulated_fields = {'slug': ('titulo',)}
