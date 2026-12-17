from django.db import migrations

from control.defaults import DEFAULT_CONTROL_DEVICES


def seed_default_devices(apps, schema_editor):
    DeviceState = apps.get_model('control', 'DeviceState')
    for item in DEFAULT_CONTROL_DEVICES:
        DeviceState.objects.get_or_create(
            device_key=item['device_key'],
            defaults={'name': item['name'], 'is_on': item['is_on']},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('control', '0003_devicestate'),
    ]

    operations = [
        migrations.RunPython(seed_default_devices, migrations.RunPython.noop),
    ]
