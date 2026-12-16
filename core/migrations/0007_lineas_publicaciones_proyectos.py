from django.db import migrations, models


LINEAS = [
    ('clima', 'Clima espacial'),
    ('muo', 'Muografía'),
    ('suelo', 'Humedad del suelo'),
    ('inst', 'Instrumentación y tecnologías de detección'),
    ('sim', 'Entornos de simulación de alto rendimiento'),
]


class Migration(migrations.Migration):
    dependencies = [('core', '0006_mejoras_visuales')]

    operations = [
        migrations.AddField(
            model_name='publicacion', name='linea',
            field=models.CharField(blank=True, choices=LINEAS, max_length=12),
        ),
        migrations.AddField(
            model_name='proyecto', name='linea',
            field=models.CharField(blank=True, choices=LINEAS, max_length=12),
        ),
        migrations.AlterField(
            model_name='publicacion', name='tipo',
            field=models.CharField(
                choices=[('articulo', 'Artículo'), ('ponencia', 'Ponencia'), ('tesis', 'Tesis'), ('preprint', 'Preprint'), ('otro', 'Otro')],
                default='articulo', max_length=20,
            ),
        ),
    ]
