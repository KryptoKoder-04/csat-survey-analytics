# Customer Satisfaction (CSAT) Survey Analytics & Predictive Modeling

An end-to-end survey analytics pipeline analyzing **82,779 cleaned customer support survey responses** (24 features) to identify key drivers of customer dissatisfaction, validate operational hypotheses statistically, predict at-risk tickets, and present actionable insights across SQL, Python, and Excel.

---

## Business Problem
Support teams often track headline average CSAT (**4.24 / 5.00**, **82.30% satisfied**) without isolating where dissatisfaction clusters or which operational levers improve outcomes. This analysis audits satisfaction across channels, agent tenure, shift schedules, issue sub-categories, and first-response speed to recommend concrete SLA and training interventions.

> **Dataset Note:** Built on a public, anonymized e-commerce customer support satisfaction survey dataset (`Customer_support_data.csv`, cleaned to 82,779 rows $\times$ 24 columns) for end-to-end analytical demonstration.

---

## Tech Stack & Workflow
* **Data Cleaning & EDA:** Python (`Pandas`, `NumPy`, `Matplotlib`, `Seaborn`)
* **Statistical Validation & Modeling:** `SciPy` (Chi-Square tests of independence), `Scikit-learn` (Logistic Regression, Random Forest, ROC-AUC, Precision/Recall/F1)
* **SQL Analysis:** Aggregations, `HAVING` filters, `CASE WHEN` SLA bucketing, `RANK() OVER` window functions (`queries.sql`)
* **Executive Reporting:** Microsoft Excel (KPI Cards, Pivot Tables, Pivot Charts, Dynamic Slicers)
* **AI-Assisted Workflow:** Built and iterated using **Cursor** to accelerate cleaning, visualization, and reporting boilerplate while manually validating SQL logic, statistical assumptions, and model evaluation.

---

## Key Findings

### 1. Executive KPIs & Overall CSAT Distribution
| Metric | Value |
| :--- | :---: |
| **Cleaned Survey Responses** | **82,779** |
| **Overall Satisfaction Rate (CSAT $\ge$ 4)** | **82.30%** |
| **Mean CSAT Score** | **4.24 / 5.00** |

![CSAT Score Distribution](images/01_csat_distribution.png)

---

### 2. Response Time Is the Sharpest Operational Signal
Uncapped median response time jumps **$4.2\times$** between CSAT 5 (**5.0 mins**) and CSAT 1 (**21.0 mins**), with the steepest drop occurring between 6 minutes (CSAT 4) and 12 minutes (CSAT 3) *(95th percentile display cap: 1,124 minutes)*:

| CSAT Score | Uncapped Median Response Time |
| :---: | :---: |
| **1** | **21.0 mins** |
| **2** | **19.0 mins** |
| **3** | **12.0 mins** |
| **4** | **6.0 mins** |
| **5** | **5.0 mins** |

![Response Time vs CSAT](images/04_response_time_vs_csat.png)

---

### 3. Statistical Validation (Chi-Square Tests of Independence)

#### Channel vs. Satisfaction ($\chi^2 = 174.13$, $\text{dof} = 2$, $p = 1.54 \times 10^{-38}$, min expected count $= 512.6$)
**Email** trails voice channels by nearly **10 percentage points**:

| Channel | Tickets | Satisfaction Rate |
| :--- | :---: | :---: |
| **Email** | 2,896 | **73.17%** |
| **Inbound** | 65,758 | **82.53%** |
| **Outcall** | 14,125 | **83.09%** |

![Channel Satisfaction Breakdown](images/02_channel_satisfaction.png)

#### Agent Tenure vs. Satisfaction ($\chi^2 = 179.27$, $\text{dof} = 4$, $p = 1.07 \times 10^{-37}$, min expected count $= 1,164.2$)
**On Job Training (OJT)** agents handle **29.1%** of all tickets (24,061) at the lowest satisfaction rate (**79.64%**), trailing the peak **61–90 days** cohort (**84.93%**) by **5.3 percentage points**:

| Agent Tenure Bucket | Tickets | Satisfaction Rate |
| :--- | :---: | :---: |
| **On Job Training** | 24,061 | **79.64%** |
| **0–30 Days** | 10,964 | **82.73%** |
| **> 90 Days** | 29,767 | **83.21%** |
| **31–60 Days** | 11,410 | **83.60%** |
| **61–90 Days** | 6,577 | **84.93%** |

![Tenure and Shift CSAT Heatmap](images/03_tenure_shift_heatmap.png)

---

### 4. Lowest-Scoring Issue Sub-Categories
Isolating issue sub-categories (filtered to $\ge 50$ tickets via SQL `HAVING`) highlights the highest-friction customer pain points for root-cause fixes:

![Lowest Scoring Sub-Categories](images/05_lowest_subcategories.png)

---

### 5. Predictive Modeling (Held-Out Test Set: 16,556 Tickets)
Trained binary classifiers to flag dissatisfied tickets (`CSAT <= 3`, minority class at **17.7%** — 2,931 dissatisfied vs. 13,625 satisfied):

| Model | ROC-AUC | Accuracy | Dissatisfied Recall | Dissatisfied Precision | Dissatisfied F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** | **0.667** | 62.7% | **60.9%** (1,784 / 2,931) | **26.2%** | **0.366** |
| **Random Forest** | 0.562 | 72.4% | 26.6% (781 / 2,931) | 24.4% | 0.255 |

* **Key Modeling Takeaway:** Because 82.3% of responses are satisfied, raw accuracy rewards predicting the majority class. **Logistic Regression** delivers stronger ranking separation (**0.667 vs. 0.562 ROC-AUC**) and detects **more than $2\times$ as many dissatisfied tickets** (60.9% vs. 26.6% recall), making it far more practical for proactive customer recovery.

![Model Feature Importance](images/feature_importance.png)

---

## Interactive Excel Dashboard
Built an interactive Excel dashboard featuring top-level KPI cards, Pivot Charts, and dynamic slicers for rapid filtering by channel, shift, and tenure.

![Excel CSAT Dashboard](images/excel_dashboard.png)

---

## SQL Business Queries (`queries.sql`)
Includes 7 structured queries answering core operational questions:
1. Ticket volume, mean CSAT, and satisfaction % by support channel
2. Top 10 lowest-scoring category/sub-category pairs (`HAVING COUNT(*) >= 50`)
3. Agent tenure bucket $\times$ shift performance breakdown
4. Satisfaction rate across response-time SLA buckets (`0–5`, `5–30`, `30–120`, `> 120 mins`)
5. Satisfaction rate across connected handling time buckets (non-null calls)
6. Top 10 complaint cities ranked via `RANK() OVER (ORDER BY COUNT(*) DESC)`
7. Top 3 supervisors per shift ranked via `RANK() OVER (PARTITION BY agent_shift ORDER BY AVG(is_satisfied) DESC)`

---

## Actionable Recommendations
1. **Enforce a < 10-Minute First-Response SLA:** Median response time is **5–6 minutes** for CSAT 4–5 vs. **19–21 minutes** for CSAT 1–2. Prioritizing queue triage to cut wait times under 10 minutes offers the strongest immediate lift.
2. **Overhaul Email Support Workflows:** Email lags Inbound and Outcall by **~10 percentage points** (73.17% vs. 82.53%–83.09%). Introduce automated routing, faster SLA alerts, and structured response templates for Email tickets.
3. **Add QA & Routing Guardrails for OJT Agents:** OJT handles **29.1%** of total volume at the lowest CSAT (**79.64%**). Route complex, low-scoring sub-categories away from OJT queues and pair new agents with top-performing shift supervisors identified in SQL Query 7.
4. **Trigger Proactive Recovery via Risk Scoring:** Use Logistic Regression probability scores (**60.9%** dissatisfied recall) to flag high-risk tickets for supervisor follow-up before negative sentiment locks in.

---

## Repository Structure
```text
├── clean_data.py          # Data cleaning, missing-value handling & feature engineering
├── queries.sql            # 7 operational SQL queries (aggregations, CASE buckets, window functions)
├── analysis.ipynb         # Exploratory charts, Chi-Square hypothesis tests & ML model evaluation
├── images/                # 7 exported Python visualizations & Excel dashboard screenshot
└── README.md              # Project overview, statistical findings & recommendations
```