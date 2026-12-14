# Fase 1: definición de navegación y diseño.
# Los modelos de Investigador, Publicación, Proyecto, Noticia y Evento se crearán
# en Fase 2, cuando se apruebe el esquema de datos y sus relaciones.

from django.db import models


class Investigador(models.Model):
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=200)
    biografia = models.TextField(blank=True)
    google_scholar = models.URLField(blank=True)
    orcid = models.URLField(blank=True)
    correo = models.EmailField(blank=True)

    class Meta:
        ordering = ['apellidos', 'nombres']

    def __str__(self):
        return f'{self.nombres} {self.apellidos}'



class Publicacion(models.Model):
    titulo = models.CharField(max_length=300)
    autores = models.TextField()
    anio = models.PositiveSmallIntegerField()

    tipo = models.CharField(
        max_length=20,
        choices=[
            ('articulo', 'Artículo'),
            ('ponencia', 'Ponencia'),
            ('tesis', 'Tesis'),
            ('otro', 'Otro'),
        ],
        default='articulo'
    )

    fuente = models.CharField(max_length=200, blank=True)
    doi = models.CharField(max_length=150, blank=True)
    enlace = models.URLField(blank=True)

    investigadores = models.ManyToManyField(
        Investigador,
        related_name='publicaciones',
        blank=True
    )

    class Meta:
        ordering = ['-anio', 'titulo']
        verbose_name_plural = 'Publicaciones'

    def __str__(self):
        return self.titulo


class Proyecto(models.Model):
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    descripcion = models.TextField()
    enlace = models.URLField(blank=True)

    class Meta:
        ordering = ['titulo']

    def __str__(self):
        return self.titulo



from django.utils import timezone


class Noticia(models.Model):
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    contenido = models.TextField()
    fecha = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['-fecha', '-id']

    def __str__(self):
        return self.titulo


class Evento(models.Model):
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    fecha_hora = models.DateTimeField()
    descripcion = models.TextField(blank=True)
    lugar = models.CharField(max_length=200, blank=True)
    enlace = models.URLField(blank=True)

    class Meta:
        ordering = ['fecha_hora']

    def __str__(self):
        return self.titulo
