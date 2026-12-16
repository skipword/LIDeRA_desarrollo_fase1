from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('core', '0009_modelo_linea_datos')]

    operations = [
        migrations.RemoveField(model_name='publicacion', name='linea'),
        migrations.RemoveField(model_name='proyecto', name='linea'),
        migrations.RemoveField(model_name='evento', name='linea'),
    ]
