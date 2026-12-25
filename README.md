# 🌱 Digital Farm Management and Agricultural Activity Monitoring System

A modern, bilingual (**English & தமிழ்**) agricultural web application built with **Python**, **Streamlit**, **Pandas**, and **SQLite** for a **college 24-hour hackathon demonstration**.

## ✨ Key Features

- **Bilingual Support (English & தமிழ்)** — Switch instantly from the sidebar (`🌐 Language / மொழி`) with translated navigation, KPIs, forms, charts, reminders, SMS messages, and Voice Chat.
- **Dashboard** — KPI cards, expense summary chart, crop status donut chart, overdue & upcoming reminders, recent activity feed, and quick actions.
- **Farmer Registration** — Farmer name, validated mobile number, farm name, location, land area, soil type, and cultivation details with search, chart, and safe delete.
- **Crop, Livestock, Irrigation & Fertilizer Management** — Full CRUD, status updates, filtering, charts, and automatic reminder sync.
- **Expense Management** — Category totals, average, top category, charts, detailed records, and CSV export.
- **Automatic Reminders & SMS Reminder Center** —
  - Overdue, Due Today, Upcoming, and Completed reminders.
  - Bilingual **Tamil & English SMS** composer with phone preview.
  - **Free `sms:` mobile app link**, **Demo Mode delivery log** (`sms_logs` SQLite table), **bulk alert queue**, and **optional live Twilio SMS** (no extra packages needed).
- **Smart Voice Chat Assistant (தமிழ் & English)** —
  - Live microphone **Speech-to-Text** and **Text-to-Speech** voice replies using browser Web Speech API (Chrome / Edge recommended).
  - Answers live SQLite questions about farms, crops, livestock, irrigation, expenses, and overdue reminders.
  - Includes quick prompt chips and a Python text chat backup.

## 🗂️ SQLite Database (`digital_farm.db`)
Automatically created and upgraded with 8 tables:
`farms`, `crops`, `livestock`, `irrigation`, `fertilizers`, `expenses`, `reminders`, `sms_logs`

## 🚀 Run in VS Code (Windows PowerShell)
No extra packages are needed beyond the existing `requirements.txt`.

```powershell
cd C:\Users\ELCOT\.gemini\antigravity\scratch\digital-farm-management
pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501` in **Google Chrome** or **Microsoft Edge** for full microphone voice chat support.
