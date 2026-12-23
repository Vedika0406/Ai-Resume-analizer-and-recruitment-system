from django.contrib import admin
from django.urls import path, include
from recruitment import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("resumes/", views.resume_list, name="resume_list"),
    path("resumes/upload/", views.resume_upload, name="resume_upload"),
    path("resumes/<int:pk>/file/", views.resume_file, name="resume_file"),
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/<int:pk>/analyze/", views.analyze_resume, name="analyze_resume"),
    path("analysis/<int:pk>/", views.analysis_detail, name="analysis_detail"),
    path("history/", views.analysis_history, name="analysis_history"),
    path("recommendations/", views.recommendations, name="recommendations"),
    path("recruiter/jobs/", views.recruiter_jobs, name="recruiter_jobs"),
    path("recruiter/jobs/create/", views.job_create, name="job_create"),
    path("recruiter/jobs/<int:pk>/edit/", views.job_edit, name="job_edit"),
    path("recruiter/jobs/<int:pk>/status/", views.job_status, name="job_status"),
    path("recruiter/jobs/<int:pk>/candidates/", views.candidates, name="candidates"),
    path("recruiter/shortlist/<int:pk>/", views.shortlist, name="shortlist"),
]
