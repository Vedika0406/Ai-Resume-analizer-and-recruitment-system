from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, Resume, JobVacancy

class RegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    phone = forms.CharField(max_length=20, required=False)
    college = forms.CharField(max_length=180, required=False)
    company_name = forms.CharField(max_length=180, required=False)
    class Meta:
        model = User
        fields = ["username", "full_name", "email", "role", "phone", "college", "company_name", "password1", "password2"]
    def clean(self):
        data = super().clean()
        if data.get("role") == Profile.STUDENT and not data.get("college"):
            self.add_error("college", "College / institute is required for student accounts.")
        if data.get("role") == Profile.RECRUITER and not data.get("company_name"):
            self.add_error("company_name", "Company name is required for recruiter accounts.")
        return data

class ProfileForm(forms.ModelForm):
    email = forms.EmailField()
    class Meta:
        model = Profile
        fields = ["full_name", "phone", "college", "company_name"]
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user:
            self.fields["email"].initial = user.email
    def save(self, commit=True):
        obj = super().save(commit=commit)
        if commit and self.user:
            self.user.email = self.cleaned_data["email"]
            self.user.save(update_fields=["email"])
        return obj

class ResumeUploadForm(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ["file"]
        widgets = {"file": forms.ClearableFileInput(attrs={"accept": ".pdf,.docx"})}
    def clean_file(self):
        f = self.cleaned_data["file"]
        name = f.name.lower()
        if not name.endswith((".pdf", ".docx")):
            raise forms.ValidationError("Only PDF and DOCX files are supported.")
        if f.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Resume file must be 10 MB or smaller.")
        if name.endswith(".pdf"):
            head = f.read(5)
            f.seek(0)
            if head != b"%PDF-":
                raise forms.ValidationError("The selected file does not appear to be a valid PDF.")
        return f

class JobForm(forms.ModelForm):
    required_skill_names = forms.CharField(
        label="Required skills",
        help_text="Enter comma-separated skills, for example: Python, SQL, Django.",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Python, SQL, Excel"}),
    )
    class Meta:
        model = JobVacancy
        fields = ["title", "description", "required_experience", "location", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["required_skill_names"].initial = ", ".join(
                self.instance.required_skills.values_list("name", flat=True)
            )
    def clean_required_skill_names(self):
        names = []
        seen = set()
        for raw in self.cleaned_data["required_skill_names"].split(","):
            value = raw.strip()
            if value and value.casefold() not in seen:
                names.append(value)
                seen.add(value.casefold())
        if not names:
            raise forms.ValidationError("Add at least one required skill before publishing this vacancy.")
        return names
    def save_skills(self, job):
        from .models import Skill, JobSkill
        JobSkill.objects.filter(job=job).delete()
        for name in self.cleaned_data["required_skill_names"]:
            skill, _ = Skill.objects.get_or_create(name=name)
            JobSkill.objects.get_or_create(job=job, skill=skill)
