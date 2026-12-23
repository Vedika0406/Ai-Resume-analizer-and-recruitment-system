from django.contrib import admin
from .models import Profile, Skill, Resume, JobVacancy, JobSkill, AnalysisResult, Shortlist

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "role", "phone", "college", "company_name")
    list_filter = ("role",)
    search_fields = ("full_name", "user__username", "user__email")

@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("file_name", "student", "processing_status", "uploaded_at")
    list_filter = ("processing_status",)
    search_fields = ("file_name", "student__username")

class JobSkillInline(admin.TabularInline):
    model = JobSkill
    extra = 1

@admin.register(JobVacancy)
class JobVacancyAdmin(admin.ModelAdmin):
    list_display = ("title", "recruiter", "location", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("title", "recruiter__username")
    inlines = [JobSkillInline]

@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ("job", "resume", "match_score", "analyzed_at")
    list_filter = ("job",)
    ordering = ("-match_score",)

admin.site.register([Skill, JobSkill, Shortlist])
