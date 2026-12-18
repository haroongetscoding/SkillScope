# SkillScope – Job Market Analysis, Skills Demand and Salary Prediction

SkillScope is a beginner-friendly semester project that analyses an uploaded job market dataset and predicts annual salary from job details.

## 1. Project structure

```text
SkillScope/
|- app.py                         Flask web application and API routes
|- requirements.txt               Python packages needed for the project
|- README.md                      These setup instructions
|- archive/                       Original uploaded dataset (do not edit)
|  |- postings.csv
|  |- jobs/
|  |- companies/
|  |- mappings/
|- backend/
|  |- config.py                   File paths and constants
|  |- data_loader.py              Data cleaning and feature engineering
|  |- analytics.py                Charts and summary calculations
|  |- model.py                    Training, evaluation, and prediction
|- templates/
|  |- index.html                  Dashboard page
|- static/
|  |- css/style.css               Styling
|  |- js/app.js                   Chart.js charts and API calls
|- data/processed/                Cleaned cache files (created automatically)
|- models/                        Trained model file (created automatically)
|- tests/
|  |- test_project.py             Automated checks
```

## 2. Dataset used

The dashboard uses the uploaded dataset in `archive/`, not generated sample data:

- `archive/postings.csv` — primary job postings table (123,849 rows).
- `archive/jobs/job_skills.csv` — job-to-skill mappings.
- `archive/jobs/salaries.csv` — salary records.
- `archive/mappings/skills.csv` — readable skill names.
- `archive/jobs/job_industries.csv` and other company files are kept available for future extension.

The dashboard also shows these file names and live row counts in the **Dataset used** panel.

## 3. Install on Windows

### Step 1 – Install Python

Install Python 3.10 or newer from <https://www.python.org/downloads/windows/>.
During installation, tick **Add Python to PATH**.

### Step 2 – Open a terminal in this folder

In File Explorer, open the `SkillScope` folder, click the address bar, type `cmd`, and press Enter.

### Step 3 – Create and activate a virtual environment

```bat
python -m venv venv
venv\Scripts\activate
```

If activation is blocked, run this first and then repeat the activation command:

```bat
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Step 4 – Install dependencies

```bat
pip install -r requirements.txt
```

### Step 5 – Run the project

```bat
python app.py
```

The first launch cleans the uploaded CSV files and trains the three regression models. This may take a few minutes. Later launches load the saved cache and model and start faster.

Open this address in your browser:

```text
http://127.0.0.1:5000
```

Press `Ctrl + C` in the terminal to stop the server.

## 4. How the project works

1. `backend/data_loader.py` removes duplicate job IDs, fills missing text values with `Unknown`, creates one annual salary column, removes unrealistic salaries, creates location parts and role families, and joins skill names.
2. `backend/analytics.py` calculates every chart value directly from the cleaned uploaded data.
3. `backend/model.py` trains Linear Regression, Decision Tree Regression, and Random Forest Regression on 80% of salary records. It evaluates all models on the remaining 20% using MAE, RMSE, and R², then selects the model with the highest honest test R² score.
4. `app.py` exposes REST API endpoints. `static/js/app.js` calls these endpoints and draws the charts with Chart.js.

## 5. Run the tests

With the virtual environment activated:

```bat
python -m unittest discover -s tests -v
```

## 6. Useful API endpoints

- `/api/dataset-info` – uploaded file names and real row counts
- `/api/options` – real dropdown values
- `/api/summary` – summary cards
- `/api/job-market` – job market charts
- `/api/skills-demand` – skill demand charts
- `/api/salary-analysis` – salary charts
- `/api/model-info` – actual model evaluation results
- `POST /api/predict` – predict annual salary

## 7. Troubleshooting

- **Chart.js does not load:** the dashboard needs internet access the first time it loads Chart.js from the CDN.
- **Port 5000 is busy:** open `app.py` and change `port=5000` to another port such as `5001`.
- **Want to rebuild after changing the dataset:** delete the files inside `data/processed` and `models`, then run `python app.py` again.
- **Prediction shows N/A:** choose a role family, experience level, employment type, and state from the dropdowns.
