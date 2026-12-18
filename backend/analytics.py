"""Analytics helpers: every number returned here comes from the uploaded CSV data."""
import numpy as np
import pandas as pd

from backend import config


def _clean_filter(value, allowed=None):
    """Convert a query value into a safe string used for filtering."""
    if value is None:
        return None
    value = str(value).strip()
    if not value or value.lower() in {"all", "any", ""}:
        return None
    if allowed is not None and value not in allowed:
        return None
    return value


def filter_postings(postings, job_skills=None, args=None):
    """Apply dashboard filters shared by charts and summary cards."""
    args = args or {}
    filtered = postings

    search = _clean_filter(args.get("search"))
    if search:
        term = search.lower()
        mask = (
            filtered["title"].str.lower().str.contains(term, na=False)
            | filtered["company_name"].str.lower().str.contains(term, na=False)
            | filtered["location"].str.lower().str.contains(term, na=False)
        )
        filtered = filtered[mask]

    state = _clean_filter(args.get("state"))
    if state:
        filtered = filtered[filtered["state"] == state]

    experience = _clean_filter(args.get("experience"))
    if experience:
        filtered = filtered[filtered["formatted_experience_level"] == experience]

    work_type = _clean_filter(args.get("work_type"))
    if work_type:
        filtered = filtered[filtered["formatted_work_type"] == work_type]

    role_family = _clean_filter(args.get("role_family"))
    if role_family:
        filtered = filtered[filtered["role_family"] == role_family]

    remote = _clean_filter(args.get("remote"))
    if remote == "Remote allowed":
        filtered = filtered[filtered["remote_status"] == "Remote allowed"]

    salary_only = str(args.get("salary_only", "")).lower() in {"1", "true", "yes"}
    if salary_only:
        filtered = filtered[filtered["has_salary"]]

    if job_skills is not None:
        skill = _clean_filter(args.get("skill"))
        if skill:
            matched_jobs = job_skills[job_skills["skill_name"] == skill]["job_id"]
            filtered = filtered[filtered["job_id"].isin(matched_jobs)]

    return filtered


def value_counts(series, top_n=config.TOP_N):
    """Return chart-friendly labels and counts for a pandas Series."""
    counts = series.fillna("Unknown").value_counts().head(top_n)
    return {
        "labels": [str(label) for label in counts.index.tolist()],
        "values": [int(value) for value in counts.tolist()]
    }


def _money(value):
    """Round money values for clean display in the dashboard."""
    if value is None or pd.isna(value):
        return None
    return round(float(value), 2)


def get_filter_options(postings, job_skills):
    """Provide real values from the dataset for dropdown menus."""
    def choices(series):
        return [str(item) for item in sorted(series.dropna().unique().tolist())]

    # Frequent salaried job titles are useful choices for the prediction form.
    salary_rows = postings[postings["has_salary"]]
    title_counts = salary_rows["title"].value_counts()
    common_titles = title_counts[title_counts >= config.MIN_TITLE_RECORDS].index.tolist()

    return {
        "states": choices(postings["state"]),
        "experiences": choices(postings["formatted_experience_level"]),
        "work_types": choices(postings["formatted_work_type"]),
        "role_families": choices(postings["role_family"]),
        "skills": choices(job_skills["skill_name"]),
        "job_titles": [str(title) for title in sorted(common_titles)],
    }


def get_summary(filtered):
    """Headline numbers shown in the overview cards."""
    salaries = filtered.loc[filtered["has_salary"], "annual_salary"]
    return {
        "total_jobs": int(len(filtered)),
        "companies": int(filtered["company_name"].nunique()),
        "locations": int(filtered["location"].nunique()),
        "salary_records": int(len(salaries)),
        "median_salary": _money(salaries.median()) if len(salaries) else None,
        "remote_jobs": int((filtered["remote_status"] == "Remote allowed").sum())
    }


def get_job_market(filtered):
    """Charts describing where and what kinds of jobs are available."""
    salary_rows = filtered[filtered["has_salary"]]
    by_state = (
        salary_rows.groupby("state")["annual_salary"]
        .agg(jobs="count", median_salary="median")
        .sort_values("jobs", ascending=False)
        .head(config.TOP_N)
        .reset_index()
    )

    return {
        "top_titles": value_counts(filtered["title"]),
        "top_locations": value_counts(filtered["location"]),
        "work_types": value_counts(filtered["formatted_work_type"]),
        "experience_levels": value_counts(filtered["formatted_experience_level"]),
        "role_families": value_counts(filtered["role_family"]),
        "salary_by_state": {
            "labels": by_state["state"].astype(str).tolist(),
            "jobs": by_state["jobs"].astype(int).tolist(),
            "median_salary": [_money(v) for v in by_state["median_salary"]]
        }
    }


def get_skills_demand(filtered, job_skills):
    """Skill demand computed from the job_skills.csv mappings."""
    merged = filtered[["job_id"]].merge(job_skills, on="job_id", how="inner")
    totals = merged["skill_name"].value_counts()
    top_skills = totals.head(config.TOP_N)

    salary_rows = filtered[filtered["has_salary"]]
    median_by_skill = []
    for skill in top_skills.index:
        job_ids = job_skills.loc[job_skills["skill_name"] == skill, "job_id"]
        salaries = salary_rows.loc[
            salary_rows["job_id"].isin(job_ids), "annual_salary"
        ]
        median_by_skill.append(_money(salaries.median()) if len(salaries) else None)

    return {
        "top_skills": {
            "labels": [str(item) for item in top_skills.index.tolist()],
            "values": [int(value) for value in top_skills.tolist()]
        },
        "median_salary_by_skill": {
            "labels": [str(item) for item in top_skills.index.tolist()],
            "values": median_by_skill
        },
        "skills_per_job": {
            "labels": ["0 skills", "1 skill", "2 skills", "3 skills"],
            "values": [
                int((merged.groupby("job_id").size() == n).sum()) for n in range(4)
            ]
        },
        "matched_jobs": int(merged["job_id"].nunique()),
        "total_skill_links": int(len(merged))
    }


def _group_salary(filtered, column, top_n=config.TOP_N):
    """Median salary grouped by a categorical column."""
    grouped = (
        filtered.groupby(column)["annual_salary"]
        .agg(jobs="count", median_salary="median", average_salary="mean")
        .sort_values("jobs", ascending=False)
        .head(top_n)
        .reset_index()
    )
    return {
        "labels": [str(value) for value in grouped[column].tolist()],
        "jobs": grouped["jobs"].astype(int).tolist(),
        "median_salary": [_money(v) for v in grouped["median_salary"]],
        "average_salary": [_money(v) for v in grouped["average_salary"]]
    }


def get_salary_analysis(filtered):
    """Salary distribution, comparison, and percentile statistics."""
    salary_rows = filtered[filtered["has_salary"]]
    salaries = salary_rows["annual_salary"]

    percentiles = {
        "label": "Annual salary percentiles",
        "p10": _money(salaries.quantile(0.10)) if len(salaries) else None,
        "p25": _money(salaries.quantile(0.25)) if len(salaries) else None,
        "median": _money(salaries.median()) if len(salaries) else None,
        "p75": _money(salaries.quantile(0.75)) if len(salaries) else None,
        "p90": _money(salaries.quantile(0.90)) if len(salaries) else None,
    }

    bins = [config.MIN_ANNUAL_SALARY, 50000, 75000, 100000, 150000, 200000,
            config.MAX_ANNUAL_SALARY]
    labels = ["$10k-50k", "$50k-75k", "$75k-100k", "$100k-150k", "$150k-200k", "$200k+"]
    distribution = pd.cut(salaries, bins=bins, labels=labels, include_lowest=True)
    distribution_counts = distribution.value_counts().reindex(labels, fill_value=0)

    return {
        "records": int(len(salaries)),
        "median_salary": _money(salaries.median()) if len(salaries) else None,
        "mean_salary": _money(salaries.mean()) if len(salaries) else None,
        "distribution": {
            "labels": labels,
            "values": [int(v) for v in distribution_counts.tolist()]
        },
        "by_experience": _group_salary(salary_rows, "formatted_experience_level"),
        "by_work_type": _group_salary(salary_rows, "formatted_work_type"),
        "by_role_family": _group_salary(salary_rows, "role_family"),
        "percentiles": percentiles
    }
