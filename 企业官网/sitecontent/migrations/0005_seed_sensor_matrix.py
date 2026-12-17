from django.db import migrations

from sitecontent.defaults import DEFAULT_SENSOR_MATRIX


def seed_sensor_matrix(apps, schema_editor):
    SensorMatrixItem = apps.get_model('sitecontent', 'SensorMatrixItem')
    if not SensorMatrixItem.objects.exists():
        for item in DEFAULT_SENSOR_MATRIX:
            SensorMatrixItem.objects.create(**item)


class Migration(migrations.Migration):

    dependencies = [
        ('sitecontent', '0004_sensormatrixitem'),
    ]

    operations = [
        migrations.RunPython(seed_sensor_matrix, migrations.RunPython.noop),
    ]
