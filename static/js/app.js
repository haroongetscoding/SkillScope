// Shared helpers for the SkillScope dashboard.
const $ = (id) => document.getElementById(id);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));
const moneyFormat = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD", maximumFractionDigits: 0
});

const number = (value) => Number(value || 0).toLocaleString("en-US");
const money = (value) => value == null || Number.isNaN(Number(value))
  ? "N/A" : moneyFormat.format(Number(value));

const palette = ["#2dd4bf", "#60a5fa", "#fbbf24", "#a78bfa", "#fb7185",
  "#34d399", "#22d3ee", "#f472b6", "#a3e635", "#fb923c", "#94a3b8", "#14b8a6"];

const chartReady = typeof Chart !== "undefined";
if (chartReady) {
  Chart.defaults.color = "#91acb9";
  Chart.defaults.font.family = "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Arial, sans-serif";
}
const charts = {};

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2200);
}

function drawChart(id, type, labels, values, options = {}) {
  const canvas = $(id);
  if (!canvas) return;

  if (!chartReady) {
    canvas.parentElement.textContent = "Chart.js could not load. Check your internet connection and refresh.";
    canvas.parentElement.classList.add("chart-fallback");
    return;
  }

  if (charts[id]) charts[id].destroy();
  const isDoughnut = type === "doughnut";
  charts[id] = new Chart(canvas, {
    type,
    data: {
      labels,
      datasets: [{
        label: options.label || "Count",
        data: values,
        backgroundColor: isDoughnut
          ? labels.map((_, index) => palette[index % palette.length])
          : "rgba(45, 212, 191, 0.78)",
        borderColor: isDoughnut ? "rgba(6, 17, 32, 0.9)" : "rgba(45, 212, 191, 0.95)",
        borderWidth: isDoughnut ? 2 : 0,
        borderRadius: isDoughnut ? 0 : 6,
        borderSkipped: false
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: isDoughnut, position: "bottom", labels: {boxWidth: 10, padding: 12}},
        tooltip: {
          callbacks: {
            label: (context) => {
              const parsed = context.parsed;
              const value = parsed && typeof parsed === "object" ? parsed.y : parsed;
              return `${context.dataset.label}: ${options.money ? money(value) : number(value)}`;
            }
          }
        }
      },
      scales: isDoughnut ? {} : {
        x: {
          grid: { color: "rgba(145, 172, 185, 0.07)" },
          ticks: { maxRotation: 50, minRotation: 30, font: {size: 10} }
        },
        y: {
          beginAtZero: true,
          grid: { color: "rgba(145, 172, 185, 0.07)" },
          ticks: {
            font: {size: 10},
            callback: (value) => options.money ? "$" + value : value
          }
        }
      }
    }
  });
}

function filterQuery() {
  const params = new URLSearchParams();
  const fields = {
    search: $("searchInput").value,
    state: $("stateFilter").value,
    experience: $("experienceFilter").value,
    work_type: $("workTypeFilter").value,
    role_family: $("roleFamilyFilter").value,
    skill: $("skillFilter").value
  };
  Object.entries(fields).forEach(([key, value]) => {
    if (value) params.set(key, value);
  });
  if ($("remoteFilter").checked) params.set("remote", "Remote allowed");
  if ($("salaryOnlyFilter").checked) params.set("salary_only", "true");
  return params.toString();
}

async function apiGet(path, useFilters = true) {
  const query = useFilters ? filterQuery() : "";
  const response = await fetch(`${path}${query ? "?" + query : ""}`);
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

function fillSelect(id, values, firstLabel) {
  const select = $(id);
  select.replaceChildren(new Option(firstLabel, ""));
  values.forEach((value) => select.appendChild(new Option(value, value)));
}

function fillDataList(id, values) {
  const list = $(id);
  list.replaceChildren();
  values.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    list.appendChild(option);
  });
}

function updateFilterCount() {
  const count = Array.from(new URLSearchParams(filterQuery()).keys()).length;
  const badge = $("activeFilterCount");
  badge.textContent = count ? `${count} filter${count > 1 ? "s" : ""} active` : "No filters active";
  badge.classList.toggle("active", count > 0);
}

async function loadOptions() {
  const data = await apiGet("/api/options", false);
  fillSelect("stateFilter", data.states, "All states");
  fillSelect("experienceFilter", data.experiences, "All levels");
  fillSelect("workTypeFilter", data.work_types, "All types");
  fillSelect("roleFamilyFilter", data.role_families, "All role families");
  fillSelect("skillFilter", data.skills, "All skills");
  fillSelect("predictExperience", data.experiences.filter((v) => v !== "Unknown"), "Select level");
  fillSelect("predictWorkType", data.work_types.filter((v) => v !== "Unknown"), "Select type");
  fillSelect("predictState", data.states.filter((v) => v !== "Unknown"), "Select state");
  fillSelect("predictRole", data.role_families, "Select role family");
  fillDataList("jobTitlesList", data.job_titles);
}

async function loadDatasetInfo() {
  const data = await apiGet("/api/dataset-info", false);
  $("datasetPostings").textContent = number(data.total_postings);
  $("datasetSalaryRows").textContent = number(data.salary_records);
  $("datasetCompanies").textContent = number(data.companies);
  $("datasetSkills").textContent = number(data.skills);
  $("datasetSupportingFiles").textContent = data.supporting_files.join("  |  ");
  $("sidebarRows").textContent = `${number(data.total_postings)} postings loaded`;
}

function renderPercentiles(percentiles) {
  const container = $("percentileList");
  container.replaceChildren();
  Object.entries(percentiles)
    .filter(([key]) => key !== "label")
    .forEach(([key, value]) => {
      const box = document.createElement("div");
      const label = document.createElement("span");
      const amount = document.createElement("strong");
      label.textContent = key.toUpperCase();
      amount.textContent = money(value);
      box.append(label, amount);
      container.appendChild(box);
    });
}

async function loadDashboard(notify = true) {
  try {
    updateFilterCount();
    if (notify) showToast("Updating dashboard...");

    const [summary, market, skills, salaries] = await Promise.all([
      apiGet("/api/summary"), apiGet("/api/job-market"),
      apiGet("/api/skills-demand"), apiGet("/api/salary-analysis")
    ]);

    $("cardJobs").textContent = number(summary.total_jobs);
    $("cardCompanies").textContent = number(summary.companies);
    $("cardLocations").textContent = number(summary.locations);
    $("cardSalaries").textContent = number(summary.salary_records);
    $("cardMedian").textContent = money(summary.median_salary);
    $("cardRemote").textContent = number(summary.remote_jobs);

    drawChart("titlesChart", "bar", market.top_titles.labels, market.top_titles.values);
    drawChart("workTypesChart", "doughnut", market.work_types.labels, market.work_types.values);
    drawChart("experienceChart", "bar", market.experience_levels.labels, market.experience_levels.values);
    drawChart("locationsChart", "bar", market.top_locations.labels, market.top_locations.values);
    drawChart("roleFamilyChart", "doughnut", market.role_families.labels, market.role_families.values);
    drawChart("stateSalaryChart", "bar", market.salary_by_state.labels,
      market.salary_by_state.median_salary, {label: "Median salary", money: true});

    $("skillJobs").textContent = number(skills.matched_jobs);
    $("skillLinks").textContent = number(skills.total_skill_links);
    drawChart("skillsChart", "bar", skills.top_skills.labels, skills.top_skills.values);
    drawChart("skillsPerJobChart", "doughnut", skills.skills_per_job.labels, skills.skills_per_job.values);
    drawChart("skillSalaryChart", "bar", skills.median_salary_by_skill.labels,
      skills.median_salary_by_skill.values, {label: "Median salary", money: true});

    $("salaryRecords").textContent = number(salaries.records);
    $("salaryMedian").textContent = money(salaries.median_salary);
    $("salaryMean").textContent = money(salaries.mean_salary);
    drawChart("salaryDistributionChart", "bar", salaries.distribution.labels, salaries.distribution.values);
    drawChart("salaryExperienceChart", "bar", salaries.by_experience.labels,
      salaries.by_experience.median_salary, {label: "Median salary", money: true});
    drawChart("salaryWorkTypeChart", "bar", salaries.by_work_type.labels,
      salaries.by_work_type.median_salary, {label: "Median salary", money: true});
    drawChart("salaryFamilyChart", "bar", salaries.by_role_family.labels,
      salaries.by_role_family.median_salary, {label: "Median salary", money: true});
    renderPercentiles(salaries.percentiles);

    if (notify) showToast("Dashboard updated from real data");
  } catch (error) {
    console.error(error);
    showToast("Could not load dashboard data");
  }
}

async function loadModelInfo() {
  const data = await apiGet("/api/model-info", false);
  $("predictionModel").textContent = `Selected model: ${data.selected_model}`;
  const container = $("modelMetrics");
  container.replaceChildren();

  Object.entries(data.results).forEach(([name, values]) => {
    const selected = name === data.selected_model;
    const row = document.createElement("div");
    row.className = "model-row";
    const head = document.createElement("div");
    head.className = "model-row-head";
    const title = document.createElement("strong");
    const score = document.createElement("span");
    const stats = document.createElement("div");
    title.textContent = selected ? `${name} (selected)` : name;
    if (selected) title.className = "selected";
    score.textContent = `R² ${values.r2.toFixed(3)}`;
    stats.className = "model-stats";
    stats.textContent = `MAE ${money(values.mae)}  |  RMSE ${money(values.rmse)}`;
    head.append(title, score);
    row.append(head, stats);
    container.appendChild(row);
  });
}

const sectionLabels = {
  overview: "Overview",
  "job-market": "Job Market",
  "skills-demand": "Skills Demand",
  "salary-analysis": "Salary Analysis",
  "salary-prediction": "Salary Prediction"
};

function setActiveNav(id) {
  $$(".nav-link").forEach((link) => {
    link.classList.toggle("active", link.getAttribute("href") === `#${id}`);
  });
  $("currentSection").textContent = sectionLabels[id] || "Overview";
}

function setSidebar(open) {
  $("sidebar").classList.toggle("open", open);
  $("sidebarBackdrop").classList.toggle("show", open);
  document.body.classList.toggle("nav-open", open);
  $("menuToggle").setAttribute("aria-expanded", String(open));
  $("menuToggle").setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
}

function goToSection(id) {
  const target = $(id);
  if (!target) return;
  target.scrollIntoView({behavior: "smooth", block: "start"});
  setActiveNav(id === "dataset" ? "overview" : id);
  setSidebar(false);
}

$$(".nav-link").forEach((link) => {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    goToSection(link.getAttribute("href").slice(1));
  });
});

$$("[data-scroll]").forEach((element) => {
  element.addEventListener("click", (event) => {
    event.preventDefault();
    goToSection(element.dataset.scroll);
  });
});

$("menuToggle").addEventListener("click", () => {
  setSidebar(!$("sidebar").classList.contains("open"));
});
$("sidebarBackdrop").addEventListener("click", () => setSidebar(false));
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setSidebar(false);
});
window.addEventListener("resize", () => {
  if (window.innerWidth > 1020) setSidebar(false);
});

if (typeof IntersectionObserver !== "undefined") {
  const observer = new IntersectionObserver((entries) => {
    const visible = entries
      .filter((entry) => entry.isIntersecting)
      .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
    if (visible) setActiveNav(visible.target.id);
  }, {rootMargin: "-15% 0px -65% 0px", threshold: [0, 0.1, 0.5]});
  Object.keys(sectionLabels).forEach((id) => {
    const section = $(id);
    if (section) observer.observe(section);
  });
}

$("toggleFilters").addEventListener("click", () => {
  const collapsed = $("filterGrid").classList.toggle("collapsed");
  $("toggleFilters").textContent = collapsed ? "Show filters" : "Hide filters";
  $("toggleFilters").setAttribute("aria-expanded", String(!collapsed));
});

let filterTimer;
$$(".filter-panel input, .filter-panel select").forEach((element) => {
  const changed = () => {
    clearTimeout(filterTimer);
    filterTimer = setTimeout(() => loadDashboard(false), 220);
  };
  element.addEventListener("change", changed);
  if (element.type === "search") element.addEventListener("input", changed);
});

$("resetFilters").addEventListener("click", () => {
  ["searchInput", "stateFilter", "experienceFilter", "workTypeFilter",
    "roleFamilyFilter", "skillFilter"].forEach((id) => { $(id).value = ""; });
  $("remoteFilter").checked = false;
  $("salaryOnlyFilter").checked = false;
  loadDashboard();
});

$("predictionForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!$("predictionForm").reportValidity()) return;

  const details = {
    role_family: $("predictRole").value,
    job_title: $("predictTitle").value.trim(),
    experience: $("predictExperience").value,
    work_type: $("predictWorkType").value,
    state: $("predictState").value,
    remote_status: $("predictRemote").value,
    skill_count: Number($("predictSkills").value || 0)
  };

  try {
    showToast("Estimating salary...");
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(details)
    });
    if (!response.ok) throw new Error(`Request failed: ${response.status}`);
    const result = await response.json();
    $("predictionValue").textContent = `${money(result.predicted_salary)} / year`;
    $("predictionModel").textContent = `Model: ${result.model_name}`;
    showToast("Estimate ready");
  } catch (error) {
    console.error(error);
    showToast("Prediction failed");
  }
});

showToast("Connecting to uploaded dataset...");
loadOptions()
  .then(() => Promise.all([loadDashboard(false), loadModelInfo(), loadDatasetInfo()]))
  .then(() => showToast("Dashboard ready"))
  .catch((error) => {
    console.error(error);
    showToast("Could not initialize dashboard");
  });
