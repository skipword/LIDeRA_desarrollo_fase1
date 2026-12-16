from django.db import migrations, models
import django.core.validators


COLORES = {
    'clima': '#f0b245',
    'muo': '#4cc9e8',
    'suelo': '#6cc784',
    'inst': '#a48bff',
    'sim': '#6f9bff',
}


def copiar_lineas(apps, schema_editor):
    # Importar solo al ejecutar: AREAS es el catálogo histórico del proyecto.
    from core.data import AREAS

    Linea = apps.get_model('core', 'Linea')
    nuevas = {}
    for orden, area in enumerate(AREAS, 1):
        linea, _ = Linea.objects.using(schema_editor.connection.alias).update_or_create(
            slug=area['code'],
            defaults={
                'nombre': area['name'],
                'resumen': area['short'],
                'descripcion': area['descripcion'],
                'color': COLORES[area['code']],
                'orden': orden,
            },
        )
        nuevas[area['code']] = linea

    # Cada registro podía tener como máximo una línea en CharField.
    # Se copia esa relación sin tocar título, personas, fotos ni otros datos.
    for nombre in ('Publicacion', 'Proyecto', 'Evento'):
        Modelo = apps.get_model('core', nombre)
        for objeto in Modelo.objects.using(schema_editor.connection.alias).exclude(linea='').iterator():
            if objeto.linea in nuevas:
                objeto.lineas.add(nuevas[objeto.linea])
    # No inferimos las líneas de Investigador desde 'especializacion': sería inventar datos.


def revertir_lineas(apps, schema_editor):
    for nombre in ('Publicacion', 'Proyecto', 'Evento'):
        Modelo = apps.get_model('core', nombre)
        for objeto in Modelo.objects.using(schema_editor.connection.alias).iterator():
            primera = objeto.lineas.order_by('orden', 'pk').first()
            objeto.linea = primera.slug if primera else ''
            objeto.save(update_fields=['linea'], using=schema_editor.connection.alias)


class Migration(migrations.Migration):
    dependencies = [('core', '0008_agenda_cientifica')]

    operations = [
        migrations.CreateModel(
            name='Linea',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150, unique=True)),
                ('slug', models.SlugField(max_length=50, unique=True)),
                ('resumen', models.CharField(help_text='Nombre abreviado para la órbita del inicio.', max_length=100)),
                ('descripcion', models.TextField()),
                ('color', models.CharField(
                    default='#4cc9e8', max_length=7,
                    validators=[django.core.validators.RegexValidator(
                        '^#[0-9a-fA-F]{6}$', 'Usa un color hexadecimal de seis dígitos, por ejemplo #4cc9e8.'
                    )],
                    help_text='Color hexadecimal utilizado por las etiquetas, filtros y órbita.',
                )),
                ('orden', models.PositiveSmallIntegerField(default=0)),
            ],
            options={
                'ordering': ['orden', 'nombre'],
                'verbose_name': 'Línea de investigación',
                'verbose_name_plural': 'Líneas de investigación',
            },
        ),
        migrations.AddField(
            model_name='investigador', name='lineas',
            field=models.ManyToManyField(blank=True, related_name='investigadores', to='core.linea'),
        ),
        migrations.AddField(
            model_name='publicacion', name='lineas',
            field=models.ManyToManyField(blank=True, related_name='publicaciones', to='core.linea'),
        ),
        migrations.AddField(
            model_name='proyecto', name='lineas',
            field=models.ManyToManyField(blank=True, related_name='proyectos', to='core.linea'),
        ),
        migrations.AddField(
            model_name='evento', name='lineas',
            field=models.ManyToManyField(blank=True, related_name='eventos', to='core.linea'),
        ),
        migrations.RunPython(copiar_lineas, revertir_lineas),
    ]
