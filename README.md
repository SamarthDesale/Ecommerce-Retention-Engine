# 🛡️ E-Commerce Retention Engine & Churn Predictor

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-black?logo=flask)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/scikit--learn-%23F7931E.svg?logo=scikit-learn&logoColor=white)

> **An end-to-end Machine Learning pipeline and interactive microservices dashboard that predicts e-commerce customer churn and automates targeted retention strategies.**

---

## 📌 Project Overview
Customer churn is one of the most expensive problems in the e-commerce industry. This project features a tuned Random Forest Classifier that outputs probabilistic risk scores, deployed via a high-performance **FastAPI inference service**.

The user-facing **Flask Dashboard** allows marketing and support teams to input customer profiles in real-time or upload bulk CSV datasets to instantly trigger automated retention workflows (e.g., promotional offers, support escalations). The frontend features a sleek, interactive business theme with real-time Plotly visualizations.

---

## 🚀 Core Features & Business Logic

1. **Microservices Architecture:**
   * **FastAPI Inference API:** A dedicated REST API serving the machine learning model.
   * **Flask Dashboard:** A sleek, interactive dark-theme business dashboard for data visualization and action routing.
2. **Probabilistic ML Scoring Engine:** 
   * Utilizes `RandomForestClassifier` trained on historical transaction data.
   * Addressed minority class imbalance using **SMOTE** (Synthetic Minority Over-sampling Technique) during training.
3. **Automated Business Rules Routing:**
   * 🔴 **Critical Risk (> 75%):** Automatically triggers high-value retention workflows.
   * 🟡 **Moderate Risk (40% - 75%):** Routes users to re-engagement campaigns.
   * 🟢 **Stable (< 40%):** Preserves marketing budget by continuing standard flows.
4. **Interactive UI (Flask + Plotly):**
   * Features real-time inference and live-polling visualizations including Cohort Analysis, Risk Distribution, Tenure Cohorts, and Complaints Impact.

---

## 📂 Repository Structure

```text
├── fastapi_inference/                  # FastAPI Microservice
│   ├── main.py                         # API routes and inference logic
│   └── model/                          # Serialized Random Forest model
├── flask_dashboard/                    # Flask Web Dashboard
│   ├── app.py                          # Main Flask application
│   ├── static/                         # CSS styling and interactive themes
│   └── templates/                      # HTML templates
├── customer_churn_analysis.ipynb       # Jupyter Notebook (EDA, ML Training)
├── generate_model.ipynb                # Model generation notebook
├── massive_bulk_batch.csv              # Sample dataset for bulk uploads
├── sample_customers.csv                # Sample data for testing dashboard
├── requirements.txt                    # Root project dependencies
└── README.md
```

---

## 💻 Installation & Local Setup
To run this project locally, you need to start both the inference engine and the dashboard.

**1. Clone the repository & Install Dependencies:**
```bash
git clone https://github.com/SamarthDesale/Ecommerce-Retention-Engine.git
cd Ecommerce-Retention-Engine
pip install -r requirements.txt
```

**2. Start the FastAPI Inference Engine:**
```bash
cd fastapi_inference
uvicorn main:app --reload --port 8000
```
*The API will run on `http://localhost:8000`*

**3. Start the Flask Dashboard:**
Open a new terminal window:
```bash
cd flask_dashboard
python app.py
```
*The Dashboard will automatically be available in your browser at `http://localhost:5000`*

---

## 🔮 Future Enhancements
* **Cloud Deployment:** Containerize the services using Docker and deploy via AWS ECS or Kubernetes.
* **Pipeline Orchestration:** Migrate batch-scoring scripts to Apache Airflow for enterprise-level automation.

Created by Samarth Desale — Virtual Data Science Apprentice, 2026.
