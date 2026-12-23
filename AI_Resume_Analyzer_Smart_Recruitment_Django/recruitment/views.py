from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from .decorators import role_required
from .forms import RegisterForm, ProfileForm, ResumeUploadForm, JobForm
from .models import Profile, Resume, JobVacancy, AnalysisResult, Shortlist
from .services import process_resume, compare_resume_to_job

def home(request):
    jobs = JobVacancy.objects.filter(is_active=True).select_related("recruiter")[:6]
    return render(request, "recruitment/home.html", {"jobs": jobs})

def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.email = form.cleaned_data["email"]
        user.save()
        Profile.objects.create(
            user=user, role=form.cleaned_data["role"], full_name=form.cleaned_data["full_name"],
            phone=form.cleaned_data["phone"], college=form.cleaned_data["college"],
            company_name=form.cleaned_data["company_name"],
        )
        login(request, user)
        messages.success(request, "Your account has been created successfully.")
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})

@login_required
def dashboard(request):
    if request.user.is_superuser:
        return redirect("/admin/")
    profile = getattr(request.user, "profile", None)
    if profile is None:
        messages.error(request, "Your profile is not configured. Please contact the administrator.")
        return redirect("home")
    if profile.role == Profile.RECRUITER:
        jobs = JobVacancy.objects.filter(recruiter=request.user).annotate(candidate_count=Count("analysis_results"))
        results = AnalysisResult.objects.filter(job__recruiter=request.user).select_related("resume", "resume__student", "job")[:6]
        return render(request, "recruitment/recruiter_dashboard.html", {
            "jobs": jobs, "results": results, "vacancy_count": jobs.count(),
        })
    resumes = Resume.objects.filter(student=request.user).prefetch_related("skills")
    history = AnalysisResult.objects.filter(resume__student=request.user).select_related("job", "resume")[:6]
    return render(request, "recruitment/student_dashboard.html", {
        "resumes": resumes, "history": history,
        "active_job_count": JobVacancy.objects.filter(is_active=True).count(),
    })

@login_required
def profile(request):
    obj = get_object_or_404(Profile, user=request.user)
    form = ProfileForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "recruitment/profile.html", {"form": form})

@role_required(Profile.STUDENT)
def resume_upload(request):
    form = ResumeUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        resume = form.save(commit=False)
        resume.student = request.user
        resume.file_name = request.FILES["file"].name
        resume.save()
        try:
            process_resume(resume)
            messages.success(request, resume.processing_message)
        except Exception as exc:
            messages.error(request, f"Resume uploaded, but processing failed: {exc}")
        return redirect("resume_list")
    return render(request, "recruitment/resume_upload.html", {"form": form})

@role_required(Profile.STUDENT)
def resume_list(request):
    resumes = Resume.objects.filter(student=request.user).prefetch_related("skills")
    return render(request, "recruitment/resume_list.html", {"resumes": resumes})

@login_required
def resume_file(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    allowed = request.user.is_superuser or resume.student_id == request.user.id
    if not allowed:
        allowed = AnalysisResult.objects.filter(
            resume=resume, job__recruiter=request.user
        ).exists()
    if not allowed:
        raise Http404("Resume not found.")
    try:
        return FileResponse(resume.file.open("rb"), as_attachment=True, filename=resume.file_name)
    except (FileNotFoundError, OSError):
        raise Http404("Resume file is unavailable.")

@login_required
def job_list(request):
    jobs = JobVacancy.objects.filter(is_active=True).select_related("recruiter").prefetch_related("required_skills")
    return render(request, "recruitment/job_list.html", {"jobs": jobs})

@role_required(Profile.STUDENT)
def analyze_resume(request, pk):
    job = get_object_or_404(JobVacancy, pk=pk, is_active=True)
    resumes = Resume.objects.filter(student=request.user, processing_status="processed")
    if request.method == "POST":
        resume = get_object_or_404(resumes, pk=request.POST.get("resume_id"))
        try:
            result = compare_resume_to_job(resume, job)
            messages.success(request, "Resume analysis completed.")
            return redirect("analysis_detail", pk=result.pk)
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(request, "recruitment/analyze.html", {"job": job, "resumes": resumes})

@role_required(Profile.STUDENT)
def analysis_detail(request, pk):
    result = get_object_or_404(
        AnalysisResult.objects.select_related("resume", "job"),
        pk=pk, resume__student=request.user
    )
    return render(request, "recruitment/analysis_detail.html", {"result": result})

@role_required(Profile.STUDENT)
def analysis_history(request):
    history = AnalysisResult.objects.filter(resume__student=request.user).select_related("resume", "job")
    return render(request, "recruitment/history.html", {"history": history})

@role_required(Profile.STUDENT)
def recommendations(request):
    skill_names = set()
    for resume in Resume.objects.filter(student=request.user, processing_status="processed").prefetch_related("skills"):
        skill_names.update(skill.name.casefold() for skill in resume.skills.all())
    items = []
    for job in JobVacancy.objects.filter(is_active=True).prefetch_related("required_skills"):
        required = list(job.required_skills.all())
        matched = [skill.name for skill in required if skill.name.casefold() in skill_names]
        score = round(len(matched) / len(required) * 100, 2) if required else 0
        items.append({"job": job, "matched": matched, "score": score})
    items.sort(key=lambda item: item["score"], reverse=True)
    return render(request, "recruitment/recommendations.html", {"items": items})

@role_required(Profile.RECRUITER)
def recruiter_jobs(request):
    jobs = JobVacancy.objects.filter(recruiter=request.user).annotate(candidate_count=Count("analysis_results"))
    return render(request, "recruitment/recruiter_jobs.html", {"jobs": jobs})

@role_required(Profile.RECRUITER)
def job_create(request):
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.recruiter = request.user
        job.save()
        form.save_skills(job)
        messages.success(request, "Vacancy created.")
        return redirect("recruiter_jobs")
    return render(request, "recruitment/job_form.html", {"form": form, "heading": "Create Vacancy"})

@role_required(Profile.RECRUITER)
def job_edit(request, pk):
    job = get_object_or_404(JobVacancy, pk=pk, recruiter=request.user)
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        form.save()
        form.save_skills(job)
        messages.success(request, "Vacancy updated.")
        return redirect("recruiter_jobs")
    return render(request, "recruitment/job_form.html", {"form": form, "heading": "Update Vacancy"})

@role_required(Profile.RECRUITER)
def job_status(request, pk):
    job = get_object_or_404(JobVacancy, pk=pk, recruiter=request.user)
    if request.method == "POST":
        job.is_active = not job.is_active
        job.save(update_fields=["is_active", "updated_at"])
        messages.success(request, "Vacancy status changed.")
    return redirect("recruiter_jobs")

@role_required(Profile.RECRUITER)
def candidates(request, pk):
    job = get_object_or_404(JobVacancy, pk=pk, recruiter=request.user)
    results = AnalysisResult.objects.filter(job=job).select_related(
        "resume", "resume__student", "resume__student__profile"
    ).prefetch_related("resume__skills")
    sort = request.GET.get("sort", "score")
    if sort == "newest":
        results = results.order_by("-analyzed_at")
    elif sort == "oldest":
        results = results.order_by("analyzed_at")
    else:
        results = results.order_by("-match_score", "-analyzed_at")
    return render(request, "recruitment/candidates.html", {"job": job, "results": results, "sort": sort})

@role_required(Profile.RECRUITER)
def shortlist(request, pk):
    result = get_object_or_404(AnalysisResult, pk=pk, job__recruiter=request.user)
    if request.method == "POST":
        status = request.POST.get("status", "shortlisted")
        if status not in dict(Shortlist.STATUS_CHOICES):
            status = "shortlisted"
        Shortlist.objects.update_or_create(
            analysis=result,
            defaults={"recruiter": request.user, "status": status},
        )
        messages.success(request, "Candidate status saved.")
    return redirect("candidates", pk=result.job_id)
