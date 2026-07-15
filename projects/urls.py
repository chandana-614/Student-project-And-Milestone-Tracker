from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # Student specific
    path('team/create/', views.create_team, name='create_team'),
    path('api/check-title/', views.check_title_ajax, name='check_title_ajax'),
    path('team/join/<int:team_id>/', views.request_join_team, name='request_join_team'),
    path('team/requests/handle/<int:req_id>/<str:action>/', views.handle_join_request, name='handle_join_request'),
    path('milestone/upload/<str:stage>/', views.upload_milestone, name='upload_milestone'),
    
    # Guide specific
    path('guide/team/<int:team_id>/', views.guide_team_detail, name='guide_team_detail'),
    path('guide/marks/submit/<int:team_id>/<int:student_id>/', views.submit_marks, name='submit_marks'),
    path('guide/milestone/evaluate/<int:milestone_id>/', views.evaluate_milestone, name='evaluate_milestone'),
    
    # Admin specific
    path('dashboard/handle-coordinator/<int:coord_id>/<str:action>/', views.admin_handle_coordinator, name='admin_handle_coordinator'),
    path('dashboard/admin-notification/send/', views.admin_send_notification, name='admin_send_notification'),
    path('dashboard/handle-password-reset/<int:req_id>/<str:action>/', views.handle_password_reset_request, name='handle_password_reset_request'),
    path('dashboard/admin-delete-user/<int:user_id>/', views.admin_delete_user, name='admin_delete_user'),

    # Coordinator specific
    path('coordinator/allocate-guide/<int:team_id>/', views.allocate_guide, name='allocate_guide'),
    path('coordinator/deadline/set/', views.set_deadline, name='set_deadline'),
    path('coordinator/marks/review/<int:marks_id>/<str:action>/', views.coordinator_review_marks, name='coordinator_review_marks'),
    
    # New Unified Features
    path('student/contribution/add/', views.add_contribution, name='add_contribution'),
    path('notifications/mark-read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('student/milestone/upload-dynamic/', views.upload_milestone_dynamic, name='upload_milestone_dynamic'),
    path('certificate/download/<int:team_id>/', views.download_certificate, name='download_certificate'),
    
    # Evaluation and Export
    path('guide/evaluation/submit/<int:team_id>/', views.submit_evaluation, name='submit_evaluation'),
    path('coordinator/evaluation/approve/<int:eval_id>/', views.coordinator_approve_evaluation, name='coordinator_approve_evaluation'),
    path('export/teams/csv/', views.export_teams_csv, name='export_teams_csv'),
]
