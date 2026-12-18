"""Shared paths and settings for the SkillScope project."""
from pathlib import Path

# The project root is the folder containing app.py.
BASE_DIR = Path(__file__).resolve().parent.parent

# Original uploaded data lives inside the archive folder.
RAW_DIR = BASE_DIR / "archive"
POSTINGS_FILE = RAW_DIR / "postings.csv"
JOBS_DIR = RAW_DIR / "jobs"
MAPPINGS_DIR = RAW_DIR / "mappings"

JOB_SKILLS_FILE = JOBS_DIR / "job_skills.csv"
SALARIES_FILE = JOBS_DIR / "salaries.csv"
SKILLS_FILE = MAPPINGS_DIR / "skills.csv"

# Generated files are created the first time the app starts.
DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
MODEL_DIR = BASE_DIR / "models"

CACHE_FILE = PROCESSED_DIR / "clean_postings.csv"
SKILLS_CACHE_FILE = PROCESSED_DIR / "clean_job_skills.csv"
MODEL_FILE = MODEL_DIR / "salary_model.joblib"

# Only realistic annual salaries are used for training and salary charts.
MIN_ANNUAL_SALARY = 10000
MAX_ANNUAL_SALARY = 500000

# How many items to show in "top" lists and chart labels.
TOP_N = 12

# Only frequent job titles are used as prediction features.
MIN_TITLE_RECORDS = 15
