from django.conf import settings
from django.db import models

class Profile(models.Model):
    STUDENT = "student"
    RECRUITER = "recruiter"
    ROLE_CHOICES = [(STUDENT, "Student / Job Seeker"), (RECRUITER, "Recruiter")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    college = models.CharField(max_length=180, blank=True)
    company_name = models.CharField(max_length=180, blank=True)
    def __str__(self):
        return f"{self.full_name} ({self.get_role_display()})"

class Skill(models.Model):
    name = models.CharField(max_length=80, unique=True)
    class Meta:
        ordering = ["name"]
    def __str__(self):
        return self.name

class Resume(models.Model):
    STATUS_CHOICES = [("uploaded", "Uploaded"), ("processed", "Processed"), ("failed", "Failed")]
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resumes")
    file = models.FileField(upload_to="private_resumes/%Y/%m/")
    file_name = models.CharField(max_length=255)
    extracted_text = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="resumes")
    processing_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="uploaded")
    processing_message = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-uploaded_at"]
    def __str__(self):
        return f"{self.file_name} - {self.student}"

class JobVacancy(models.Model):
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vacancies")
    title = models.CharField(max_length=160)
    description = models.TextField()
    required_experience = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=120, blank=True)
    required_skills = models.ManyToManyField(Skill, through="JobSkill", related_name="vacancies")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
    def __str__(self):
        return self.title

class JobSkill(models.Model):
    job = models.ForeignKey(JobVacancy, on_delete=models.CASCADE, related_name="job_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="job_skills")
    class Meta:
        constraints = [models.UniqueConstraint(fields=["job", "skill"], name="unique_skill_per_job")]
    def __str__(self):
        return f"{self.job.title}: {self.skill.name}"

class AnalysisResult(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name="analysis_results")
    job = models.ForeignKey(JobVacancy, on_delete=models.CASCADE, related_name="analysis_results")
    match_score = models.DecimalField(max_digits=5, decimal_places=2)
    matched_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    suggestions = models.JSONField(default=list, blank=True)
    analyzed_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-match_score", "-analyzed_at"]
        constraints = [models.UniqueConstraint(fields=["resume", "job"], name="one_analysis_per_resume_job")]
    def __str__(self):
        return f"{self.resume.file_name} / {self.job.title}: {self.match_score}%"

class Shortlist(models.Model):
    STATUS_CHOICES = [("shortlisted", "Shortlisted"), ("review", "Under Review"), ("rejected", "Not Selected")]
    analysis = models.OneToOneField(AnalysisResult, on_delete=models.CASCADE, related_name="shortlist")
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shortlist_records")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="shortlisted")
    shortlisted_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"{self.analysis.resume.student} - {self.get_status_display()}"
