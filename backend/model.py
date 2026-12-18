"""Train, evaluate, save, and use salary prediction models."""
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

from backend import config, data_loader


FEATURE_COLUMNS = [
    "role_family", "job_title", "formatted_experience_level",
    "formatted_work_type", "state", "remote_status"
]


def _prepare_training_data(postings, job_skills):
    """Create the feature table used by all three regression models."""
    salaries = data_loader.salary_data(postings)

    # Count skills listed for each posting to add one extra useful feature.
    skill_counts = (
        job_skills.groupby("job_id").size().rename("skill_count").reset_index()
    )
    salaries = salaries.merge(skill_counts, on="job_id", how="left")
    salaries["skill_count"] = salaries["skill_count"].fillna(0)

    # Rare titles become "Other" so the model can still learn useful patterns.
    title_counts = salaries["title"].value_counts()
    common_titles = title_counts[title_counts >= config.MIN_TITLE_RECORDS].index
    salaries["job_title"] = salaries["title"].where(
        salaries["title"].isin(common_titles), "Other"
    )

    features = salaries[FEATURE_COLUMNS + ["skill_count"]].copy()
    for column in FEATURE_COLUMNS:
        features[column] = features[column].fillna("Unknown").astype(str)
    target = salaries["annual_salary"].astype(float)
    return features, target


def build_pipeline(model):
    """Wrap a regression model with one-hot encoding for text columns."""
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    preprocessor = ColumnTransformer([
        ("categories", encoder, FEATURE_COLUMNS)
    ])
    return Pipeline([
        ("preprocessor", preprocessor),
        ("model", model)
    ])


def _metric_values(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mse)),
        "r2": float(r2_score(y_true, y_pred))
    }


def train_models(postings, job_skills):
    """Train three models, compare them honestly, and keep the best one."""
    features, target = _prepare_training_data(postings, job_skills)

    X_train, X_test, y_train, y_test = train_test_split(
        features, target, test_size=0.20, random_state=42
    )

    candidates = {
        "Linear Regression": LinearRegression(),
        "Decision Tree Regression": DecisionTreeRegressor(
            max_depth=8, min_samples_leaf=20, random_state=42
        ),
        "Random Forest Regression": RandomForestRegressor(
            n_estimators=120, max_depth=14, min_samples_leaf=8,
            random_state=42, n_jobs=-1
        )
    }

    results = {}
    fitted = {}
    for name, estimator in candidates.items():
        pipeline = build_pipeline(estimator)
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        results[name] = {
            **_metric_values(y_test, predictions),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test))
        }
        fitted[name] = pipeline

    # Highest R² is the selection rule; RMSE is also reported for clarity.
    best_name = max(results, key=lambda name: results[name]["r2"])
    best_model = fitted[best_name]

    # Retrain the chosen model on all usable salary rows for final predictions.
    final_model = build_pipeline(candidates[best_name])
    final_model.fit(features, target)

    package = {
        "model": final_model,
        "model_name": best_name,
        "results": results,
        "feature_columns": FEATURE_COLUMNS + ["skill_count"],
        "training_rows": int(len(features)),
        "salary_range": [float(target.min()), float(target.max())]
    }

    config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(package, config.MODEL_FILE)
    return package


def load_or_train(postings, job_skills, force_retrain=False):
    """Load the saved trained model, or train it when the file is missing."""
    if force_retrain or not config.MODEL_FILE.exists():
        return train_models(postings, job_skills)
    try:
        return joblib.load(config.MODEL_FILE)
    except Exception:
        # A broken/outdated model file is safely rebuilt from the real dataset.
        return train_models(postings, job_skills)


def predict_salary(package, job_details):
    """Predict annual salary for user-entered job details."""
    role_family = str(job_details.get("role_family", "Other"))
    job_title = str(job_details.get("job_title", "Other")) or "Other"
    experience = str(job_details.get("experience", "Unknown"))
    work_type = str(job_details.get("work_type", "Unknown"))
    state = str(job_details.get("state", "Unknown"))
    remote_status = str(job_details.get("remote_status", "Not specified/On-site"))
    skill_count = float(job_details.get("skill_count", 0))

    row = pd.DataFrame([{
        "role_family": role_family,
        "job_title": job_title,
        "formatted_experience_level": experience,
        "formatted_work_type": work_type,
        "state": state,
        "remote_status": remote_status,
        "skill_count": skill_count
    }])

    prediction = package["model"].predict(row)[0]
    prediction = float(np.clip(prediction, config.MIN_ANNUAL_SALARY, config.MAX_ANNUAL_SALARY))
    return round(prediction, 2)
