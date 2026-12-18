"""Load, clean, and prepare the uploaded job market dataset.

The first run reads the large raw CSV files and saves smaller cleaned cache
files. Later runs load those cache files, so the dashboard starts faster.
"""
import pandas as pd
import numpy as np

from backend import config


# Columns we really need from the large postings.csv file.
POSTING_COLUMNS = [
    "job_id", "company_name", "title", "max_salary", "pay_period", "location",
    "company_id", "views", "med_salary", "min_salary", "formatted_work_type",
    "applies", "remote_allowed", "formatted_experience_level", "work_type",
    "currency", "compensation_type", "normalized_salary"
]


def _read_raw_postings():
    """Read only useful columns from the original postings.csv."""
    return pd.read_csv(
        config.POSTINGS_FILE,
        usecols=lambda column: column in POSTING_COLUMNS,
        low_memory=False
    )


def _fill_text_columns(frame):
    """Replace missing text values with a readable 'Unknown' label."""
    for column in [
        "company_name", "title", "location", "formatted_work_type",
        "work_type", "pay_period", "currency", "compensation_type",
        "formatted_experience_level"
    ]:
        frame[column] = frame[column].fillna("Unknown").astype(str).str.strip()
        frame[column] = frame[column].replace("", "Unknown")
    return frame


def _annual_salary(frame):
    """Create one annual salary column from the available salary fields."""
    salary = pd.to_numeric(frame["normalized_salary"], errors="coerce")

    # Some rows miss normalized_salary but still provide min/median/max values.
    fallback = pd.to_numeric(frame["med_salary"], errors="coerce")
    min_salary = pd.to_numeric(frame["min_salary"], errors="coerce")
    max_salary = pd.to_numeric(frame["max_salary"], errors="coerce")
    fallback = fallback.fillna((min_salary + max_salary) / 2)

    multiplier = {
        "YEARLY": 1.0,
        "MONTHLY": 12.0,
        "WEEKLY": 52.0,
        "BIWEEKLY": 26.0,
        "HOURLY": 2080.0,
    }
    factor = frame["pay_period"].map(multiplier).fillna(1.0)
    fallback = fallback * factor

    return salary.fillna(fallback)


def _location_parts(frame):
    """Split 'City, ST' into city and state columns for cleaner charts."""
    parts = frame["location"].str.split(",", n=1, expand=True)
    frame["city"] = parts[0].fillna("Unknown").str.strip()
    frame["state"] = parts[1].fillna("Unknown").str.strip() if parts.shape[1] > 1 else "Unknown"
    return frame


def _title_family(title):
    """Group very detailed job titles into a small, useful role family."""
    text = str(title).lower()
    rules = [
        ("data", "Data & Analytics"),
        ("analyst", "Data & Analytics"),
        ("scientist", "Data & Analytics"),
        ("engineer", "Engineering"),
        ("developer", "Engineering"),
        ("programmer", "Engineering"),
        ("software", "Engineering"),
        ("manager", "Management"),
        ("director", "Management"),
        ("executive", "Management"),
        ("sales", "Sales"),
        ("account executive", "Sales"),
        ("customer", "Customer Service"),
        ("support", "Customer Service"),
        ("nurse", "Healthcare"),
        ("health", "Healthcare"),
        ("medical", "Healthcare"),
        ("accountant", "Finance"),
        ("finance", "Finance"),
        ("financial", "Finance"),
        ("teacher", "Education"),
        ("marketing", "Marketing"),
        ("human resources", "Human Resources"),
        ("recruit", "Human Resources"),
        ("project", "Project Management"),
    ]
    for keyword, family in rules:
        if keyword in text:
            return family
    return "Other"


def _clean_postings():
    """Clean the postings table and add analysis-friendly features."""
    frame = _read_raw_postings()

    # Duplicates would make charts and model training misleading.
    frame = frame.drop_duplicates(subset=["job_id"])
    frame = _fill_text_columns(frame)

    frame["annual_salary"] = _annual_salary(frame)
    frame = _location_parts(frame)

    # Keep only believable annual salaries for salary analysis and modelling.
    frame["has_salary"] = frame["annual_salary"].between(
        config.MIN_ANNUAL_SALARY, config.MAX_ANNUAL_SALARY
    )

    frame["role_family"] = frame["title"].apply(_title_family)
    frame["remote_status"] = np.where(
        pd.to_numeric(frame["remote_allowed"], errors="coerce").eq(1),
        "Remote allowed", "Not specified/On-site"
    )

    # Numeric features used by the prediction model.
    frame["views"] = pd.to_numeric(frame["views"], errors="coerce").fillna(0)
    frame["applies"] = pd.to_numeric(frame["applies"], errors="coerce").fillna(0)

    keep = [
        "job_id", "company_name", "title", "role_family", "location", "city",
        "state", "formatted_work_type", "work_type", "formatted_experience_level",
        "remote_status", "pay_period", "currency", "views", "applies",
        "annual_salary", "has_salary"
    ]
    return frame[keep].reset_index(drop=True)


def _clean_job_skills():
    """Join skill abbreviations to readable skill names."""
    job_skills = pd.read_csv(config.JOB_SKILLS_FILE, low_memory=False)
    skill_names = pd.read_csv(config.SKILLS_FILE, low_memory=False)

    job_skills = job_skills.drop_duplicates()
    job_skills = job_skills.merge(skill_names, on="skill_abr", how="left")
    job_skills["skill_name"] = job_skills["skill_name"].fillna(job_skills["skill_abr"])
    return job_skills.reset_index(drop=True)


def load_data(force_rebuild=False):
    """Load cleaned data from cache, or build the cache when missing."""
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    postings_path = config.CACHE_FILE
    skills_path = config.SKILLS_CACHE_FILE

    if force_rebuild or not postings_path.exists() or not skills_path.exists():
        postings = _clean_postings()
        job_skills = _clean_job_skills()
        postings.to_csv(postings_path, index=False)
        job_skills.to_csv(skills_path, index=False)
    else:
        postings = pd.read_csv(postings_path, low_memory=False)
        job_skills = pd.read_csv(skills_path, low_memory=False)

    return postings, job_skills


def salary_data(postings):
    """Return only postings that have a usable annual salary."""
    return postings[postings["has_salary"]].copy()
