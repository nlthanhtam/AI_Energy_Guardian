<div align="center">

# ⚡ AI Energy Guardian

**AI-Powered Electricity Forecasting, Anomaly Detection & EVN Bill Simulator**

![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-RBAC%20DB-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

*Đồ án dự đoán, giám sát điện năng tiêu thụ và cảnh báo bất thường cho hộ gia đình & thiết bị.*

</div>

---

## 🌟 Overview

**AI Energy Guardian** is an end-to-end electricity monitoring and forecasting web application built with **Python**, **Streamlit**, and **scikit-learn**. It combines machine learning models for load forecasting with rule-based anomaly detection, EVN tiered electricity billing simulation, What-If scenario analysis, and role-based access control (RBAC).

---

## ✨ Key Features

- **Electricity Consumption Forecasting** — Dual-branch prediction pipeline using:
  - *Appliances branch* (`15 CORE_FEATURES`) with pre-trained models (`WEB/models/*.pkl`) and SHA-256 integrity verification (`model_loader.py`).
  - *Household Ridge branch* trained on minute-level household electric power consumption data.
- **Rule-Based Anomaly Detection** — Threshold-based detection of unusual consumption spikes (`anomaly_detection.py`).
- **EVN Electricity Bill Estimator** — Calculates tiered residential electricity costs according to EVN pricing.
- **What-If Simulation** — Explore how usage changes affect projected consumption and monthly costs.
- **Role-Based Web UI (RBAC)** — Dedicated Streamlit views for **User** (`views/user/`) and **Admin** (`views/admin/`) backed by SQLite (`energy_guardian.db`).
- **Reproducible Experiments & Health Monitoring** — CLI scripts for offline evaluation (`train_local.py --eval-only`, `evaluate_experiments.py`) and health checks (`monitor_health.py --once`).

---

## 🏗️ Project Structure

```text
AI_Energy_Guardian/
├── Báo cáo ĐỀ TÀI 7.docx          # Project report (Vietnamese)
└── WEB/
    ├── app.py                     # Streamlit entry point & RBAC navigation
    ├── monitor_health.py          # System health check CLI
    ├── requirements.txt           # Python dependencies
    ├── run_app.bat                # Windows quick launcher
    ├── README.md                  # Detailed Vietnamese setup guide
    ├── assets/                    # UI assets
    ├── database/
    │   └── energydata_complete.csv
    ├── models/                    # Saved ML models (*.pkl)
    ├── reports/                   # Generated experiment outputs
    ├── src/                       # Preprocessing, training, evaluation, EVN calc, SQLite DB
    └── views/                     # User & Admin Streamlit pages
```

---

## 🚀 Quick Start (Windows)

### Prerequisites
- Python **3.12** or **3.13**
- *(Note)* The Household branch expects `individual+household+electric+power+consumption/household_power_consumption.txt` when running household data statistics or training.

### Installation & Run

```powershell
cd WEB
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Optional: run reproducible checks without overwriting saved models
python -m src.train_local --eval-only
python -m src.evaluate_experiments
python monitor_health.py --once

# Launch Streamlit web app
.\run_app.bat
# Or run directly:
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser.

### Local Demo Accounts

On first launch, a new local SQLite database (`WEB/database/energy_guardian.db`) is initialized with default demo accounts (for **local demo only**):

| Role | Username | Default Password |
| :--- | :--- | :--- |
| Admin | `admin` | `admin123` |
| User | `user1` | `user123` |

---

## 📄 Documentation

For the original detailed Vietnamese guide, see [`WEB/README.md`](./WEB/README.md).

## 📝 License

This project is licensed under the [MIT License](./LICENSE).
