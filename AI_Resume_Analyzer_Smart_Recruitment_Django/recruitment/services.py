import re
from pathlib import Path
from docx import Document
from pypdf import PdfReader
from .models import Skill, AnalysisResult

# Maintain this keyword catalogue for the skills expected in your project domain.
DEFAULT_SKILLS = [
    "Python", "Java", "C", "C++", "C#", "JavaScript", "TypeScript", "HTML", "CSS",
    "Django", "Flask", "React", "Angular", "Node.js", "SQL", "MySQL", "PostgreSQL",
    "SQLite", "MongoDB", "Excel", "Power BI", "Tableau", "Machine Learning",
    "Deep Learning", "Data Analysis", "Data Science", "Pandas", "NumPy",
    "Scikit-learn", "TensorFlow", "PyTorch", "NLP", "Natural Language Processing",
    "AWS", "Azure", "Git", "GitHub", "Docker", "Kubernetes", "Linux", "REST API",
    "Communication", "Problem Solving", "Teamwork", "Agile", "Statistics",
    "Data Visualization", "Matplotlib", "Seaborn", "Networking", "Cybersecurity",
]

def extract_text(file_path):
    extension = Path(file_path).suffix.lower()
    if extension == ".pdf":
        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if extension == ".docx":
        document = Document(file_path)
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()
    raise ValueError("Unsupported resume format.")

def identify_skills(text):
    found = []
    normalized = text.casefold()
    for skill in DEFAULT_SKILLS:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(skill.casefold()) + r"(?![a-z0-9+#.])"
        if re.search(pattern, normalized):
            found.append(skill)
    return found

def process_resume(resume):
    try:
        text = extract_text(resume.file.path)
        if not text:
            raise ValueError("No readable text was found. This may be a scanned PDF; OCR is outside the current project scope.")
        names = identify_skills(text)
        resume.extracted_text = text
        resume.processing_status = "processed"
        resume.processing_message = f"{len(names)} configured skill(s) identified."
        resume.save(update_fields=["extracted_text", "processing_status", "processing_message"])
        objects = []
        for name in names:
            skill, _ = Skill.objects.get_or_create(name=name)
            objects.append(skill)
        resume.skills.set(objects)
    except Exception as exc:
        resume.processing_status = "failed"
        resume.processing_message = str(exc)[:250]
        resume.save(update_fields=["processing_status", "processing_message"])
        raise

def compare_resume_to_job(resume, job):
    required = list(job.required_skills.all())
    if not required:
        raise ValueError("This vacancy has no required skills and cannot be analyzed.")
    extracted = {skill.name.casefold() for skill in resume.skills.all()}
    matched = [skill.name for skill in required if skill.name.casefold() in extracted]
    missing = [skill.name for skill in required if skill.name.casefold() not in extracted]
    score = round((len(matched) / len(required)) * 100, 2)
    suggestions = [f"Consider gaining and demonstrating practical experience in {name}." for name in missing]
    result, _ = AnalysisResult.objects.update_or_create(
        resume=resume, job=job,
        defaults={
            "match_score": score,
            "matched_skills": matched,
            "missing_skills": missing,
            "suggestions": suggestions,
        },
    )
    return result
