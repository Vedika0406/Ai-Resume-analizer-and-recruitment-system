# AI Resume Analyzer and Smart Recruitment System

Fresh Django project based on the supplied **Project Synopsis** and **SRS v1.0**.

## Technology stack
- Python and Django
- HTML, CSS, Bootstrap and Django Templates
- SQLite
- `pypdf` for PDF text extraction
- `python-docx` for DOCX text extraction

## Modules implemented

### 1. Student / Job Seeker
- Register, login and update profile
- Upload PDF or DOCX resume (10 MB limit)
- Extract readable text and identify configured skills
- View uploaded resume and identified skills
- Browse active vacancies
- Analyze a processed resume against a vacancy
- View match percentage, matched skills, missing skills and improvement suggestions
- View skill-overlap job recommendations and private analysis history

### 2. Recruiter
- Register, login and maintain company profile
- Create and edit vacancies
- Enter job title, description, required skills, experience and location
- Activate or close owned vacancies
- View candidate analysis records for owned vacancies
- Sort candidates by match score or analysis date
- Access candidate resume files through a permission-checked download view
- Record shortlist / under-review / not-selected status

### 3. Administrator
- Django admin for profiles, users, resumes, skills, vacancies, job skills, analysis results and shortlist records
- Create a superuser with `createsuperuser`
- Admin can review and deactivate accounts using Django's user administration

### 4. Resume Processing and Matching
- Validates file extension and configured file size; basic PDF signature validation
- Extracts text from PDF and DOCX
- Identifies skills using `DEFAULT_SKILLS` in `recruitment/services.py`
- Uses the SRS formula:

  `Match Percentage = (Matched Required Skills / Total Required Skills) * 100`

- Stores match score, matched skills, missing skills and suggestions
- Re-analyzing the same resume for the same vacancy updates the existing analysis record

## Data model alignment
The SRS / Synopsis ERD entities are represented as:
- USER: Django's built-in User model plus one-to-one Profile role/details
- RESUME: Resume
- JOB_VACANCY: JobVacancy
- JOB_SKILL: JobSkill (links vacancies to required skills)
- ANALYSIS_RESULT: AnalysisResult
- SHORTLIST: Shortlist

Skill is a supporting lookup table used to normalize reusable skill names.

## Windows installation (PowerShell)

1. Extract the ZIP.
2. Open PowerShell in the extracted folder that contains `manage.py`.
3. Run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations recruitment
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

4. Open http://127.0.0.1:8000/

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## First demo workflow

1. Register one account as Student / Job Seeker.
2. Register a second account as Recruiter and enter a company name.
3. Sign in as recruiter and create a vacancy. Enter required skills separated by commas.
4. Sign in as student and upload a readable PDF or DOCX resume.
5. Open Vacancies, choose a job and click Analyze My Resume.
6. Choose a processed resume and calculate the match.
7. Sign in as recruiter and open Manage Jobs > Candidates to sort results and record a shortlist status.
8. Sign in to `/admin/` with the superuser to manage project records.

## Important scope notes from the documents
- Initial matching is configured keyword / rule-based matching. It is **not a trained ML model** and does not make human-level suitability predictions.
- Scanned/image-only PDFs may not contain extractable text. OCR is outside the current baseline and can be a future enhancement.
- Email notifications, external job portals, advanced ML, cloud deployment and interview scheduling are outside the current baseline.
- Match scores are indicative only. Recruiters make final hiring decisions.
- Private resume files are served through an authenticated, permission-checked view rather than a public media URL.

## Before real deployment
This is configured for local academic demonstration (`DEBUG=True`). Before deployment, set `DEBUG=False`, use a strong secret key from environment variables, configure HTTPS/allowed hosts, and use secure production file storage and server settings.
