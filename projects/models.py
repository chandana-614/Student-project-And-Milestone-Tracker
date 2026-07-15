from django.db import models
from accounts.models import User, StudentProfile

class ProjectTeam(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    leader = models.OneToOneField(User, on_delete=models.CASCADE, related_name='led_team', limit_choices_to={'role': User.Role.STUDENT})
    guide = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='guided_teams', limit_choices_to={'role': User.Role.GUIDE})
    
    class Status(models.TextChoices):
        PENDING_GUIDE_ASSIGNMENT = 'PENDING_GUIDE', 'Pending Guide Assignment'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        
    class Domain(models.TextChoices):
        AI_ML = 'AI_ML', 'AI & Machine Learning'
        IOT = 'IOT', 'Internet of Things (IoT)'
        WEB_DEV = 'WEB_DEV', 'Web Development'
        APP_DEV = 'APP_DEV', 'App Development'
        CYBERSEC = 'CYBERSEC', 'Cybersecurity'
        DATA_SCI = 'DATA_SCI', 'Data Science'
        OTHER = 'OTHER', 'Other CSE Domain'
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING_GUIDE_ASSIGNMENT)
    domain = models.CharField(max_length=50, choices=Domain.choices, default=Domain.OTHER)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class TeamJoinRequest(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='join_requests', limit_choices_to={'role': User.Role.STUDENT})
    team = models.ForeignKey(ProjectTeam, on_delete=models.CASCADE, related_name='join_requests')
    
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        REJECTED = 'REJECTED', 'Rejected'
        
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.student.username} -> {self.team.title} ({self.status})"

class Milestone(models.Model):
    class Stage(models.TextChoices):
        SYNOPSIS = 'SYNOPSIS', 'Synopsis'
        PHASE_1 = 'PHASE_1', 'Phase 1'
        PHASE_2 = 'PHASE_2', 'Phase 2'
        FINAL_REPORT = 'FINAL_REPORT', 'Final Report'
        PUBLICATION = 'PUBLICATION', 'Publication'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        APPROVED = 'APPROVED', 'Approved'
        REVISION_REQUESTED = 'REVISION', 'Revision Requested'

    team = models.ForeignKey(ProjectTeam, on_delete=models.CASCADE, related_name='milestones')
    stage = models.CharField(max_length=20, choices=Stage.choices)
    file = models.FileField(upload_to='milestones/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    deadline = models.DateTimeField(null=True, blank=True)
    guide_remarks = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('team', 'stage')

    def __str__(self):
        return f"{self.team.title} - {self.get_stage_display()}"

class IndividualMarks(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marks')
    team = models.ForeignKey(ProjectTeam, on_delete=models.CASCADE, related_name='marks')
    
    internal_marks = models.FloatField(default=0.0)
    viva_marks = models.FloatField(default=0.0)
    contribution_marks = models.FloatField(default=0.0)
    
    guide_remarks = models.TextField(blank=True)
    improvement_suggestions = models.TextField(blank=True)
    
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED_TO_COORDINATOR = 'SUBMITTED', 'Submitted to Coordinator'
        APPROVED = 'APPROVED', 'Approved'
        REVISION_REQUESTED = 'REVISION', 'Revision Requested'
        
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    @property
    def total_marks(self):
        return self.internal_marks + self.viva_marks + self.contribution_marks

    def __str__(self):
        return f"Marks for {self.student.username}"

class Notification(models.Model):
    class Type(models.TextChoices):
        DEADLINE = 'DEADLINE', 'Deadline Reminder'
        GUIDE = 'GUIDE', 'Guide Assignment'
        PASSWORD = 'PASSWORD', 'Password Security'
        SYSTEM = 'SYSTEM', 'System Alert'
        EVALUATION = 'EVALUATION', 'Evaluation & Marks'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=255, default='System Notification')
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=Type.choices, default=Type.SYSTEM)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    link = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.title} - {self.message[:50]}"

class ContributionLog(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.STUDENT})
    team = models.ForeignKey(ProjectTeam, on_delete=models.CASCADE, related_name='contribution_logs')
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.hours} hours on {self.date}"

class GlobalDeadline(models.Model):
    stage = models.CharField(max_length=20, choices=Milestone.Stage.choices, unique=True)
    deadline_date = models.DateTimeField()

    def __str__(self):
        return f"{self.get_stage_display()} Deadline: {self.deadline_date}"

class Evaluation(models.Model):
    team = models.OneToOneField(ProjectTeam, on_delete=models.CASCADE, related_name='evaluation')
    guide_rating = models.IntegerField(null=True, blank=True)
    guide_comments = models.TextField(blank=True)
    coordinator_approval = models.BooleanField(default=False)
    
    class PublicationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PUBLISHED = 'PUBLISHED', 'Published'
        NOT_PUBLISHED = 'NOT_PUBLISHED', 'Not Published'
        
    publication_status = models.CharField(max_length=20, choices=PublicationStatus.choices, default=PublicationStatus.PENDING)
    certificate_copy = models.FileField(upload_to='certificates/copies/', null=True, blank=True)

    def __str__(self):
        return f"Evaluation for {self.team.title}"
