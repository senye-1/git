from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .feedback_export import export_feedback_csv
from .models import Feedback


@receiver(post_save, sender=Feedback, dispatch_uid='feedback_csv_on_save')
def feedback_saved(sender, instance, **kwargs):
    export_feedback_csv()


@receiver(post_delete, sender=Feedback, dispatch_uid='feedback_csv_on_delete')
def feedback_deleted(sender, instance, **kwargs):
    export_feedback_csv()
