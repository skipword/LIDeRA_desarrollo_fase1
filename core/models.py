from datetime import timedelta, timezone as datetime_timezone
from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class Linea(models.Model):
    """Línea científica compartida por investigadores, proyectos y contenidos."""
    nombre = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    resumen = models.CharField(max_length=100, help_text='Nombre abreviado para la órbita del inicio.')
    descripcion = models.TextField()
    color = models.CharField(
        max_length=7, default='#4cc9e8',
        validators=[RegexValidator(r'^#[0-9a-fA-F]{6}$', 'Usa un color hexadecimal de seis dígitos, por ejemplo #4cc9e8.')],
        help_text='Color hexadecimal utilizado por las etiquetas, filtros y órbita.',
    )
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['orden', 'nombre']
        verbose_name = 'Línea de investigación'
        verbose_name_plural = 'Líneas de investigación'

    def __str__(self):
        return self.nombre

    @property
    def color_tinta(self):
        """Versión más oscura para etiquetas sobre fondos claros."""
        try:
            channels = [int(self.color[i:i + 2], 16) for i in (1, 3, 5)]
        except (ValueError, TypeError):
            return '#245971'
        return '#' + ''.join(f'{round(value * .58):02x}' for value in channels)


class Investigador(models.Model):
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=200)
    biografia = models.TextField(blank=True)
    especializacion = models.CharField(max_length=250, blank=True)
    lineas = models.ManyToManyField(Linea, related_name='investigadores', blank=True)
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
            ('preprint', 'Preprint'),
            ('otro', 'Otro'),
        ],
        default='articulo',
    )
    lineas = models.ManyToManyField(Linea, related_name='publicaciones', blank=True)
    fuente = models.CharField(max_length=200, blank=True)
    doi = models.CharField(max_length=150, blank=True)
    enlace = models.URLField(blank=True)
    investigadores = models.ManyToManyField(
        Investigador, related_name='publicaciones', blank=True,
    )

    class Meta:
        ordering = ['-anio', 'titulo']
        verbose_name_plural = 'Publicaciones'

    def __str__(self):
        return self.titulo

    @property
    def doi_url(self):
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
    lineas = models.ManyToManyField(Linea, related_name='proyectos', blank=True)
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
    TIPOS = [
        ('congreso', 'Congreso'),
        ('conferencia', 'Conferencia'),
        ('escuela', 'Escuela'),
        ('taller', 'Taller'),
        ('seminario', 'Seminario'),
        ('otro', 'Otro'),
    ]
    MODALIDADES = [
        ('pendiente', 'Por confirmar'),
        ('presencial', 'Presencial'),
        ('virtual', 'Virtual'),
        ('hibrida', 'Híbrida'),
    ]
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    fecha_hora = models.DateTimeField()
    fecha_fin = models.DateTimeField(null=True, blank=True)
    tipo = models.CharField(max_length=16, choices=TIPOS, default='otro')
    modalidad = models.CharField(max_length=12, choices=MODALIDADES, default='pendiente')
    lineas = models.ManyToManyField(Linea, related_name='eventos', blank=True)
    participantes = models.ManyToManyField(
        Investigador, related_name='eventos', blank=True,
    )
    descripcion = models.TextField(blank=True)
    lugar = models.CharField(max_length=200, blank=True)
    enlace = models.URLField(blank=True)

    class Meta:
        ordering = ['fecha_hora']

    def __str__(self):
        return self.titulo

    def clean(self):
        super().clean()
        if self.fecha_fin and self.fecha_hora and self.fecha_fin <= self.fecha_hora:
            raise ValidationError({'fecha_fin': 'La fecha de finalización debe ser posterior al inicio.'})

    @property
    def fin_calendario(self):
        """En calendarios, un evento sin hora final dura por defecto una hora."""
        if self.fecha_fin and self.fecha_fin > self.fecha_hora:
            return self.fecha_fin
        return self.fecha_hora + timedelta(hours=1)

    @property
    def google_calendar_url(self):
        def en_utc(fecha):
            if timezone.is_naive(fecha):
                fecha = timezone.make_aware(fecha, timezone.get_current_timezone())
            return fecha.astimezone(datetime_timezone.utc).strftime('%Y%m%dT%H%M%SZ')

        detalles = self.descripcion or 'Evento académico de LIDeRA.'
        if self.enlace:
            detalles = f'{detalles}\nMás información: {self.enlace}'
        return 'https://calendar.google.com/calendar/render?' + urlencode({
            'action': 'TEMPLATE',
            'text': self.titulo,
            'dates': f'{en_utc(self.fecha_hora)}/{en_utc(self.fin_calendario)}',
            'details': detalles,
            'location': self.lugar,
        })
