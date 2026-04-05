# 🗺️ MapLeads - Google Maps Business Scraper

A **100% local, Docker-free Flask web application** for direct Google Maps scraping, data processing, and automated email outreach. Powered by Python and Playwright.

## 🚀 Features

- **Direct Google Maps Scraper**: Pure Python + Playwright to navigate, scroll, and extract data directly from Google Maps.
- **Data Pipeline**: Automated cleaning, deduplication, and multi-criteria filtering of leads.
- **Email Miner**: Scans business websites (homepage, contact, about, etc.) to extract contact emails.
- **Automated Outreach**: Send personalized emails with smart position matching and resume attachments.
- **Smart Deduplication**: Prevents re-contacting the same leads across different sessions via `sent_log.json`.
- **Modern Dark UI**: Professional dashboard with real-time progress updates via Server-Sent Events (SSE).
- **Session Management**: Keep track of multiple scraping jobs and manual CSV uploads.
- **Zero Docker**: Runs with a simple `python run.py`.

---

## 🛠️ Installation

### 1. Prerequisites
- Python 3.8+
- [Git](https://git-scm.com/)

### 2. Setup Project
```bash
# Clone the repository
git clone https://github.com/your-repo/mapleads.git
cd mapleads

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# CRITICAL: Install Playwright Chromium (one-time, ~200MB)
playwright install chromium
```

### 3. Configuration
Rename the provided `.env` (if applicable) or create one with your settings:
```env
FLASK_SECRET_KEY=your-secret-key
FLASK_DEBUG=True

# SMTP Email (for outreach)
SMTP_EMAIL=your@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587

# Scraper Behaviour
SCRAPER_HEADLESS=True  # Set to False to watch the browser scrape
```

---

## 🚦 How to Run

Simply run the entry script:
```bash
python run.py
```
Open your browser at **[http://localhost:5000](http://localhost:5000)**.

---

## 📖 Usage Guide

### 1. Dashboard
Monitor your total leads, categories, and recent activity.

### 2. Scraper
- Enter search queries (e.g., "software house", "digital marketing") and a target location.
- Adjust max results and hit **Start Scraping**.
- Watch the live log for progress.
- Once finished, use the **Pipeline Panel** to filter results and optionally **Mine Emails**.

### 3. Results
- View, search, and filter all leads across sessions.
- Export your data to **CSV**, **Excel**, or **JSON**.
- Click any row to see full business details and Map links.

### 4. Outreach
- Upload your **Resume PDF**.
- Configure your **Email Template** using variables like `{company_name}` and `{position}`.
- Test your **SMTP connection**.
- Start the campaign with a configurable delay to avoid spam filters.

### 5. Settings
Update default search locations, SMTP hosts, and target job positions.

---

## 📁 Project Structure

```
maps-scraper-flask/
├── app/
│   ├── routes/          # API Endpoints & Page Routing
│   ├── pipeline/        # Scraper, Miner, Filter, Task Manager
│   ├── outreach/        # Email Sending Logic
│   ├── exporters/       # CSV & Excel Exporting
│   ├── templates/       # HTML Pages (Bootstrap 5)
│   └── static/          # CSS, JS, and Images
├── data/                # Results, Sessions, and Sent Logs
├── config/              # Default settings.yaml
├── uploads/             # Resumes and temporary CSV uploads
├── run.py               # Entry point
└── requirements.txt     # Python dependencies
```

## ⚖️ License
Distributed under the MIT License. Use responsibly and respect Google's Terms of Service.
