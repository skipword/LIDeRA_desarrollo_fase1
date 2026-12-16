# Agenda científica: campos opcionales sobre los eventos actuales.
from django.db import migrations, models

LINEA_CHOICES = [
    ('clima', 'Clima espacial'),
    ('muo', 'Muografía'),
    ('suelo', 'Humedad del suelo'),
    ('inst', 'Instrumentación y tecnologías de detección'),
    ('sim', 'Entornos de simulación de alto rendimiento'),
]


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0007_lineas_publicaciones_proyectos'),
    ]

    operations = [
        migrations.AddField(
            model_name='evento',
            name='fecha_fin',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='evento',
            name='tipo',
            field=models.CharField(choices=[
                ('congreso', 'Congreso'), ('conferencia', 'Conferencia'),
                ('escuela', 'Escuela'), ('taller', 'Taller'),
                ('seminario', 'Seminario'), ('otro', 'Otro'),
            ], default='otro', max_length=16),
        ),
        migrations.AddField(
            model_name='evento',
            name='modalidad',
            field=models.CharField(choices=[
                ('pendiente', 'Por confirmar'),
                ('presencial', 'Presencial'), ('virtual', 'Virtual'),
                ('hibrida', 'Híbrida'),
            ], default='pendiente', max_length=12),
        ),
        migrations.AddField(
            model_name='evento',
            name='linea',
            field=models.CharField(blank=True, choices=LINEA_CHOICES, max_length=12),
        ),
        migrations.AddField(
            model_name='evento',
            name='participantes',
            field=models.ManyToManyField(blank=True, related_name='eventos', to='core.investigador'),
        ),
    ]
