from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, F, Sum
from django.http import JsonResponse
import reversion

from accounts.models import User, CoordinatorProfile
from .models import ProjectTeam, TeamJoinRequest, Milestone, IndividualMarks, Notification, Evaluation
from .forms import ProjectTeamForm, MilestoneUploadForm, IndividualMarksForm

def landing_page(request):
    if request.user.is_authenticated:
        return redirect('projects:dashboard')
    return render(request, 'projects/landing.html')

@login_required
def dashboard_view(request):
    user = request.user
    context = {'role': user.role}
    
    if user.role == User.Role.STUDENT:
        # Student Dashboard Logic
        team = None
        is_leader = False
        try:
            team = user.led_team
            is_leader = True
        except ProjectTeam.DoesNotExist:
            accepted_req = TeamJoinRequest.objects.filter(student=user, status=TeamJoinRequest.Status.ACCEPTED).first()
            if accepted_req:
                team = accepted_req.team
        
        context['team'] = team
        context['is_leader'] = is_leader
        
        if team:
            context['members'] = TeamJoinRequest.objects.filter(team=team, status=TeamJoinRequest.Status.ACCEPTED)
            if is_leader:
                context['pending_requests'] = TeamJoinRequest.objects.filter(team=team, status=TeamJoinRequest.Status.PENDING)
            
            from .models import GlobalDeadline, ContributionLog
            deadlines_qs = GlobalDeadline.objects.all()
            deadlines = {d.stage: d.deadline_date for d in deadlines_qs}
            context['deadlines'] = deadlines

            stages = [s[0] for s in Milestone.Stage.choices]
            milestones = {}
            approved_count = 0
            for stage in stages:
                m, created = Milestone.objects.get_or_create(team=team, stage=stage)
                milestones[stage] = m
                if m.status == Milestone.Status.APPROVED:
                    approved_count += 1
            context['milestones'] = milestones
            
            context['progress_percentage'] = int((approved_count / len(stages)) * 100) if stages else 0
            context['contribution_logs'] = ContributionLog.objects.filter(team=team, student=user).order_by('-date')
            context['my_marks'] = IndividualMarks.objects.filter(team=team, student=user).first()
            
            avg_marks = IndividualMarks.objects.filter(team=team, status=IndividualMarks.Status.APPROVED).aggregate(
                avg_internal=Avg('internal_marks'),
                avg_viva=Avg('viva_marks'),
                avg_contrib=Avg('contribution_marks')
            )
            context['team_avg'] = avg_marks
            context['is_completed'] = (team.status == ProjectTeam.Status.COMPLETED)
            
            # Team Contribution Analytics
            import json
            contrib_qs = ContributionLog.objects.filter(team=team).values('student__username').annotate(total_hours=Sum('hours'))
            context['contrib_labels'] = json.dumps([c['student__username'] for c in contrib_qs])
            context['contrib_hours'] = json.dumps([float(c['total_hours']) for c in contrib_qs])
            
            # Student Performance Chart (Marks breakdown)
            if context['my_marks']:
                context['my_marks_labels'] = json.dumps(["Internal", "Viva", "Contribution"])
                context['my_marks_data'] = json.dumps([
                    context['my_marks'].internal_marks, 
                    context['my_marks'].viva_marks, 
                    context['my_marks'].contribution_marks
                ])
            else:
                context['my_marks_labels'] = json.dumps([])
                context['my_marks_data'] = json.dumps([])
            
            # Fetch evaluation if exists
            try:
                context['evaluation'] = team.evaluation
            except Evaluation.DoesNotExist:
                context['evaluation'] = None

        else:
            context['available_teams'] = ProjectTeam.objects.all()
            context['my_requests'] = TeamJoinRequest.objects.filter(student=user)
            context['team_form'] = ProjectTeamForm()

    elif user.role == User.Role.GUIDE:
        teams = ProjectTeam.objects.filter(guide=user)
        for t in teams:
            t.pending_milestones = Milestone.objects.filter(team=t, status=Milestone.Status.SUBMITTED).count()
            t.pending_marks = IndividualMarks.objects.filter(team=t, status=IndividualMarks.Status.SUBMITTED_TO_COORDINATOR).count()
            t.returned_marks = IndividualMarks.objects.filter(team=t, status=IndividualMarks.Status.REVISION_REQUESTED).count()
            t.approved_marks = IndividualMarks.objects.filter(team=t, status=IndividualMarks.Status.APPROVED).count()
        context['allotted_teams'] = teams

        import json
        status_counts = {}
        for status_val, label in ProjectTeam.Status.choices:
            if status_val != ProjectTeam.Status.PENDING_GUIDE_ASSIGNMENT:
                status_counts[label] = teams.filter(status=status_val).count()
        context['guide_team_status_labels'] = json.dumps(list(status_counts.keys()))
        context['guide_team_status_data'] = json.dumps(list(status_counts.values()))

        team_avg_marks = []
        team_avg_labels = []
        for t in teams:
            marks = IndividualMarks.objects.filter(team=t, status=IndividualMarks.Status.APPROVED)
            if marks.exists():
                avg_val = marks.annotate(
                    total=F('internal_marks') + F('viva_marks') + F('contribution_marks')
                ).aggregate(avg=Avg('total'))['avg']
                team_avg_labels.append(t.title)
                team_avg_marks.append(round(avg_val, 1))
        context['guide_avg_labels'] = json.dumps(team_avg_labels)
        context['guide_avg_data'] = json.dumps(team_avg_marks)

    elif user.role == User.Role.COORDINATOR:
        is_approved = user.coordinator_profile.is_approved
        context['is_approved'] = is_approved
        if is_approved:
            context['all_teams'] = ProjectTeam.objects.select_related('evaluation').all()
            context['all_guides'] = User.objects.filter(role=User.Role.GUIDE)
            from .models import GlobalDeadline
            context['global_deadlines'] = GlobalDeadline.objects.all()
            context['pending_marks'] = IndividualMarks.objects.filter(status=IndividualMarks.Status.SUBMITTED_TO_COORDINATOR)
            context['pending_evaluations'] = Evaluation.objects.filter(coordinator_approval=False)

    elif user.role == User.Role.ADMIN:
        context['all_students'] = User.objects.filter(role=User.Role.STUDENT)
        context['all_guides'] = User.objects.filter(role=User.Role.GUIDE)
        context['all_coordinators'] = CoordinatorProfile.objects.filter(is_approved=True)
        context['pending_coordinators'] = CoordinatorProfile.objects.filter(is_approved=False)
        context['all_teams'] = ProjectTeam.objects.all()
        from .models import GlobalDeadline
        context['global_deadlines'] = GlobalDeadline.objects.all()
        
        from accounts.models import PasswordResetRequest
        context['pending_resets'] = PasswordResetRequest.objects.filter(status=PasswordResetRequest.Status.PENDING).order_by('-created_at')

    context['notifications'] = Notification.objects.filter(user=user, is_read=False).order_by('-created_at')

    # Common Analytics for Admin & Coordinator
    if user.role in [User.Role.ADMIN, User.Role.COORDINATOR]:
        import json
        
        context['total_projects'] = ProjectTeam.objects.count()
        context['active_projects'] = ProjectTeam.objects.filter(status=ProjectTeam.Status.IN_PROGRESS).count()
        context['completed_projects'] = ProjectTeam.objects.filter(status=ProjectTeam.Status.COMPLETED).count()
        context['pending_evals'] = Evaluation.objects.filter(coordinator_approval=False).count()

        approved_marks = IndividualMarks.objects.filter(status=IndividualMarks.Status.APPROVED).annotate(
            total=F('internal_marks') + F('viva_marks') + F('contribution_marks')
        )
        avg_marks_val = approved_marks.aggregate(avg=Avg('total'))['avg'] or 0
        context['avg_marks'] = round(avg_marks_val, 1)

        pass_percentage = 0
        if approved_marks.count() > 0:
            passed = approved_marks.filter(total__gte=40).count() # Assume 40 is passing
            pass_percentage = int((passed / approved_marks.count()) * 100)
        context['pass_percentage'] = pass_percentage

        domain_dist_qs = ProjectTeam.objects.values('domain').annotate(count=Count('id'))
        domain_dict = dict(ProjectTeam.Domain.choices)
        context['domain_labels'] = json.dumps([domain_dict.get(d['domain'], d['domain']) for d in domain_dist_qs])
        context['domain_counts'] = json.dumps([d['count'] for d in domain_dist_qs])

        guide_perf_qs = approved_marks.values('team__guide__username').annotate(avg_marks=Avg('total'))
        context['guide_labels'] = json.dumps([g['team__guide__username'] or 'Unassigned' for g in guide_perf_qs])
        context['guide_marks'] = json.dumps([round(g['avg_marks'], 1) for g in guide_perf_qs])

        context['marks_list'] = json.dumps([m.total for m in approved_marks])

        project_progress = []
        all_teams_qs = ProjectTeam.objects.all()
        total_stages = len(Milestone.Stage.choices)
        for t in all_teams_qs:
            apprv = Milestone.objects.filter(team=t, status=Milestone.Status.APPROVED).count()
            project_progress.append({'title': t.title, 'progress': int((apprv / total_stages) * 100)})
        
        context['prog_labels'] = json.dumps([p['title'] for p in project_progress])
        context['prog_data'] = json.dumps([p['progress'] for p in project_progress])

        context['top_students'] = approved_marks.order_by('-total')[:3]

    return render(request, 'projects/dashboard.html', context)

@login_required
@reversion.create_revision()
def create_team(request):
    if request.method == 'POST' and request.user.role == User.Role.STUDENT:
        form = ProjectTeamForm(request.POST)
        if form.is_valid():
            team = form.save(commit=False)
            team.leader = request.user
            team.save()
            
            # Create an accepted join request for the leader
            TeamJoinRequest.objects.create(
                student=request.user,
                team=team,
                status=TeamJoinRequest.Status.ACCEPTED
            )
            messages.success(request, "Team created successfully!")
    return redirect('projects:dashboard')

@login_required
def request_join_team(request, team_id):
    team = get_object_or_404(ProjectTeam, id=team_id)
    if request.user.role == User.Role.STUDENT:
        req, created = TeamJoinRequest.objects.get_or_create(student=request.user, team=team)
        if not created and req.status != TeamJoinRequest.Status.PENDING:
            req.status = TeamJoinRequest.Status.PENDING
            req.save()
            Notification.objects.create(
                user=team.leader, 
                title="Team Join Request",
                message=f"{request.user.get_full_name() or request.user.username} requested to join your team '{team.title}'.",
                notification_type=Notification.Type.SYSTEM
            )
        messages.success(request, f"Requested to join {team.title}")
    return redirect('projects:dashboard')

@login_required
def check_title_ajax(request):
    """AJAX view to check if a project title already exists."""
    q = request.GET.get('q', '').strip()
    if not q:
        return JsonResponse({'exists': False})
    
    # Check if a team with this exact or case-insensitive title exists
    exists = ProjectTeam.objects.filter(title__iexact=q).exists()
    return JsonResponse({'exists': exists})

@login_required
def handle_join_request(request, req_id, action):
    req = get_object_or_404(TeamJoinRequest, id=req_id)
    is_leader = False
    try:
        if request.user.led_team == req.team:
            is_leader = True
    except ProjectTeam.DoesNotExist:
        pass

    if is_leader:
        if action == 'accept':
            req.status = TeamJoinRequest.Status.ACCEPTED
            req.save()
            Notification.objects.create(
                user=req.student, 
                title="Join Request Accepted",
                message=f"Your request to join '{req.team.title}' has been accepted.",
                notification_type=Notification.Type.SYSTEM
            )
            messages.success(request, f"{req.student.get_full_name() or req.student.username} has been added to the team.")
        elif action == 'reject':
            req.status = TeamJoinRequest.Status.REJECTED
            req.save()
            Notification.objects.create(
                user=req.student, 
                title="Join Request Rejected",
                message=f"Your request to join '{req.team.title}' has been rejected.",
                notification_type=Notification.Type.SYSTEM
            )
            messages.error(request, "Request rejected.")
    return redirect('projects:dashboard')

@login_required
def admin_handle_coordinator(request, coord_id, action):
    if request.user.role == User.Role.ADMIN:
        coord = get_object_or_404(CoordinatorProfile, id=coord_id)
        if action == 'approve':
            coord.is_approved = True
            coord.save()
            Notification.objects.create(
                user=coord.user,
                title="Coordinator Approved",
                message="Your coordinator account has been approved by the Admin.",
                notification_type=Notification.Type.SYSTEM
            )
            messages.success(request, f"Coordinator {coord.user.get_full_name() or coord.user.username} approved.")
        elif action == 'reject':
            coord.user.delete()
            messages.error(request, "Coordinator request rejected and account removed.")
    return redirect('projects:dashboard')

@login_required
def admin_delete_user(request, user_id):
    if request.user.role == User.Role.ADMIN:
        user_to_delete = get_object_or_404(User, id=user_id)
        if user_to_delete.is_superuser or user_to_delete == request.user:
            messages.error(request, "Cannot delete Admin accounts.")
        else:
            role = user_to_delete.get_role_display()
            username = user_to_delete.username
            user_to_delete.delete()
            messages.success(request, f"{role} account '{username}' has been deleted successfully.")
    return redirect('projects:dashboard')

@login_required
def allocate_guide(request, team_id):
    is_admin = request.user.role == User.Role.ADMIN
    is_approved_coord = request.user.role == User.Role.COORDINATOR and getattr(request.user, 'coordinator_profile', None) and request.user.coordinator_profile.is_approved
    if is_admin or is_approved_coord:
        if request.method == 'POST':
            team = get_object_or_404(ProjectTeam, id=team_id)
            guide_id = request.POST.get('guide_id')
            if guide_id:
                guide = get_object_or_404(User, id=guide_id, role=User.Role.GUIDE)
                team.guide = guide
                team.status = ProjectTeam.Status.IN_PROGRESS
                team.save()
                Notification.objects.create(
                    user=guide, 
                    title="Guide Allocation",
                    message=f"You have been allocated to guide team '{team.title}'.",
                    notification_type=Notification.Type.GUIDE
                )
                Notification.objects.create(
                    user=team.leader, 
                    title="Guide Assigned",
                    message=f"Guide {guide.get_full_name() or guide.username} has been assigned to your team.",
                    notification_type=Notification.Type.GUIDE
                )
                messages.success(request, f"Guide {guide.get_full_name() or guide.username} allocated to team {team.title}.")
    return redirect('projects:dashboard')

@login_required
@reversion.create_revision()
def upload_milestone(request, stage):
    team = None
    if hasattr(request.user, 'led_team'):
        team = request.user.led_team
    else:
        req = TeamJoinRequest.objects.filter(student=request.user, status=TeamJoinRequest.Status.ACCEPTED).first()
        if req:
            team = req.team

    if team and request.method == 'POST':
        milestone = get_object_or_404(Milestone, team=team, stage=stage)
        form = MilestoneUploadForm(request.POST, request.FILES, instance=milestone)
        if form.is_valid():
            m = form.save(commit=False)
            m.status = Milestone.Status.SUBMITTED
            from django.utils import timezone
            m.submitted_at = timezone.now()
            m.save()
            messages.success(request, f"{stage} uploaded successfully!")
    return redirect('projects:dashboard')

@login_required
def guide_team_detail(request, team_id):
    team = get_object_or_404(ProjectTeam, id=team_id, guide=request.user)
    
    students = [team.leader]
    for req in TeamJoinRequest.objects.filter(team=team, status=TeamJoinRequest.Status.ACCEPTED):
        if req.student != team.leader:
            students.append(req.student)
            
    milestones = Milestone.objects.filter(team=team)
    
    avg_marks = IndividualMarks.objects.filter(team=team, status=IndividualMarks.Status.APPROVED).aggregate(
        avg_internal=Avg('internal_marks'),
        avg_viva=Avg('viva_marks'),
        avg_contrib=Avg('contribution_marks')
    )
    
    from .models import ContributionLog
    students_data = []
    for s in students:
        marks = IndividualMarks.objects.filter(team=team, student=s).first()
        logs = ContributionLog.objects.filter(team=team, student=s).order_by('-date')
        total_hours = sum(log.hours for log in logs)
        students_data.append({
            'user': s,
            'marks': marks,
            'logs': logs,
            'total_hours': total_hours,
            'marks_form': IndividualMarksForm(instance=marks)
        })
        
    approved_count = milestones.filter(status=Milestone.Status.APPROVED).count()
    total_stages = len(Milestone.Stage.choices)
    progress_percentage = int((approved_count / total_stages) * 100) if total_stages else 0
    
    context = {
        'team': team,
        'students_data': students_data,
        'milestones': milestones,
        'team_avg': avg_marks,
        'progress_percentage': progress_percentage
    }
    return render(request, 'projects/guide_team_detail.html', context)

@login_required
def submit_marks(request, team_id, student_id):
    team = get_object_or_404(ProjectTeam, id=team_id, guide=request.user)
    student = get_object_or_404(User, id=student_id)
    
    if request.method == 'POST':
        marks_instance, created = IndividualMarks.objects.get_or_create(team=team, student=student)
        form = IndividualMarksForm(request.POST, instance=marks_instance)
        if form.is_valid():
            m = form.save(commit=False)
            m.status = IndividualMarks.Status.SUBMITTED_TO_COORDINATOR
            m.save()
            Notification.objects.create(
                user=student, 
                title="Marks Submitted",
                message="Your guide has submitted your marks for review by the Coordinator.",
                notification_type=Notification.Type.EVALUATION
            )
            for c in User.objects.filter(role=User.Role.COORDINATOR):
                if getattr(c, 'coordinator_profile', None) and c.coordinator_profile.is_approved:
                    Notification.objects.create(
                        user=c, 
                        title="Marks Pending Review",
                        message=f"Marks submitted for {student.username} by guide {request.user.username}. Pending review.",
                        notification_type=Notification.Type.EVALUATION
                    )
            messages.success(request, f"Marks submitted for {student.username}.")
            
    return redirect('projects:guide_team_detail', team_id=team.id)

@login_required
def add_contribution(request):
    if request.method == 'POST' and request.user.role == User.Role.STUDENT:
        team = getattr(request.user, 'led_team', None)
        if not team:
            req = TeamJoinRequest.objects.filter(student=request.user, status=TeamJoinRequest.Status.ACCEPTED).first()
            if req:
                team = req.team
        
        if team:
            date_str = request.POST.get('date')
            hours = request.POST.get('hours')
            desc = request.POST.get('description')
            if date_str and hours and desc:
                from .models import ContributionLog
                ContributionLog.objects.create(
                    student=request.user,
                    team=team,
                    date=date_str,
                    hours=hours,
                    description=desc
                )
                messages.success(request, "Contribution logged successfully!")
    return redirect('projects:dashboard')

@login_required
def set_deadline(request):
    if request.method == 'POST' and request.user.role == User.Role.COORDINATOR and request.user.coordinator_profile.is_approved:
        stage = request.POST.get('stage')
        deadline_str = request.POST.get('deadline')
        if stage and deadline_str:
            from .models import GlobalDeadline
            deadline, created = GlobalDeadline.objects.get_or_create(stage=stage, defaults={'deadline_date': deadline_str})
            if not created:
                deadline.deadline_date = deadline_str
                deadline.save()
                
            for u in User.objects.filter(role__in=[User.Role.STUDENT, User.Role.GUIDE]):
                Notification.objects.create(
                    user=u,
                    title="Deadline Update",
                    message=f"The deadline for {stage} has been updated.",
                    notification_type=Notification.Type.DEADLINE
                )
                
            messages.success(request, f"Deadline set for {stage}.")
    return redirect('projects:dashboard')

@login_required
def download_certificate(request, team_id):
    team = get_object_or_404(ProjectTeam, id=team_id)
    if team.status == ProjectTeam.Status.COMPLETED:
        return render(request, 'projects/certificate.html', {'team': team})
    messages.error(request, "Project is not completed yet.")
    return redirect('projects:dashboard')

@login_required
@reversion.create_revision()
def upload_milestone_dynamic(request):
    team = getattr(request.user, 'led_team', None)
    if not team:
        req = TeamJoinRequest.objects.filter(student=request.user, status=TeamJoinRequest.Status.ACCEPTED).first()
        if req:
            team = req.team

    if team and request.method == 'POST':
        stage = request.POST.get('stage')
        if stage:
            milestone, created = Milestone.objects.get_or_create(team=team, stage=stage)
            form = MilestoneUploadForm(request.POST, request.FILES, instance=milestone)
            if form.is_valid():
                m = form.save(commit=False)
                m.status = Milestone.Status.SUBMITTED
                from django.utils import timezone
                m.submitted_at = timezone.now()
                m.save()
                if team.guide:
                    Notification.objects.create(
                        user=team.guide, 
                        title="Milestone Submitted",
                        message=f"Team '{team.title}' has submitted '{milestone.get_stage_display()}'.",
                        notification_type=Notification.Type.EVALUATION
                    )
                messages.success(request, f"{milestone.get_stage_display()} uploaded successfully!")
    return redirect('projects:dashboard')

@login_required
@reversion.create_revision()
def evaluate_milestone(request, milestone_id):
    milestone = get_object_or_404(Milestone, id=milestone_id, team__guide=request.user)
    if request.method == 'POST':
        status = request.POST.get('status')
        remarks = request.POST.get('guide_remarks')
        if status in dict(Milestone.Status.choices):
            milestone.status = status
            milestone.guide_remarks = remarks
            milestone.save()
            
            team_members = [milestone.team.leader] + [req.student for req in TeamJoinRequest.objects.filter(team=milestone.team, status=TeamJoinRequest.Status.ACCEPTED) if req.student != milestone.team.leader]
            for member in team_members:
                Notification.objects.create(
                    user=member, 
                    title="Milestone Evaluated",
                    message=f"Your milestone '{milestone.get_stage_display()}' has been evaluated. Status: {milestone.get_status_display()}.",
                    notification_type=Notification.Type.EVALUATION
                )
            messages.success(request, f"Milestone '{milestone.get_stage_display()}' evaluated successfully.")
    return redirect('projects:guide_team_detail', team_id=milestone.team.id)

@login_required
def coordinator_review_marks(request, marks_id, action):
    if request.user.role == User.Role.COORDINATOR and getattr(request.user, 'coordinator_profile', None) and request.user.coordinator_profile.is_approved:
        marks = get_object_or_404(IndividualMarks, id=marks_id, status=IndividualMarks.Status.SUBMITTED_TO_COORDINATOR)
        if action == 'approve':
            marks.status = IndividualMarks.Status.APPROVED
            marks.save()
            Notification.objects.create(
                user=marks.student, 
                title="Marks Approved",
                message="Your marks have been approved and published.",
                notification_type=Notification.Type.EVALUATION
            )
            Notification.objects.create(
                user=marks.team.guide, 
                title="Marks Approved",
                message=f"Marks for {marks.student.username} have been approved.",
                notification_type=Notification.Type.EVALUATION
            )
            messages.success(request, f"Marks for {marks.student.username} approved and published.")
        elif action == 'reject':
            marks.status = IndividualMarks.Status.REVISION_REQUESTED
            marks.save()
            Notification.objects.create(
                user=marks.team.guide, 
                title="Marks Revision Requested",
                message=f"Revision requested for marks of {marks.student.username}.",
                notification_type=Notification.Type.EVALUATION
            )
            messages.success(request, f"Marks for {marks.student.username} sent back to Guide for revision.")
    return redirect('projects:dashboard')

@login_required
def submit_evaluation(request, team_id):
    team = get_object_or_404(ProjectTeam, id=team_id, guide=request.user)
    if request.method == 'POST':
        rating = request.POST.get('guide_rating')
        comments = request.POST.get('guide_comments')
        evaluation, created = Evaluation.objects.get_or_create(team=team)
        if rating:
            evaluation.guide_rating = int(rating)
        evaluation.guide_comments = comments
        evaluation.save()
        for c in User.objects.filter(role=User.Role.COORDINATOR):
            if getattr(c, 'coordinator_profile', None) and c.coordinator_profile.is_approved:
                Notification.objects.create(
                    user=c, 
                    title="Team Evaluation Submitted",
                    message=f"Team evaluation submitted for '{team.title}' by guide {request.user.username}.",
                    notification_type=Notification.Type.EVALUATION
                )
        messages.success(request, "Team evaluation submitted to Coordinator.")
    return redirect('projects:guide_team_detail', team_id=team.id)

@login_required
def coordinator_approve_evaluation(request, eval_id):
    if request.user.role == User.Role.COORDINATOR and getattr(request.user, 'coordinator_profile', None) and request.user.coordinator_profile.is_approved:
        evaluation = get_object_or_404(Evaluation, id=eval_id)
        if request.method == 'POST':
            evaluation.coordinator_approval = request.POST.get('coordinator_approval') == 'on'
            pub_status = request.POST.get('publication_status')
            if pub_status in dict(Evaluation.PublicationStatus.choices):
                evaluation.publication_status = pub_status
            if 'certificate_copy' in request.FILES:
                evaluation.certificate_copy = request.FILES['certificate_copy']
            evaluation.save()
            
            if evaluation.coordinator_approval and evaluation.publication_status == Evaluation.PublicationStatus.PUBLISHED:
                evaluation.team.status = ProjectTeam.Status.COMPLETED
                evaluation.team.save()
                
            team_members = [evaluation.team.leader] + [req.student for req in TeamJoinRequest.objects.filter(team=evaluation.team, status=TeamJoinRequest.Status.ACCEPTED) if req.student != evaluation.team.leader]
            notify_users = [evaluation.team.guide] + team_members
            for u in notify_users:
                if u: # make sure guide is not None just in case
                    Notification.objects.create(
                        user=u, 
                        title="Evaluation Approved" if evaluation.coordinator_approval else "Evaluation Updated",
                        message=f"Evaluation for '{evaluation.team.title}' has been reviewed. Status: {'Approved' if evaluation.coordinator_approval else 'Pending'}.",
                        notification_type=Notification.Type.EVALUATION
                    )
            messages.success(request, f"Evaluation for {evaluation.team.title} updated.")
    return redirect('projects:dashboard')

@login_required
def export_teams_csv(request):
    import csv
    from django.http import HttpResponse
    if request.user.role not in [User.Role.COORDINATOR, User.Role.ADMIN]:
        return redirect('projects:dashboard')
        
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="project_teams.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Team Title', 'Domain', 'Leader', 'Members', 'Guide', 'Internal Avg', 'Viva Avg', 'Contrib Avg', 'Publication Status', 'Completed'])
    
    teams = ProjectTeam.objects.all()
    
    # Filtering
    guide_id = request.GET.get('guide_id')
    domain = request.GET.get('domain')
    pub_status = request.GET.get('publication_status')
    
    if guide_id:
        teams = teams.filter(guide_id=guide_id)
    if domain:
        teams = teams.filter(domain=domain)
    if pub_status:
        teams = teams.filter(evaluation__publication_status=pub_status)
        
    for t in teams:
        members = ", ".join([req.student.username for req in t.join_requests.filter(status=TeamJoinRequest.Status.ACCEPTED) if req.student != t.leader])
        guide_name = t.guide.get_full_name() or t.guide.username if t.guide else "None"
        
        avg_marks = IndividualMarks.objects.filter(team=t, status=IndividualMarks.Status.APPROVED).aggregate(
            avg_internal=Avg('internal_marks'),
            avg_viva=Avg('viva_marks'),
            avg_contrib=Avg('contribution_marks')
        )
        
        pub = "None"
        eval_obj = getattr(t, 'evaluation', None)
        if eval_obj:
            pub = eval_obj.get_publication_status_display()
            
        writer.writerow([
            t.title,
            t.get_domain_display(),
            t.leader.username,
            members,
            guide_name,
            round(avg_marks['avg_internal'] or 0, 2),
            round(avg_marks['avg_viva'] or 0, 2),
            round(avg_marks['avg_contrib'] or 0, 2),
            pub,
            "Yes" if t.status == ProjectTeam.Status.COMPLETED else "No"
        ])
        
    return response

@login_required
def mark_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect(request.META.get('HTTP_REFERER', 'projects:dashboard'))

@login_required
def admin_send_notification(request):
    if request.user.role == User.Role.ADMIN and request.method == 'POST':
        recipient_val = request.POST.get('recipient')
        title = request.POST.get('title', 'System Notification')
        message = request.POST.get('message')
        
        if recipient_val and message:
            users_to_notify = []
            if recipient_val == 'ALL':
                users_to_notify = list(User.objects.exclude(id=request.user.id))
            elif recipient_val == 'STUDENTS':
                users_to_notify = list(User.objects.filter(role=User.Role.STUDENT))
            elif recipient_val == 'GUIDES':
                users_to_notify = list(User.objects.filter(role=User.Role.GUIDE))
            elif recipient_val == 'COORDINATORS':
                users_to_notify = list(User.objects.filter(role=User.Role.COORDINATOR))
            else:
                try:
                    user_id = int(recipient_val)
                    user = User.objects.get(id=user_id)
                    users_to_notify = [user]
                except (ValueError, User.DoesNotExist):
                    pass
                    
            for u in users_to_notify:
                Notification.objects.create(
                    user=u,
                    title=title,
                    message=message,
                    notification_type=Notification.Type.SYSTEM
                )
            
            messages.success(request, f"Notification sent to {len(users_to_notify)} user(s).")
            
    return redirect('projects:dashboard')
@login_required
def handle_password_reset_request(request, req_id, action):
    if request.user.role == User.Role.ADMIN:
        from accounts.models import PasswordResetRequest
        reset_req = get_object_or_404(PasswordResetRequest, id=req_id)
        
        if action == 'approve':
            reset_req.status = PasswordResetRequest.Status.APPROVED
            reset_req.is_resolved = True
            reset_req.save()
            
            user_to_reset = reset_req.user
            user_to_reset.set_password('Welcome@123')
            user_to_reset.save()
            
            Notification.objects.create(
                user=user_to_reset,
                title="Password Reset Approved",
                message="Your password reset request was approved. Your new password is Welcome@123",
                notification_type=Notification.Type.SYSTEM
            )
            messages.success(request, f"Password for {user_to_reset.username} reset and request approved.")
            
        elif action == 'reject':
            reset_req.status = PasswordResetRequest.Status.REJECTED
            reset_req.is_resolved = True
            reset_req.save()
            
            Notification.objects.create(
                user=reset_req.user,
                title="Password Reset Rejected",
                message="Your password reset request was rejected by the Administrator.",
                notification_type=Notification.Type.SYSTEM
            )
            messages.error(request, f"Password reset request from {reset_req.user.username} rejected.")
            
    return redirect(request.META.get('HTTP_REFERER', 'projects:dashboard'))
