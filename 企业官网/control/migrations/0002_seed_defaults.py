from datetime import datetime, time

from django.db import migrations
from django.utils import timezone

from control.defaults import DEFAULT_CONTROL_LOGS


def seed_default_logs(apps, schema_editor):
    ControlLog = apps.get_model('control', 'ControlLog')
    if ControlLog.objects.exists():
        return
    today = timezone.localdate()
    for item in DEFAULT_CONTROL_LOGS:
        hour, minute = item['at']
        created_at = timezone.make_aware(datetime.combine(today, time(hour, minute)))
        ControlLog.objects.create(
            log_type=item['log_type'],
            text=item['text'],
            created_at=created_at,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('control', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_default_logs, migrations.RunPython.noop),
    ]
