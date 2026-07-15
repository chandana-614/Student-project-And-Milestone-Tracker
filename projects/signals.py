from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Evaluation, Notification
from accounts.models import User

@receiver(post_save, sender=Evaluation)
def notify_coordinator(sender, instance, created, **kwargs):
    """
    Bonus Feature: Signal Notification
    Emails/Notifies the coordinator when a guide submits an evaluation.
    """
    # Check if the guide just submitted their initial evaluation (rating/comments present, but not yet approved by coord)
    if instance.guide_rating is not None and not instance.coordinator_approval:
        # We only want to trigger this if it's the first time the guide submits,
        # or we could just notify them that it's pending.
        # To avoid spamming on every save, checking 'created' or a specific state is better.
        # For simplicity, we notify approved coordinators when an evaluation exists and lacks approval.
        
        # We should ideally only send this once. A simple way is to check if it was just created
        # or if we add an 'is_submitted' flag. Since the Guide explicitly creates/saves it, we notify here.
        if created:
            coordinators = User.objects.filter(role=User.Role.COORDINATOR)
            for coord in coordinators:
                if hasattr(coord, 'coordinator_profile') and coord.coordinator_profile.is_approved:
                    Notification.objects.create(
                        recipient=coord,
                        notification_type='EVALUATION_ALERT',
                        title='New Team Evaluation Submitted',
                        message=f"Guide {instance.team.guide.get_full_name()} has submitted an evaluation for team '{instance.team.title}'. Pending your approval."
                    )
