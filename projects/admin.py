from django.contrib import admin
from reversion.admin import VersionAdmin
from .models import ProjectTeam, Milestone, TeamJoinRequest, IndividualMarks, Notification, Evaluation, GlobalDeadline, ContributionLog

@admin.register(ProjectTeam)
class ProjectTeamAdmin(VersionAdmin):
    list_display = ('title', 'domain', 'status', 'leader', 'guide')
    list_filter = ('status', 'domain')
    search_fields = ('title', 'description')

@admin.register(Milestone)
class MilestoneAdmin(VersionAdmin):
    list_display = ('team', 'stage', 'status', 'submitted_at')
    list_filter = ('stage', 'status')
    search_fields = ('team__title',)

admin.site.register(TeamJoinRequest)
admin.site.register(IndividualMarks)
admin.site.register(Notification)
admin.site.register(Evaluation)
admin.site.register(GlobalDeadline)
admin.site.register(ContributionLog)
