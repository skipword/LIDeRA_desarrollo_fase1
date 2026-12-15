from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0005_evento'),
    ]

    operations = [
        migrations.AddField(
            model_name='investigador',
            name='especializacion',
            field=models.CharField(blank=True, max_length=250),
        ),
        migrations.AddField(
            model_name='investigador',
            name='foto',
            field=models.ImageField(blank=True, upload_to='investigadores/'),
        ),
        migrations.AddField(
            model_name='proyecto',
            name='imagen',
            field=models.ImageField(blank=True, upload_to='proyectos/'),
        ),
        migrations.AddField(
            model_name='noticia',
            name='imagen',
            field=models.ImageField(blank=True, upload_to='noticias/'),
        ),
    ]
