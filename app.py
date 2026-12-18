"""Flask application and API endpoints for the SkillScope dashboard."""
from flask import Flask, jsonify, render_template, request

from backend import analytics, config, data_loader, model

app = Flask(__name__)

# Data and model are loaded once when the server starts.
POSTINGS, JOB_SKILLS = data_loader.load_data()
MODEL_PACKAGE = model.load_or_train(POSTINGS, JOB_SKILLS)


@app.route("/")
def home():
    """Show the dashboard page."""
    return render_template("index.html")


@app.route("/api/dataset-info")
def dataset_info():
    """Describe the uploaded files used by this dashboard."""
    salary_rows = POSTINGS[POSTINGS["has_salary"]]
    supporting_files = [
        config.JOB_SKILLS_FILE,
        config.SALARIES_FILE,
        config.SKILLS_FILE
    ]
    return jsonify({
        "primary_file": str(config.POSTINGS_FILE.relative_to(config.BASE_DIR)).replace("\\", "/"),
        "supporting_files": [
            str(path.relative_to(config.BASE_DIR)).replace("\\", "/")
            for path in supporting_files
        ],
        "total_postings": int(len(POSTINGS)),
        "salary_records": int(len(salary_rows)),
        "companies": int(POSTINGS["company_name"].nunique()),
        "skills": int(JOB_SKILLS["skill_name"].nunique()),
        "skill_links": int(len(JOB_SKILLS))
    })


@app.route("/api/options")
def options():
    """Dropdown values taken directly from the uploaded dataset."""
    return jsonify(analytics.get_filter_options(POSTINGS, JOB_SKILLS))


@app.route("/api/summary")
def summary():
    """Summary cards for the current filters."""
    filtered = analytics.filter_postings(POSTINGS, JOB_SKILLS, request.args)
    return jsonify(analytics.get_summary(filtered))


@app.route("/api/job-market")
def job_market():
    """Job market charts for the current filters."""
    filtered = analytics.filter_postings(POSTINGS, JOB_SKILLS, request.args)
    return jsonify(analytics.get_job_market(filtered))


@app.route("/api/skills-demand")
def skills_demand():
    """Skill demand charts for the current filters."""
    filtered = analytics.filter_postings(POSTINGS, JOB_SKILLS, request.args)
    return jsonify(analytics.get_skills_demand(filtered, JOB_SKILLS))


@app.route("/api/salary-analysis")
def salary_analysis():
    """Salary charts for the current filters."""
    filtered = analytics.filter_postings(POSTINGS, JOB_SKILLS, request.args)
    return jsonify(analytics.get_salary_analysis(filtered))


@app.route("/api/model-info")
def model_info():
    """Return honest evaluation results for the three trained models."""
    return jsonify({
        "selected_model": MODEL_PACKAGE["model_name"],
        "results": MODEL_PACKAGE["results"],
        "training_rows": MODEL_PACKAGE["training_rows"],
        "salary_range": MODEL_PACKAGE["salary_range"]
    })


@app.route("/api/predict", methods=["POST"])
def predict():
    """Estimate annual salary from user-entered job details."""
    details = request.get_json(silent=True) or {}
    prediction = model.predict_salary(MODEL_PACKAGE, details)
    return jsonify({
        "predicted_salary": prediction,
        "model_name": MODEL_PACKAGE["model_name"]
    })


if __name__ == "__main__":
    # debug=False keeps the project simple and safe for a local presentation.
    app.run(debug=False, host="127.0.0.1", port=5000)
