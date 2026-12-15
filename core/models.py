from django.db import models
from django.utils import timezone


class Investigador(models.Model):
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=200)
    biografia = models.TextField(blank=True)
    especializacion = models.CharField(max_length=250, blank=True)
    foto = models.ImageField(upload_to='investigadores/', blank=True)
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
        default='articulo',
    )
    fuente = models.CharField(max_length=200, blank=True)
    doi = models.CharField(max_length=150, blank=True)
    enlace = models.URLField(blank=True)
    investigadores = models.ManyToManyField(
        Investigador,
        related_name='publicaciones',
        blank=True,
    )

    class Meta:
        ordering = ['-anio', 'titulo']
        verbose_name_plural = 'Publicaciones'

    def __str__(self):
        return self.titulo

    @property
    def doi_url(self):
        """Acepta un DOI simple o una URL DOI completa desde el administrador."""
        doi = self.doi.strip()
        for prefix in ('https://doi.org/', 'http://doi.org/', 'doi:'):
            if doi.lower().startswith(prefix):
                doi = doi[len(prefix):].strip()
                break
        return f'https://doi.org/{doi}' if doi else ''


class Proyecto(models.Model):
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to='proyectos/', blank=True)
    enlace = models.URLField(blank=True)

    class Meta:
        ordering = ['titulo']

    def __str__(self):
        return self.titulo


class Noticia(models.Model):
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    contenido = models.TextField()
    fecha = models.DateField(default=timezone.localdate)
    imagen = models.ImageField(upload_to='noticias/', blank=True)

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
