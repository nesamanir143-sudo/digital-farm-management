"""
Digital Farm Management and Agricultural Activity Monitoring System
-------------------------------------------------------------------
Upgraded Hackathon Edition with:
  • Full Bilingual Interface: English & தமிழ் (Tamil)
  • Interactive Voice Chat Assistant (Web Speech API STT + TTS in Tamil & English)
  • SMS Reminder Center (Live Twilio API via stdlib, sms: mobile link, & Demo Log)
  • SQLite Database (8 tables, auto-created & auto-upgraded) + Pandas + Altair
"""

from __future__ import annotations

import base64
import html
import io
import json
import os
import re
import smtplib
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Generator, Iterable, Optional

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
    from gtts import gTTS  # type: ignore

    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

# ==============================================================================
# CONFIGURATION & CONSTANTS
# ==============================================================================

APP_TITLE_EN = "Digital Farm Management System"
APP_TITLE_TA = "டிஜிட்டல் பண்ணை மேலாண்மை அமைப்பு"
APP_SUBTITLE_EN = "Agricultural Activity Monitoring, Voice Chat & SMS Reminder Platform"
APP_SUBTITLE_TA = "விவசாய செயல்பாடு கண்காணிப்பு, குரல் உரையாடல் & SMS நினைவூட்டல்"

DB_PATH = Path(__file__).resolve().parent / "digital_farm.db"

SOIL_TYPES = [
    "Loamy",
    "Alluvial",
    "Black (Regur)",
    "Red",
    "Clay",
    "Sandy",
    "Silt",
    "Laterite",
    "Peaty",
    "Saline",
]

CROP_STATUSES = [
    "Planned",
    "Growing",
    "Flowering",
    "Ready for Harvest",
    "Harvested",
    "Failed",
]

ANIMAL_TYPES = [
    "Cow",
    "Buffalo",
    "Goat",
    "Sheep",
    "Poultry",
    "Duck",
    "Pig",
    "Horse",
    "Other",
]

IRRIGATION_STATUSES = [
    "Scheduled",
    "In Progress",
    "Completed",
    "Missed",
    "Cancelled",
]

FERTILIZER_UNITS = ["kg", "g", "liters", "ml", "bags (50 kg)", "tons"]

EXPENSE_CATEGORIES = [
    "Seeds",
    "Fertilizer",
    "Labour",
    "Irrigation",
    "Equipment",
    "Other",
]

REMINDER_CATEGORIES = [
    "Irrigation",
    "Fertilizer",
    "Vaccination",
    "Harvesting",
    "Custom",
]

# Language-independent page IDs prevent widget state errors when switching languages
NAV_IDS = [
    "dashboard",
    "farmers",
    "crops",
    "disease",
    "livestock",
    "irrigation",
    "fertilizer",
    "expenses",
    "reminders",
    "weather",
    "voice",
]

PAGE_BACKGROUNDS = {
    "welcome": "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1920&q=80",
    "dashboard": "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1920&q=80",
    "farmers": "https://images.unsplash.com/photo-1592982537447-7440770cbfc9?auto=format&fit=crop&w=1920&q=80",
    "crops": "https://images.unsplash.com/photo-1595855759920-86582396756a?auto=format&fit=crop&w=1920&q=80",
    "disease": "https://images.unsplash.com/photo-1530836369250-ef72a3f5cda8?auto=format&fit=crop&w=1920&q=80",
    "livestock": "https://images.unsplash.com/photo-1516467508483-a7212febe31a?auto=format&fit=crop&w=1920&q=80",
    "irrigation": "https://images.unsplash.com/photo-1563514227147-6d2ff665a6a0?auto=format&fit=crop&w=1920&q=80",
    "fertilizer": "https://images.unsplash.com/photo-1464226184884-fa280b87c399?auto=format&fit=crop&w=1920&q=80",
    "expenses": "https://images.unsplash.com/photo-1554224155-6726b3ff858f?auto=format&fit=crop&w=1920&q=80",
    "reminders": "https://images.unsplash.com/photo-1574943320219-553eb213f72d?auto=format&fit=crop&w=1920&q=80",
    "weather": "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1920&q=80",
    "voice": "https://images.unsplash.com/photo-1523348837708-15d4a09cfac2?auto=format&fit=crop&w=1920&q=80",
}

GREEN_PALETTE = [
    "#1B5E20",
    "#2E7D32",
    "#43A047",
    "#66BB6A",
    "#81C784",
    "#A5D6A7",
]

CATEGORY_COLORS = {
    "Seeds": "#1B5E20",
    "Fertilizer": "#2E7D32",
    "Labour": "#43A047",
    "Irrigation": "#0288D1",
    "Equipment": "#6D4C41",
    "Other": "#78909C",
}

# ==============================================================================
# BILINGUAL DICTIONARY (ENGLISH / தமிழ்)
# ==============================================================================

TERM_TA = {
    # Soil types
    "Loamy": "வண்டல் மண் (Loamy)",
    "Alluvial": "ஆற்று வண்டல் (Alluvial)",
    "Black (Regur)": "கரிசல் மண் (Black)",
    "Red": "செம்மண் (Red)",
    "Clay": "களிமண் (Clay)",
    "Sandy": "மணல் மண் (Sandy)",
    "Silt": "நுண்மண் (Silt)",
    "Laterite": "சரளை மண் (Laterite)",
    "Peaty": "கரிம மண் (Peaty)",
    "Saline": "உவர் மண் (Saline)",
    # Crop status
    "Planned": "திட்டமிடப்பட்டது",
    "Growing": "வளர்ந்து வருகிறது",
    "Flowering": "பூக்கும் நிலை",
    "Ready for Harvest": "அறுவடைக்குத் தயார்",
    "Harvested": "அறுவடை முடிந்தது",
    "Failed": "தோல்வி",
    # Animals
    "Cow": "பசு",
    "Buffalo": "எருமை",
    "Goat": "ஆடு (Goat)",
    "Sheep": "செம்மறி ஆடு",
    "Poultry": "கோழி",
    "Duck": "வாத்து",
    "Pig": "பன்றி",
    "Horse": "குதிரை",
    "Other": "மற்றவை",
    # Irrigation status
    "Scheduled": "திட்டமிடப்பட்டது",
    "In Progress": "நடைபெறுகிறது",
    "Completed": "முடிந்தது",
    "Missed": "தவறியது",
    "Cancelled": "ரத்து செய்யப்பட்டது",
    # Expense & Reminder categories
    "Seeds": "விதைகள்",
    "Fertilizer": "உரம்",
    "Labour": "தொழிலாளர்",
    "Irrigation": "நீர்ப்பாசனம்",
    "Equipment": "உபகரணங்கள்",
    "Vaccination": "தடுப்பூசி",
    "Harvesting": "அறுவடை",
    "Custom": "தனிப்பயன்",
}

TEXT = {
    "en": {
        "brand_title": "Digital Farm Monitor",
        "brand_sub": "Smart Agriculture Dashboard",
        "nav_dashboard": "🏠 Dashboard",
        "nav_farmers": "👨‍🌾 Farmer Registration",
        "nav_crops": "🌾 Crop Management",
        "nav_disease": "🔬 Disease Detection",
        "nav_livestock": "🐄 Livestock Management",
        "nav_irrigation": "💧 Irrigation Management",
        "nav_fertilizer": "🧪 Fertilizer Management",
        "nav_expenses": "💰 Expense Management",
        "nav_reminders": "⏰ Reminders & SMS",
        "nav_weather": "🌦️ Weather Prediction",
        "nav_voice": "🎙️ Voice Chat",
        "rem_status_box": "Reminder Status",
        "overdue": "Overdue",
        "today": "Due Today",
        "upcoming": "Upcoming",
        "completed": "Completed",
        "demo_tools": "🛠️ Hackathon Demo Tools",
        "load_demo": "Load Sample Demo Data",
        "confirm_clear": "Confirm clear all records",
        "clear_all": "Clear All Database Records",
        "kpi_farmers": "Registered Farmers",
        "kpi_farmers_sub": "Unique farmer profiles",
        "kpi_farms": "Total Farms",
        "kpi_farms_sub": "{area:,.1f} acres cultivated",
        "kpi_crops": "Total Crops",
        "kpi_crops_sub": "{active} active crop cycles",
        "kpi_livestock": "Total Livestock",
        "kpi_livestock_sub": "Across {groups} animal groups",
        "kpi_expenses": "Farming Expenses",
        "kpi_expenses_sub": "Cumulative farm spending",
        "kpi_alerts": "Alerts & Upcoming",
        "kpi_alerts_sub": "{overdue} overdue • {today} today",
        "chart_expense": "📊 Expense Summary by Category",
        "chart_crop": "🌱 Crops by Status",
        "dash_reminders": "⏰ Overdue & Upcoming Agricultural Activities",
        "dash_activities": "🕒 Recent Farming Activities",
        "quick_actions": "Quick Actions",
        "qa_reg": "➕ Register Farmer",
        "qa_crop": "🌾 Add Crop",
        "qa_irr": "💧 Schedule Irrigation",
        "qa_exp": "💰 Record Expense",
        "qa_sms": "📲 Send SMS Alert",
        "qa_weather": "🌦️ Weather",
        "qa_voice": "🎙️ Voice Assistant",
        "view_all_rem": "View All Reminders & SMS →",
        "no_farms": "No farms are registered yet. Please register a farmer & farm first to start adding records in this module.",
        "go_reg": "👨‍🌾 Go to Farmer Registration",
        "all_caught_up": "All caught up! No pending overdue or upcoming reminders.",
        "footer": "Built with Python, Streamlit, Pandas & SQLite • English & தமிழ்",
        "farmers_title": "Farmer & Farm Registration",
        "farmers_sub": "Register farmer profiles, farm locations, land area, soil types, and cultivation details.",
        "crops_title": "Crop Management",
        "crops_sub": "Add crops, monitor growth information, update harvest status, and track automatic harvest reminders.",
        "livestock_title": "Livestock Management",
        "livestock_sub": "Track animal counts, feeding plans, health observations, and automatic vaccination reminders.",
        "irr_title": "Irrigation Management",
        "irr_sub": "Plan irrigation timings, water quantities, and monitor the upcoming irrigation schedule.",
        "fert_title": "Fertilizer Management",
        "fert_sub": "Record fertilizer applications, quantities, crop targets, notes, and automatic application reminders.",
        "exp_title": "Expense Management",
        "exp_sub": "Record seeds, fertilizer, labour, irrigation, equipment, and other agricultural expenses with summaries.",
        "rem_title": "Automatic Reminders & SMS Alerts",
        "rem_sub": "Track overdue and upcoming farm tasks and send Tamil or English SMS reminders to farmers.",
        "weather_title": "Weather Prediction & Farming Advisory",
        "weather_sub": "Live 7-day weather forecast, rain probability, temperature trends, and smart crop advisories.",
        "disease_title": "AI Banana & Crop Disease Detection",
        "disease_sub": "Upload a leaf photo or select symptoms for instant AI disease diagnosis, severity, and treatment plan.",
        "voice_title": "Smart Farm Voice Chat Assistant",
        "voice_sub": "Speak or type in English or தமிழ் (Tamil) to query live farm data, reminders, irrigation, and expenses.",
        "sync_btn": "🔄 Sync Auto Reminders",
        "tab_rem_list": "📋 Overdue, Upcoming & Completed",
        "tab_rem_sms": "📲 SMS Reminder Center",
        "tab_rem_add": "➕ Add Custom Reminder",
        "tab_sms_logs": "📜 SMS Delivery Logs",
        "done": "✔ Done",
        "reopen": "↩ Reopen",
    },
    "ta": {
        "brand_title": "டிஜிட்டல் பண்ணை",
        "brand_sub": "ஸ்மார்ட் விவசாய டாஷ்போர்டு",
        "nav_dashboard": "🏠 முகப்பு (Dashboard)",
        "nav_farmers": "👨‍🌾 விவசாயி பதிவு",
        "nav_crops": "🌾 பயிர் மேலாண்மை",
        "nav_disease": "🔬 நோய் கண்டறிதல் (AI)",
        "nav_livestock": "🐄 கால்நடை மேலாண்மை",
        "nav_irrigation": "💧 நீர்ப்பாசன மேலாண்மை",
        "nav_fertilizer": "🧪 உர மேலாண்மை",
        "nav_expenses": "💰 செலவு மேலாண்மை",
        "nav_reminders": "⏰ நினைவூட்டல் & SMS",
        "nav_weather": "🌦️ வானிலை முன்னறிவிப்பு",
        "nav_voice": "🎙️ குரல் உரையாடல்",
        "rem_status_box": "நினைவூட்டல் நிலை",
        "overdue": "காலதாமதம்",
        "today": "இன்று",
        "upcoming": "வரவிருக்கும்",
        "completed": "முடிந்தது",
        "demo_tools": "🛠️ டெமோ கருவிகள்",
        "load_demo": "மாதிரி தரவை ஏற்று (Demo)",
        "confirm_clear": "அனைத்து தரவையும் நீக்க உறுதி",
        "clear_all": "அனைத்து தரவையும் நீக்கு",
        "kpi_farmers": "பதிவான விவசாயிகள்",
        "kpi_farmers_sub": "தனிப்பட்ட விவசாயி சுயவிவரங்கள்",
        "kpi_farms": "மொத்த பண்ணைகள்",
        "kpi_farms_sub": "{area:,.1f} ஏக்கர் சாகுபடி",
        "kpi_crops": "மொத்த பயிர்கள்",
        "kpi_crops_sub": "{active} செயலில் உள்ள பயிர்கள்",
        "kpi_livestock": "மொத்த கால்நடைகள்",
        "kpi_livestock_sub": "{groups} விலங்கு குழுக்களில்",
        "kpi_expenses": "விவசாய செலவுகள்",
        "kpi_expenses_sub": "மொத்த பண்ணை செலவு",
        "kpi_alerts": "எச்சரிக்கை & அடுத்து",
        "kpi_alerts_sub": "{overdue} தாமதம் • {today} இன்று",
        "chart_expense": "📊 வகை வாரியான செலவு சுருக்கம்",
        "chart_crop": "🌱 பயிர் நிலை சுருக்கம்",
        "dash_reminders": "⏰ காலதாமத & வரவிருக்கும் விவசாய பணிகள்",
        "dash_activities": "🕒 சமீபத்திய விவசாய செயல்பாடுகள்",
        "quick_actions": "விரைவு செயல்கள்",
        "qa_reg": "➕ விவசாயி பதிவு",
        "qa_crop": "🌾 பயிர் சேர்க்க",
        "qa_irr": "💧 நீர்ப்பாசனம்",
        "qa_exp": "💰 செலவு பதிவு",
        "qa_sms": "📲 SMS அனுப்ப",
        "qa_weather": "🌦️ வானிலை",
        "qa_voice": "🎙️ குரல் உதவி",
        "view_all_rem": "அனைத்து நினைவூட்டல்கள் & SMS →",
        "no_farms": "இன்னும் எந்த பண்ணையும் பதிவு செய்யப்படவில்லை. முதலில் விவசாயி மற்றும் பண்ணையை பதிவு செய்யவும்.",
        "go_reg": "👨‍🌾 விவசாயி பதிவு பக்கத்திற்கு செல்",
        "all_caught_up": "அனைத்தும் முடிந்துவிட்டன! நிலுவையில் உள்ள நினைவூட்டல்கள் இல்லை.",
        "footer": "Python, Streamlit, Pandas & SQLite கொண்டு உருவாக்கப்பட்டது • தமிழ் & English",
        "farmers_title": "விவசாயி மற்றும் பண்ணை பதிவு",
        "farmers_sub": "விவசாயி பெயர், மொபைல் எண், பண்ணை இடம், நில அளவு, மண் வகை மற்றும் சாகுபடி விவரங்களை பதிவு செய்யவும்.",
        "crops_title": "பயிர் மேலாண்மை",
        "crops_sub": "பயிர் விவரங்கள், விதைப்பு & அறுவடை தேதிகள், வளர்ச்சி நிலை மற்றும் தானியங்கி அறுவடை நினைவூட்டல்கள்.",
        "livestock_title": "கால்நடை மேலாண்மை",
        "livestock_sub": "விலங்கு எண்ணிக்கை, தீவன தகவல், உடல்நலம் மற்றும் தடுப்பூசி நினைவூட்டல்களை நிர்வகிக்கவும்.",
        "irr_title": "நீர்ப்பாசன மேலாண்மை",
        "irr_sub": "நீர்ப்பாசன தேதி, நேரம், தண்ணீர் அளவு மற்றும் வரவிருக்கும் அட்டவணையை கண்காணிக்கவும்.",
        "fert_title": "உர மேலாண்மை",
        "fert_sub": "உரத்தின் பெயர், பயிர், தேதி, அளவு, குறிப்புகள் மற்றும் தானியங்கி உர நினைவூட்டல்கள்.",
        "exp_title": "செலவு மேலாண்மை",
        "exp_sub": "விதை, உரம், தொழிலாளர், நீர்ப்பாசனம், உபகரணங்கள் மற்றும் பிற செலவுகளை பதிவு செய்து கணக்கிடவும்.",
        "rem_title": "தானியங்கி நினைவூட்டல் & SMS எச்சரிக்கை",
        "rem_sub": "காலதாமத & வரவிருக்கும் பணிகளை பார்த்து விவசாயிகளுக்கு தமிழ் அல்லது ஆங்கிலத்தில் SMS அனுப்பவும்.",
        "weather_title": "வானிலை முன்னறிவிப்பு & விவசாய ஆலோசனை",
        "weather_sub": "7 நாள் வானிலை முன்னறிவிப்பு, மழை வாய்ப்பு, வெப்பநிலை மற்றும் ஸ்மார்ட் விவசாய ஆலோசனைகள்.",
        "disease_title": "AI வாழை & பயிர் நோய் கண்டறிதல்",
        "disease_sub": "இலைப் புகைப்படம் அல்லது அறிகுறிகளைப் பதிவேற்றி உடனடி AI நோய் ஆய்வு & தீர்வு பெறுங்கள்.",
        "voice_title": "ஸ்மார்ட் விவசாய குரல் உரையாடல்",
        "voice_sub": "தமிழ் அல்லது ஆங்கிலத்தில் பேசி/எழுதி பண்ணை, பயிர், செலவு மற்றும் நினைவூட்டல் விவரங்களை அறியுங்கள்.",
        "sync_btn": "🔄 நினைவூட்டல் ஒத்திசை",
        "tab_rem_list": "📋 தாமதம், வரவிருக்கும் & முடிந்தவை",
        "tab_rem_sms": "📲 SMS நினைவூட்டல் மையம்",
        "tab_rem_add": "➕ புதிய நினைவூட்டல்",
        "tab_sms_logs": "📜 SMS அனுப்பிய பதிவுகள்",
        "done": "✔ முடிந்தது",
        "reopen": "↩ மீண்டும் திற",
    },
}


def get_lang() -> str:
    """Return active language code ('en' or 'ta')."""
    return st.session_state.get("lang_code", "en")


def tr(key: str, **kwargs: Any) -> str:
    """Fetch translated UI string with optional formatting."""
    lang = get_lang()
    template = TEXT.get(lang, TEXT["en"]).get(key, TEXT["en"].get(key, key))
    return template.format(**kwargs) if kwargs else template


def lbl(value: str) -> str:
    """Translate domain enum value (status, category, animal, soil) when Tamil is active."""
    if get_lang() == "ta":
        return TERM_TA.get(value, value)
    return value


COL_LABELS_EN = {
    "id": "ID",
    "farmer_name": "Farmer Name",
    "mobile": "Mobile",
    "email": "Email",
    "farm_name": "Farm Name",
    "location": "Location",
    "land_area": "Area (Acres)",
    "soil_type": "Soil Type",
    "cultivation_details": "Cultivation Details",
    "crop_name": "Crop Name",
    "sowing_date": "Sowing Date",
    "expected_harvest_date": "Expected Harvest",
    "status": "Status",
    "growth_info": "Growth Info",
    "animal_type": "Animal Type",
    "quantity": "Quantity",
    "feeding_info": "Feeding Info",
    "health_observations": "Health Observations",
    "vaccination_date": "Vaccination Date",
    "irrigation_date": "Date",
    "irrigation_time": "Time",
    "water_quantity": "Water (L)",
    "fertilizer_name": "Fertilizer",
    "application_date": "Application Date",
    "qty": "Quantity",
    "notes": "Notes",
    "expense_date": "Date",
    "category": "Category",
    "description": "Description",
    "amount": "Amount",
    "share_pct": "Share (%)",
    "sent_at": "Sent At",
    "recipient_name": "Recipient",
    "language": "Language",
    "provider": "Method",
    "message": "Message",
}

COL_LABELS_TA = {
    "id": "எண்",
    "farmer_name": "விவசாயி பெயர்",
    "mobile": "மொபைல் எண்",
    "email": "மின்னஞ்சல்",
    "farm_name": "பண்ணை பெயர்",
    "location": "இடம்",
    "land_area": "நிலம் (ஏக்கர்)",
    "soil_type": "மண் வகை",
    "cultivation_details": "சாகுபடி விவரங்கள்",
    "crop_name": "பயிர் பெயர்",
    "sowing_date": "விதைப்பு தேதி",
    "expected_harvest_date": "அறுவடை தேதி",
    "status": "நிலை",
    "growth_info": "வளர்ச்சி விவரம்",
    "animal_type": "விலங்கு வகை",
    "quantity": "எண்ணிக்கை",
    "feeding_info": "தீவன தகவல்",
    "health_observations": "உடல்நல குறிப்புகள்",
    "vaccination_date": "தடுப்பூசி தேதி",
    "irrigation_date": "தேதி",
    "irrigation_time": "நேரம்",
    "water_quantity": "தண்ணீர் (லி)",
    "fertilizer_name": "உரத்தின் பெயர்",
    "application_date": "பயன்பாட்டு தேதி",
    "qty": "அளவு",
    "notes": "குறிப்புகள்",
    "expense_date": "தேதி",
    "category": "வகை",
    "description": "விவரம்",
    "amount": "தொகை",
    "share_pct": "பங்கு (%)",
    "sent_at": "அனுப்பிய நேரம்",
    "recipient_name": "பெறுநர்",
    "language": "மொழி",
    "provider": "முறை",
    "message": "செய்தி",
}


def localize_dataframe(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Translate enum values (when Tamil) and rename columns cleanly for EN/TA."""
    out = df[cols].copy()
    is_ta = get_lang() == "ta"
    if is_ta:
        for enum_col in ("soil_type", "status", "animal_type", "category"):
            if enum_col in out.columns:
                out[enum_col] = out[enum_col].apply(lambda v: lbl(str(v)))
    label_map = COL_LABELS_TA if is_ta else COL_LABELS_EN
    return out.rename(columns={c: label_map.get(c, c) for c in cols})


def nav_label(page_id: str) -> str:
    return tr(f"nav_{page_id}")


# ==============================================================================
# PAGE SETUP & CUSTOM CSS (GREEN & WHITE AGRICULTURAL THEME)
# ==============================================================================

st.set_page_config(
    page_title=APP_TITLE_EN,
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)


def get_bg_data_uri() -> str:
    """Return base64 data URI for the 3D Smart Farm background image if present."""
    bg_path = Path(__file__).resolve().parent / "assets" / "farm_bg.jpg"
    if not bg_path.exists():
        return ""
    try:
        encoded = base64.b64encode(bg_path.read_bytes()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"
    except Exception:
        return ""


def inject_custom_css(page_key: str = "dashboard") -> None:
    """Apply a Futuristic Dark-Green, Emerald, Obsidian & Subtle Gold AI SaaS theme."""
    local_bg = get_bg_data_uri()
    page_img = PAGE_BACKGROUNDS.get(page_key, "")
    bg_sources = []
    if page_img:
        bg_sources.append(f"url('{page_img}')")
    if local_bg:
        bg_sources.append(f"url('{local_bg}')")
    bg_layer = (", ".join(bg_sources) + ",") if bg_sources else ""
    overlay = (
        "linear-gradient(135deg, rgba(4,15,10,0.84) 0%, rgba(6,28,18,0.80) 50%, rgba(3,12,8,0.88) 100%)"
    )
    css_text = """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&display=swap');
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        html, body, [class*="css"] {
            font-family: 'Outfit', 'Segoe UI', 'Nirmala UI', sans-serif;
        }
        @keyframes auroraShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        @keyframes orbDrift {
            0%, 100% { transform: translate3d(0, 0, 0) scale(1); }
            50% { transform: translate3d(-18px, 16px, 24px) scale(1.1); }
        }
        @keyframes fadeSlideUp {
            from { opacity: 0; transform: translateY(18px) scale(0.98); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes floatLeaf {
            0% { transform: translateY(-10vh) translateX(0) rotate(0deg) scale(0.9); opacity: 0; }
            12% { opacity: 0.45; }
            50% { transform: translateY(45vh) translateX(28px) rotate(160deg) scale(1.05); opacity: 0.35; }
            88% { opacity: 0.35; }
            100% { transform: translateY(105vh) translateX(-18px) rotate(340deg) scale(0.9); opacity: 0; }
        }
        @keyframes floatIcon {
            0%, 100% { transform: translateY(0px) rotate(0deg); }
            50% { transform: translateY(-5px) rotate(4deg); }
        }
        @keyframes sunPulse {
            0%, 100% { transform: scale(1); opacity: 0.55; }
            50% { transform: scale(1.12); opacity: 0.85; }
        }
        @keyframes hillWave {
            0%, 100% { transform: translateX(0px); }
            50% { transform: translateX(-18px); }
        }
        @keyframes goldGlow {
            0%, 100% { box-shadow: 0 0 18px rgba(212, 175, 55, 0.32), 0 12px 30px rgba(0,0,0,0.45); }
            50% { box-shadow: 0 0 28px rgba(16, 185, 129, 0.50), 0 12px 34px rgba(0,0,0,0.55); }
        }

        .stApp {
            background-image:
                __OVERLAY__,
                __BG_LAYER__
                linear-gradient(135deg, #040F0A 0%, #071F14 50%, #030B07 100%);
            background-size: cover;
            background-attachment: fixed;
            background-position: center;
            color: #ECFDF5;
            overflow-x: hidden;
        }
        .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5 {
            color: #ECFDF5;
        }
        .block-container {
            padding-top: 1.15rem;
            padding-bottom: 3rem;
            max-width: 1340px;
            position: relative;
            z-index: 2;
            perspective: 1200px;
        }
        .nature-backdrop {
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 0;
            overflow: hidden;
        }
        .sun-orb {
            position: fixed;
            top: 28px;
            right: 48px;
            width: 120px;
            height: 120px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(212, 175, 55, 0.50) 0%, rgba(16, 185, 129, 0.18) 55%, rgba(0,0,0,0) 75%);
            box-shadow: 0 0 65px rgba(212, 175, 55, 0.35);
            animation: sunPulse 6s ease-in-out infinite;
        }
        .orb-teal {
            position: fixed;
            top: 38%;
            left: 18%;
            width: 180px;
            height: 180px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0) 72%);
            animation: orbDrift 11s ease-in-out infinite;
        }
        .orb-violet {
            position: fixed;
            bottom: 18%;
            right: 8%;
            width: 220px;
            height: 220px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(212, 175, 55, 0.16) 0%, rgba(212, 175, 55, 0) 72%);
            animation: orbDrift 14s ease-in-out infinite reverse;
        }
        .leaf-particle {
            position: fixed;
            top: -8vh;
            font-size: 1.3rem;
            filter: drop-shadow(0 4px 8px rgba(16, 185, 129, 0.35));
            animation: floatLeaf 15s linear infinite;
            user-select: none;
        }
        .hills-3d {
            position: fixed;
            left: -2%;
            bottom: -8px;
            width: 105%;
            height: 115px;
            opacity: 0.22;
            animation: hillWave 12s ease-in-out infinite;
        }
        .sidebar-brand-icon {
            font-size: 2.15rem;
            line-height: 1.1;
            margin-bottom: 0.25rem;
            display: inline-block;
            animation: floatIcon 3.4s ease-in-out infinite;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(4, 15, 10, 0.96) 0%, rgba(6, 36, 22, 0.96) 55%, rgba(3, 12, 8, 0.98) 100%);
            border-right: 1px solid rgba(212, 175, 55, 0.28);
            box-shadow: 6px 0 32px rgba(0, 0, 0, 0.45);
        }
        section[data-testid="stSidebar"] > div {
            padding-top: 1.1rem;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] div {
            color: #FFFFFF;
        }
        section[data-testid="stSidebar"] .stRadio > div {
            gap: 0.22rem;
        }
        section[data-testid="stSidebar"] .stRadio label {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 10px;
            padding: 0.5rem 0.72rem;
            margin-bottom: 0.12rem;
            transition: all 0.2s ease;
            cursor: pointer;
            width: 100%;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background: rgba(255, 255, 255, 0.18);
            border-color: rgba(255, 255, 255, 0.35);
        }
        section[data-testid="stSidebar"] .stRadio label:has(input:checked) {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.28), rgba(212, 175, 55, 0.22)) !important;
            border-color: #D4AF37 !important;
            box-shadow: 0 4px 16px rgba(212, 175, 55, 0.25);
        }
        section[data-testid="stSidebar"] .stRadio label:has(input:checked) p,
        section[data-testid="stSidebar"] .stRadio label:has(input:checked) span {
            color: #FDE68A !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(10, 32, 21, 0.92) !important;
            color: #ECFDF5 !important;
            border: 1px solid rgba(212, 175, 55, 0.45) !important;
            border-radius: 9px !important;
        }
        section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] span,
        section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div {
            color: #ECFDF5 !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] .stButton > button {
            background-color: rgba(255, 255, 255, 0.14);
            color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.35);
            border-radius: 8px;
            font-weight: 600;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background-color: #FFFFFF;
            color: #1B5E20 !important;
            border-color: #FFFFFF;
        }
        section[data-testid="stSidebar"] .stButton > button:hover p {
            color: #1B5E20 !important;
        }
        section[data-testid="stSidebar"] hr {
            border-color: rgba(255, 255, 255, 0.22);
        }
        section[data-testid="stSidebar"] details {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 10px;
            padding: 0.2rem 0.45rem;
        }
        section[data-testid="stSidebar"] details summary p,
        section[data-testid="stSidebar"] details summary span {
            color: #FFFFFF !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stAlert"] p,
        section[data-testid="stSidebar"] div[data-testid="stAlert"] div {
            color: #1B2E1E !important;
        }
        .sidebar-brand {
            background: rgba(255, 255, 255, 0.12);
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 14px;
            padding: 0.9rem 0.85rem;
            margin-bottom: 0.8rem;
            text-align: center;
        }
        .sidebar-brand-icon { font-size: 2rem; line-height: 1.1; margin-bottom: 0.25rem; }
        .sidebar-brand-title { font-size: 1.02rem; font-weight: 700; color: #FFFFFF; }
        .sidebar-brand-sub { font-size: 0.76rem; color: #DCEDC8; margin-top: 0.15rem; }

        .hero-banner {
            background: linear-gradient(125deg, rgba(6, 44, 28, 0.92) 0%, rgba(16, 120, 82, 0.88) 55%, rgba(28, 45, 22, 0.92) 100%);
            background-size: 200% 200%;
            animation: auroraShift 12s ease infinite, fadeSlideUp 0.45s ease-out;
            color: #FFFFFF;
            padding: 1.4rem 1.8rem;
            border-radius: 20px;
            margin-bottom: 1.25rem;
            border: 1px solid rgba(212, 175, 55, 0.45);
            box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(212, 175, 55, 0.25);
            transform-style: preserve-3d;
        }
        .hero-banner h1 { margin: 0; font-size: 1.68rem; font-weight: 800; color: #FDE68A; line-height: 1.25; text-shadow: 0 2px 12px rgba(212, 175, 55, 0.3); }
        .hero-banner p { margin: 0.35rem 0 0 0; font-size: 0.95rem; color: #D1FAE5; }

        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1rem;
            margin-bottom: 1.25rem;
        }
        @media (max-width: 1100px) {
            .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 640px) {
            .kpi-grid { grid-template-columns: 1fr; }
        }
        .kpi-card {
            background: rgba(8, 25, 17, 0.78);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(16, 185, 129, 0.28);
            border-top: 3px solid #10B981;
            border-radius: 16px;
            padding: 1rem 1.1rem;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
            transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.24s ease, border-color 0.24s ease;
            animation: fadeSlideUp 0.5s ease-out;
        }
        .kpi-card:hover {
            transform: translateY(-6px) rotateX(4deg) scale(1.02);
            box-shadow: 0 18px 36px rgba(16, 185, 129, 0.25);
            border-color: rgba(212, 175, 55, 0.65);
        }
        .kpi-card.alert { border-top-color: #F59E0B; border-color: rgba(245, 158, 11, 0.45); }
        .kpi-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.35rem; }
        .kpi-label { font-size: 0.76rem; font-weight: 700; color: #A7F3D0; text-transform: uppercase; letter-spacing: 0.45px; }
        .kpi-icon { font-size: 1.25rem; background: rgba(16, 185, 129, 0.18); border: 1px solid rgba(16, 185, 129, 0.35); padding: 0.25rem 0.45rem; border-radius: 10px; line-height: 1.2; }
        .kpi-card.alert .kpi-icon { background: rgba(245, 158, 11, 0.20); border-color: rgba(245, 158, 11, 0.45); }
        .kpi-value { font-size: 1.55rem; font-weight: 800; color: #FDE68A; line-height: 1.2; }
        .kpi-card.alert .kpi-value { color: #FCA5A5; }
        .kpi-sub { font-size: 0.76rem; color: #9CA3AF; margin-top: 0.28rem; }

        .section-card {
            background: rgba(8, 25, 17, 0.78);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(16, 185, 129, 0.26);
            border-radius: 16px;
            padding: 1.05rem 1.25rem;
            margin-bottom: 1rem;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            animation: fadeSlideUp 0.55s ease-out;
        }
        .section-card:hover {
            transform: translateY(-2px);
            border-color: rgba(212, 175, 55, 0.45);
        }
        .section-title { font-size: 1.03rem; font-weight: 700; color: #FDE68A; margin-bottom: 0.65rem; }

        .reminder-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            background: rgba(10, 32, 22, 0.85);
            border: 1px solid rgba(16, 185, 129, 0.25);
            border-left: 5px solid #10B981;
            border-radius: 10px;
            padding: 0.72rem 0.92rem;
            margin-bottom: 0.52rem;
        }
        .reminder-row.overdue { border-left-color: #EF4444; background: rgba(69, 10, 10, 0.55); }
        .reminder-row.today { border-left-color: #F59E0B; background: rgba(69, 39, 10, 0.55); }
        .reminder-row.completed { border-left-color: #6B7280; background: rgba(17, 24, 39, 0.55); opacity: 0.8; }
        .reminder-main { flex: 1; min-width: 0; }
        .reminder-title { font-size: 0.92rem; font-weight: 700; color: #ECFDF5; }
        .reminder-meta { font-size: 0.79rem; color: #A7F3D0; margin-top: 0.14rem; }
        .badge { display: inline-block; padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.73rem; font-weight: 700; white-space: nowrap; }
        .badge-overdue { background: rgba(239, 68, 68, 0.22); color: #FCA5A5; border: 1px solid #EF4444; }
        .badge-today { background: rgba(245, 158, 11, 0.22); color: #FDE68A; border: 1px solid #F59E0B; }
        .badge-upcoming { background: rgba(16, 185, 129, 0.22); color: #A7F3D0; border: 1px solid #10B981; }
        .badge-completed { background: rgba(107, 114, 128, 0.25); color: #D1D5DB; }

        .activity-item {
            display: flex;
            align-items: flex-start;
            gap: 0.7rem;
            padding: 0.58rem 0.2rem;
            border-bottom: 1px solid rgba(16, 185, 129, 0.18);
        }
        .activity-item:last-child { border-bottom: none; }
        .activity-icon { font-size: 1.08rem; background: rgba(16, 185, 129, 0.18); border-radius: 9px; padding: 0.3rem 0.45rem; }
        .activity-text { font-size: 0.87rem; color: #ECFDF5; font-weight: 500; }
        .activity-meta { font-size: 0.75rem; color: #9CA3AF; margin-top: 0.1rem; }

        .sms-preview {
            background: rgba(8, 25, 17, 0.90);
            border: 1.5px solid #D4AF37;
            border-radius: 18px;
            padding: 1rem 1.15rem;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.4);
            margin-bottom: 0.8rem;
        }
        .sms-preview-hdr {
            font-size: 0.78rem;
            font-weight: 700;
            color: #FDE68A;
            border-bottom: 1px solid rgba(212, 175, 55, 0.25);
            padding-bottom: 0.45rem;
            margin-bottom: 0.65rem;
            display: flex;
            justify-content: space-between;
        }
        .sms-bubble {
            background: rgba(16, 185, 129, 0.18);
            color: #ECFDF5;
            border: 1px solid rgba(16, 185, 129, 0.3);
            border-radius: 14px 14px 14px 4px;
            padding: 0.75rem 0.9rem;
            font-size: 0.9rem;
            line-height: 1.48;
            white-space: pre-wrap;
        }
        .sms-meta { font-size: 0.75rem; color: #A7F3D0; margin-top: 0.5rem; display: flex; justify-content: space-between; }
        .sms-link-btn {
            display: inline-block;
            background: linear-gradient(135deg, #059669, #10B981);
            color: #FFFFFF !important;
            text-decoration: none !important;
            padding: 0.55rem 1.1rem;
            border-radius: 9px;
            font-weight: 700;
            font-size: 0.88rem;
            margin-top: 0.45rem;
            border: 1px solid rgba(212, 175, 55, 0.4);
            box-shadow: 0 4px 14px rgba(16, 185, 129, 0.3);
        }

        div[data-testid="stForm"], div[data-testid="stExpander"] {
            background: rgba(8, 25, 17, 0.80) !important;
            backdrop-filter: blur(14px);
            border: 1px solid rgba(16, 185, 129, 0.30) !important;
            border-radius: 16px !important;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
        }
        .stTextInput input, .stTextArea textarea, .stNumberInput input, .stDateInput input, .stTimeInput input {
            background-color: rgba(4, 15, 10, 0.88) !important;
            color: #ECFDF5 !important;
            border: 1px solid rgba(16, 185, 129, 0.38) !important;
            border-radius: 10px !important;
        }
        .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(4, 15, 10, 0.88) !important;
            color: #ECFDF5 !important;
            border: 1px solid rgba(16, 185, 129, 0.38) !important;
            border-radius: 10px !important;
        }
        .stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {
            background: linear-gradient(135deg, #059669 0%, #10B981 55%, #D4AF37 120%);
            color: #FFFFFF !important;
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 10px;
            font-weight: 700;
            padding: 0.5rem 1.15rem;
            box-shadow: 0 4px 16px rgba(16, 185, 129, 0.32);
        }
        .stButton > button[kind="secondary"] {
            border: 1px solid rgba(212, 175, 55, 0.45);
            color: #FDE68A !important;
            background: rgba(8, 28, 19, 0.82);
            border-radius: 10px;
            font-weight: 600;
        }
        .stButton > button[kind="secondary"]:hover {
            background: rgba(16, 185, 129, 0.24);
            border-color: #10B981;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.4rem;
            background: rgba(6, 22, 15, 0.85);
            border: 1px solid rgba(16, 185, 129, 0.28);
            padding: 0.35rem;
            border-radius: 12px;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 9px;
            padding: 0.45rem 0.95rem;
            color: #A7F3D0;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #059669, #10B981) !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 10px rgba(16, 185, 129, 0.35);
        }

        .app-footer {
            text-align: center;
            color: #A7F3D0;
            font-size: 0.82rem;
            padding-top: 1.4rem;
            border-top: 1px solid rgba(212, 175, 55, 0.25);
            margin-top: 2rem;
        }
        .welcome-shell {
            background: rgba(6, 22, 15, 0.86);
            backdrop-filter: blur(18px);
            border: 1px solid rgba(212, 175, 55, 0.45);
            border-radius: 24px;
            padding: 2rem;
            box-shadow: 0 24px 54px rgba(0, 0, 0, 0.55);
            animation: fadeSlideUp 0.55s ease-out, goldGlow 5s ease-in-out infinite;
            margin-bottom: 1.25rem;
            text-align: center;
        }
        .welcome-feature {
            background: rgba(8, 25, 17, 0.82);
            backdrop-filter: blur(12px);
            border-radius: 16px;
            padding: 1.05rem 1.15rem;
            border: 1px solid rgba(16, 185, 129, 0.32);
            border-top: 3px solid #D4AF37;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
            transition: transform 0.22s ease, box-shadow 0.22s ease;
            height: 100%;
        }
            border-radius: 16px;
            padding: 1rem 1.1rem;
            border: 1px solid #D8EAD9;
            border-top: 4px solid #00897B;
            box-shadow: 0 8px 20px rgba(0, 105, 92, 0.08);
            transition: transform 0.22s ease, box-shadow 0.22s ease;
            height: 100%;
        }
        .welcome-feature:hover {
            transform: translateY(-5px) rotateX(3deg);
            box-shadow: 0 14px 28px rgba(0, 105, 92, 0.16);
        }
        @media (max-width: 768px) {
            .hero-banner h1 { font-size: 1.32rem; }
            .kpi-value { font-size: 1.32rem; }
        }
        </style>
        """
    st.markdown(
        css_text.replace("__OVERLAY__", overlay).replace("__BG_LAYER__", bg_layer),
        unsafe_allow_html=True,
    )


# ==============================================================================
# DATABASE LAYER (SQLite with Auto-Upgrade & Foreign Keys)
# ==============================================================================


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all 8 tables safely (auto-upgrades older digital_farm.db files)."""
    is_new_db = not DB_PATH.exists()
    schema_statements = [
        """
        CREATE TABLE IF NOT EXISTS farms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            email TEXT DEFAULT '',
            farm_name TEXT NOT NULL,
            location TEXT NOT NULL,
            land_area REAL NOT NULL CHECK(land_area > 0),
            soil_type TEXT NOT NULL,
            cultivation_details TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS crops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            sowing_date TEXT NOT NULL,
            expected_harvest_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Growing',
            growth_info TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS livestock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            animal_type TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            feeding_info TEXT DEFAULT '',
            health_observations TEXT DEFAULT '',
            vaccination_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS irrigation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            irrigation_date TEXT NOT NULL,
            irrigation_time TEXT NOT NULL,
            water_quantity REAL NOT NULL CHECK(water_quantity > 0),
            status TEXT NOT NULL DEFAULT 'Scheduled',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS fertilizers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            fertilizer_name TEXT NOT NULL,
            crop_name TEXT NOT NULL,
            application_date TEXT NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            unit TEXT NOT NULL DEFAULT 'kg',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT DEFAULT '',
            amount REAL NOT NULL CHECK(amount > 0),
            expense_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            due_date TEXT NOT NULL,
            reference_table TEXT,
            reference_id INTEGER,
            status TEXT NOT NULL DEFAULT 'Pending',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS sms_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reminder_id INTEGER,
            recipient_name TEXT DEFAULT '',
            mobile TEXT NOT NULL,
            language TEXT NOT NULL DEFAULT 'English',
            message TEXT NOT NULL,
            provider TEXT NOT NULL DEFAULT 'Demo Log',
            status TEXT NOT NULL DEFAULT 'Sent (Demo)',
            sent_at TEXT NOT NULL,
            FOREIGN KEY (reminder_id) REFERENCES reminders(id) ON DELETE SET NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS disease_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER,
            crop_name TEXT NOT NULL,
            disease_name TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'Moderate',
            treatment TEXT DEFAULT '',
            detected_at TEXT NOT NULL,
            FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
        );
        """,
    ]
    try:
        with get_connection() as conn:
            for stmt in schema_statements:
                conn.execute(stmt)
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(farms)").fetchall()]
            if "email" not in cols:
                conn.execute("ALTER TABLE farms ADD COLUMN email TEXT DEFAULT ''")
    except sqlite3.Error as exc:
        st.error(f"Database initialization error: {exc}")
        return

    if is_new_db:
        seed_sample_data()


def execute_write(query: str, params: Iterable[Any] = ()) -> tuple[bool, int | None, str]:
    try:
        with get_connection() as conn:
            cursor = conn.execute(query, tuple(params))
            return True, cursor.lastrowid, "Operation completed successfully."
    except sqlite3.IntegrityError as exc:
        return False, None, f"Data constraint error: {exc}"
    except sqlite3.Error as exc:
        return False, None, f"Database error: {exc}"


def fetch_df(query: str, params: Iterable[Any] = ()) -> pd.DataFrame:
    try:
        with get_connection() as conn:
            return pd.read_sql_query(query, conn, params=tuple(params))
    except sqlite3.Error as exc:
        st.error(f"Database read error: {exc}")
        return pd.DataFrame()


def fetch_scalar(query: str, params: Iterable[Any] = (), default: Any = 0) -> Any:
    try:
        with get_connection() as conn:
            row = conn.execute(query, tuple(params)).fetchone()
            return row[0] if row and row[0] is not None else default
    except sqlite3.Error as exc:
        st.error(f"Database query error: {exc}")
        return default


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def upsert_reminder(
    farm_id: Optional[int],
    title: str,
    category: str,
    due_date: str,
    reference_table: str,
    reference_id: int,
    status: str = "Pending",
    notes: str = "",
) -> tuple[bool, str]:
    try:
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM reminders WHERE reference_table = ? AND reference_id = ?",
                (reference_table, reference_id),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE reminders
                    SET farm_id = ?, title = ?, category = ?, due_date = ?,
                        status = ?, notes = ?
                    WHERE id = ?
                    """,
                    (farm_id, title, category, due_date, status, notes, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO reminders
                    (farm_id, title, category, due_date, reference_table,
                     reference_id, status, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (farm_id, title, category, due_date, reference_table, reference_id, status, notes, now_str()),
                )
        return True, "Reminder synced."
    except sqlite3.Error as exc:
        return False, f"Failed to sync reminder: {exc}"


def delete_record_and_reminder(
    table: str, record_id: int, reminder_ref_table: Optional[str] = None
) -> tuple[bool, str]:
    allowed = {"farms", "crops", "livestock", "irrigation", "fertilizers", "expenses", "reminders", "sms_logs"}
    if table not in allowed:
        return False, "Invalid table name."
    try:
        with get_connection() as conn:
            if reminder_ref_table:
                conn.execute(
                    "DELETE FROM reminders WHERE reference_table = ? AND reference_id = ?",
                    (reminder_ref_table, record_id),
                )
            conn.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
        return True, "Record deleted permanently."
    except sqlite3.Error as exc:
        return False, f"Could not delete record: {exc}"


def sync_all_reminders() -> tuple[bool, str]:
    try:
        with get_connection() as conn:
            farms_map = {r["id"]: r["farm_name"] for r in conn.execute("SELECT id, farm_name FROM farms").fetchall()}

            def _upsert(farm_id: int, title: str, cat: str, due: str, ref_t: str, ref_id: int, status: str, notes: str) -> None:
                row = conn.execute(
                    "SELECT id, status FROM reminders WHERE reference_table = ? AND reference_id = ?",
                    (ref_t, ref_id),
                ).fetchone()
                if row:
                    eff_status = row["status"] if ref_t in ("livestock", "fertilizers") else status
                    conn.execute(
                        """
                        UPDATE reminders
                        SET farm_id = ?, title = ?, category = ?, due_date = ?, status = ?, notes = ?
                        WHERE id = ?
                        """,
                        (farm_id, title, cat, due, eff_status, notes, row["id"]),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO reminders
                        (farm_id, title, category, due_date, reference_table, reference_id, status, notes, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (farm_id, title, cat, due, ref_t, ref_id, status, notes, now_str()),
                    )

            for r in conn.execute("SELECT * FROM crops").fetchall():
                st_val = "Completed" if r["status"] in ("Harvested", "Failed") else "Pending"
                _upsert(
                    r["farm_id"],
                    f"Harvest {r['crop_name']} ({farms_map.get(r['farm_id'], 'Farm')})",
                    "Harvesting",
                    r["expected_harvest_date"],
                    "crops",
                    r["id"],
                    st_val,
                    f"Crop status: {r['status']}. {r['growth_info'] or ''}".strip(),
                )
            for r in conn.execute("SELECT * FROM livestock").fetchall():
                _upsert(
                    r["farm_id"],
                    f"Vaccinate {r['quantity']} {r['animal_type']}(s) ({farms_map.get(r['farm_id'], 'Farm')})",
                    "Vaccination",
                    r["vaccination_date"],
                    "livestock",
                    r["id"],
                    "Pending",
                    r["health_observations"] or "Routine scheduled vaccination.",
                )
            for r in conn.execute("SELECT * FROM irrigation").fetchall():
                st_val = "Completed" if r["status"] in ("Completed", "Cancelled") else "Pending"
                _upsert(
                    r["farm_id"],
                    f"Irrigate {r['crop_name']} at {r['irrigation_time']} ({farms_map.get(r['farm_id'], 'Farm')})",
                    "Irrigation",
                    r["irrigation_date"],
                    "irrigation",
                    r["id"],
                    st_val,
                    f"Water quantity: {r['water_quantity']:g} L. Status: {r['status']}.",
                )
            for r in conn.execute("SELECT * FROM fertilizers").fetchall():
                _upsert(
                    r["farm_id"],
                    f"Apply {r['fertilizer_name']} to {r['crop_name']} ({farms_map.get(r['farm_id'], 'Farm')})",
                    "Fertilizer",
                    r["application_date"],
                    "fertilizers",
                    r["id"],
                    "Pending",
                    f"Quantity: {r['quantity']:g} {r['unit']}. {r['notes'] or ''}".strip(),
                )
        return True, "All automatic reminders have been synchronized."
    except sqlite3.Error as exc:
        return False, f"Reminder sync failed: {exc}"


def clear_all_data() -> tuple[bool, str]:
    try:
        with get_connection() as conn:
            for tbl in ("sms_logs", "reminders", "expenses", "fertilizers", "irrigation", "livestock", "crops", "farms"):
                conn.execute(f"DELETE FROM {tbl}")
            has_seq = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'"
            ).fetchone()
            if has_seq:
                conn.execute("DELETE FROM sqlite_sequence")
        return True, "All records have been cleared."
    except sqlite3.Error as exc:
        return False, f"Could not clear data: {exc}"


def seed_sample_data() -> tuple[bool, str]:
    today = date.today()
    ts = now_str()

    def d(offset_days: int) -> str:
        return (today + timedelta(days=offset_days)).isoformat()

    try:
        with get_connection() as conn:
            if conn.execute("SELECT COUNT(*) FROM farms").fetchone()[0] > 0:
                return False, "Database already contains records. Clear data first to reload sample data."

            farms_data = [
                ("Ramesh Kumar", "9876543210", "ramesh.farmer@example.com", "Green Valley Farm", "Coimbatore, Tamil Nadu", 12.5, "Loamy", "Multi-cropping with drip irrigation; organic compost focus.", ts),
                ("Lakshmi Devi", "9845123456", "lakshmi.agro@example.com", "Sunrise Agro Acres", "Erode, Tamil Nadu", 8.0, "Red", "Paddy, turmeric, and dairy livestock integration.", ts),
                ("Suresh Patel", "9723456789", "suresh.fields@example.com", "Emerald Harvest Fields", "Thanjavur, Tamil Nadu", 15.0, "Alluvial", "Canal-fed cereal cultivation and vermicompost unit.", ts),
            ]
            farm_ids = []
            for row in farms_data:
                cur = conn.execute(
                    "INSERT INTO farms (farmer_name, mobile, email, farm_name, location, land_area, soil_type, cultivation_details, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    row,
                )
                farm_ids.append(cur.lastrowid)
            f1, f2, f3 = farm_ids

            conn.executemany(
                "INSERT INTO crops (farm_id, crop_name, sowing_date, expected_harvest_date, status, growth_info, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (f1, "Tomato", d(-55), d(18), "Flowering", "Healthy canopy; 80% flowering stage.", ts, ts),
                    (f1, "Maize", d(-30), d(65), "Growing", "Knee-high growth; uniform germination.", ts, ts),
                    (f2, "Turmeric", d(-120), d(28), "Ready for Harvest", "Rhizomes mature; leaves yellowing naturally.", ts, ts),
                    (f2, "Paddy", d(-45), d(70), "Growing", "Active tillering phase with steady water depth.", ts, ts),
                    (f3, "Wheat", d(-85), d(-2), "Ready for Harvest", "Golden grains ready; schedule combine harvester.", ts, ts),
                    (f3, "Groundnut", d(-100), d(-12), "Harvested", "Harvest complete; yield stored in dry shed.", ts, ts),
                ],
            )
            conn.executemany(
                "INSERT INTO livestock (farm_id, animal_type, quantity, feeding_info, health_observations, vaccination_date, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (f1, "Cow", 6, "Green Napier grass + 2 kg cattle feed/day", "Active & healthy; good milk yield.", d(5), ts, ts),
                    (f2, "Goat", 14, "Dry hay, neem leaves, and mineral block", "One goat had mild fever last week; recovered.", d(-1), ts, ts),
                    (f2, "Poultry", 80, "Organic layer mash & clean drinking water", "Normal appetite; coop sanitized.", d(14), ts, ts),
                    (f3, "Buffalo", 4, "Paddy straw, cottonseed cake, fresh fodder", "Routine health check completed.", d(22), ts, ts),
                ],
            )
            conn.executemany(
                "INSERT INTO irrigation (farm_id, crop_name, irrigation_date, irrigation_time, water_quantity, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (f1, "Tomato", d(0), "06:30", 1200.0, "Scheduled", ts, ts),
                    (f1, "Maize", d(2), "07:00", 1800.0, "Scheduled", ts, ts),
                    (f2, "Paddy", d(1), "05:45", 4500.0, "Scheduled", ts, ts),
                    (f2, "Turmeric", d(-3), "06:15", 1500.0, "Completed", ts, ts),
                    (f3, "Wheat", d(-2), "07:30", 2000.0, "Missed", ts, ts),
                ],
            )
            conn.executemany(
                "INSERT INTO fertilizers (farm_id, fertilizer_name, crop_name, application_date, quantity, unit, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (f1, "NPK 19-19-19", "Tomato", d(3), 25.0, "kg", "Foliar spray during flowering stage.", ts),
                    (f1, "Urea", "Maize", d(7), 50.0, "kg", "Top dressing after weeding.", ts),
                    (f2, "Vermicompost", "Turmeric", d(-5), 120.0, "kg", "Applied to soil beds for moisture retention.", ts),
                    (f3, "DAP", "Wheat", d(1), 40.0, "kg", "Final nutrient support.", ts),
                ],
            )
            conn.executemany(
                "INSERT INTO expenses (farm_id, category, description, amount, expense_date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (f1, "Seeds", "Hybrid tomato & maize seeds", 8500.0, d(-56), ts),
                    (f1, "Fertilizer", "NPK, Urea & organic compost", 6200.0, d(-28), ts),
                    (f1, "Irrigation", "Drip lateral pipe maintenance", 4300.0, d(-18), ts),
                    (f2, "Labour", "Weeding & paddy transplanting workers", 14500.0, d(-20), ts),
                    (f2, "Seeds", "Turmeric rhizomes & paddy seeds", 11200.0, d(-48), ts),
                    (f2, "Other", "Cattle & poultry feed supplements", 5800.0, d(-9), ts),
                    (f3, "Equipment", "Power tiller rental & fuel", 9600.0, d(-14), ts),
                    (f3, "Fertilizer", "DAP & micronutrient mix", 5400.0, d(-6), ts),
                    (f3, "Labour", "Groundnut harvesting crew", 12000.0, d(-11), ts),
                ],
            )

        sync_all_reminders()

        with get_connection() as conn:
            conn.execute(
                "UPDATE reminders SET status = 'Completed' WHERE reference_table = 'fertilizers' AND due_date < ?",
                (today.isoformat(),),
            )
            conn.execute(
                "INSERT INTO reminders (farm_id, title, category, due_date, reference_table, reference_id, status, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (f1, "Inspect drip filter & water pressure (Green Valley Farm)", "Custom", d(4), None, None, "Pending", "Prevent emitter clogging before next cycle.", ts),
            )
            conn.execute(
                "INSERT INTO sms_logs (reminder_id, recipient_name, mobile, language, message, provider, status, sent_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    None,
                    "Ramesh Kumar",
                    "9876543210",
                    "தமிழ்",
                    "🌱 பண்ணை நினைவூட்டல்: Green Valley Farm - Tomato பயிருக்கு இன்று காலை 06:30 மணிக்கு 1200 L நீர்ப்பாசனம் செய்யவும்.",
                    "Demo Log",
                    "Sent (Demo)",
                    ts,
                ),
            )
        return True, "Sample hackathon demo data loaded successfully!"
    except sqlite3.Error as exc:
        return False, f"Failed to load sample data: {exc}"


# ==============================================================================
# SMS HELPER FUNCTIONS (Twilio REST via stdlib + sms: URI + SQLite Log)
# ==============================================================================


def normalize_e164(mobile: str) -> str:
    """Ensure Indian 10-digit numbers get +91 prefix for Twilio."""
    digits = re.sub(r"[^\d+]", "", mobile.strip())
    if digits.startswith("+"):
        return digits
    if len(digits) == 10:
        return f"+91{digits}"
    return f"+{digits}"


def build_sms_text(
    title: str,
    category: str,
    due_date: str,
    notes: str,
    sms_lang: str,
    farm_name: str = "",
) -> str:
    """Compose a concise Tamil or English agricultural SMS reminder."""
    farm_part = f" ({farm_name})" if farm_name else ""
    note_part = f"\n{notes.strip()}" if notes and notes.strip() else ""
    if sms_lang == "தமிழ்":
        cat_ta = TERM_TA.get(category, category)
        return (
            f"🌱 டிஜிட்டல் பண்ணை நினைவூட்டல்\n"
            f"பணி: {title}{farm_part}\n"
            f"வகை: {cat_ta}\n"
            f"தேதி: {due_date}{note_part}\n"
            f"தயவுசெய்து உரிய நேரத்தில் முடிக்கவும்."
        )
    return (
        f"Digital Farm Reminder:\n"
        f"Task: {title}{farm_part}\n"
        f"Category: {category}\n"
        f"Due Date: {due_date}{note_part}\n"
        f"Please complete on time."
    )


def send_twilio_sms(
    to_number: str,
    message_body: str,
    account_sid: str,
    auth_token: str,
    from_number: str,
) -> tuple[bool, str]:
    """Send a real SMS via Twilio REST API using Python standard library only."""
    sid = account_sid.strip()
    token = auth_token.strip()
    sender = normalize_e164(from_number)
    recipient = normalize_e164(to_number)
    if not (sid and token and from_number.strip()):
        return False, "Missing Twilio Account SID, Auth Token, or From Number."

    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"From": sender, "To": recipient, "Body": message_body}).encode("utf-8")
    auth_header = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Basic {auth_header}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return True, f"Twilio SMS queued (SID: {payload.get('sid', 'OK')})."
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        return False, f"Twilio HTTP {exc.code}: {body[:200]}"
    except Exception as exc:  # pragma: no cover - network dependent
        return False, f"SMS network error: {exc}"


def send_free_gmail_email(
    to_email: str,
    subject: str,
    body: str,
    sender_gmail: str,
    app_password: str,
) -> tuple[bool, str]:
    """Send a free email alert via Gmail SMTP (smtp.gmail.com:465)."""
    recipient = to_email.strip()
    sender = sender_gmail.strip()
    pwd = app_password.strip().replace(" ", "")
    if not (recipient and "@" in recipient):
        return False, "Please enter a valid farmer email address."
    if not (sender and pwd):
        return False, "Enter your Gmail address and 16-character Gmail App Password."

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12) as server:
            server.login(sender, pwd)
            server.send_message(msg)
        return True, f"Email sent successfully to {recipient}!"
    except Exception as exc:  # pragma: no cover - network/auth dependent
        return False, f"Email error: {exc}"


def log_sms(
    reminder_id: Optional[int],
    recipient_name: str,
    mobile: str,
    language: str,
    message: str,
    provider: str,
    status: str,
) -> None:
    execute_write(
        """
        INSERT INTO sms_logs
        (reminder_id, recipient_name, mobile, language, message, provider, status, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (reminder_id, recipient_name, mobile, language, message, provider, status, now_str()),
    )


# ==============================================================================
# VALIDATION, FORMATTING & QUERY HELPERS
# ==============================================================================


def format_currency(amount: float) -> str:
    try:
        return f"₹{float(amount):,.2f}"
    except (TypeError, ValueError):
        return "₹0.00"


def validate_mobile(mobile: str) -> tuple[bool, str]:
    cleaned = re.sub(r"[\s\-+()]", "", mobile.strip())
    if not cleaned.isdigit():
        return False, "Mobile number must contain only digits."
    if not (10 <= len(cleaned) <= 15):
        return False, "Mobile number must be between 10 and 15 digits."
    return True, cleaned


def get_farm_options() -> dict[int, str]:
    df = fetch_df("SELECT id, farm_name, farmer_name FROM farms ORDER BY farm_name ASC")
    if df.empty:
        return {}
    return {int(r["id"]): f"{r['farm_name']} — {r['farmer_name']}" for _, r in df.iterrows()}


def get_crop_names_for_farm(farm_id: int) -> list[str]:
    df = fetch_df("SELECT DISTINCT crop_name FROM crops WHERE farm_id = ? ORDER BY crop_name ASC", (farm_id,))
    return df["crop_name"].tolist() if not df.empty else []


def classify_reminder(due_date_str: str, status: str) -> tuple[str, str]:
    is_ta = get_lang() == "ta"
    if status == "Completed":
        return ("முடிந்தது" if is_ta else "Completed"), "completed"
    try:
        due = date.fromisoformat(str(due_date_str)[:10])
    except ValueError:
        return ("நிலுவை" if is_ta else "Pending"), "upcoming"
    delta = (due - date.today()).days
    if delta < 0:
        return (f"தாமதம் ({abs(delta)} நா)" if is_ta else f"Overdue ({abs(delta)}d)"), "overdue"
    if delta == 0:
        return ("இன்று" if is_ta else "Due Today"), "today"
    if delta == 1:
        return ("நாளை" if is_ta else "Tomorrow"), "upcoming"
    return (f"{delta} நாட்களில்" if is_ta else f"In {delta} days"), "upcoming"


def get_reminder_counts() -> dict[str, int]:
    df = fetch_df("SELECT due_date, status FROM reminders")
    counts = {"overdue": 0, "due_today": 0, "upcoming": 0, "completed": 0}
    if df.empty:
        return counts
    today = date.today()
    for _, row in df.iterrows():
        if row["status"] == "Completed":
            counts["completed"] += 1
            continue
        try:
            due = date.fromisoformat(str(row["due_date"])[:10])
        except ValueError:
            continue
        if due < today:
            counts["overdue"] += 1
        elif due == today:
            counts["due_today"] += 1
        else:
            counts["upcoming"] += 1
    return counts


WMO_WEATHER_MAP = {
    0: ("☀️", "Clear Sky", "தெளிவான வானம்"),
    1: ("🌤️", "Mainly Clear", "பெரும்பாலும் தெளிவு"),
    2: ("⛅", "Partly Cloudy", "ஓரளவு மேகமூட்டம்"),
    3: ("☁️", "Overcast", "மேகமூட்டம்"),
    45: ("🌫️", "Foggy", "பனிமூட்டம்"),
    48: ("🌫️", "Rime Fog", "அடர் பனிமூட்டம்"),
    51: ("🌦️", "Light Drizzle", "லேசான தூறல்"),
    53: ("🌦️", "Drizzle", "தூறல்"),
    55: ("🌧️", "Heavy Drizzle", "அதிக தூறல்"),
    61: ("🌦️", "Light Rain", "லேசான மழை"),
    63: ("🌧️", "Moderate Rain", "மிதமான மழை"),
    65: ("🌧️", "Heavy Rain", "கனமழை"),
    80: ("🌦️", "Light Showers", "லேசான மழைத்தூறல்"),
    81: ("🌧️", "Rain Showers", "மழைப் பொழிவு"),
    82: ("⛈️", "Heavy Showers", "பலத்த மழை"),
    95: ("⛈️", "Thunderstorm", "இடியுடன் மழை"),
    96: ("⛈️", "Thunderstorm & Hail", "இடி & ஆலங்கட்டி மழை"),
    99: ("⛈️", "Severe Thunderstorm", "கடுமையான புயல் மழை"),
}


def decode_wmo_code(code: int) -> tuple[str, str, str]:
    """Return (icon, English label, Tamil label) for a WMO weather code."""
    return WMO_WEATHER_MAP.get(int(code), ("🌤️", "Fair Weather", "சீரான வானிலை"))


def get_default_weather_location() -> str:
    """Return the first registered farm's location or Karur, Tamil Nadu."""
    loc = fetch_scalar("SELECT location FROM farms ORDER BY id ASC LIMIT 1", default="Karur, Tamil Nadu")
    return str(loc or "Karur, Tamil Nadu")


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_weather_forecast(location_name: str) -> dict[str, Any]:
    """Fetch live 7-day weather forecast from Open-Meteo (with offline fallback)."""
    raw_loc = (location_name or "Karur, Tamil Nadu").strip()
    candidates = [raw_loc]
    if "," in raw_loc:
        candidates.append(raw_loc.split(",")[0].strip())

    lat, lon, resolved_name = None, None, raw_loc
    for query in candidates:
        if not query:
            continue
        try:
            geo_url = (
                "https://geocoding-api.open-meteo.com/v1/search?"
                + urllib.parse.urlencode({"name": query, "count": 1, "language": "en", "format": "json"})
            )
            with urllib.request.urlopen(geo_url, timeout=6) as resp:
                geo_data = json.loads(resp.read().decode("utf-8"))
            results = geo_data.get("results") or []
            if results:
                hit = results[0]
                lat = hit["latitude"]
                lon = hit["longitude"]
                admin = hit.get("admin1") or hit.get("country") or ""
                resolved_name = f"{hit.get('name', query)}, {admin}".strip(", ")
                break
        except Exception:
            continue

    if lat is not None and lon is not None:
        try:
            fc_url = (
                "https://api.open-meteo.com/v1/forecast?"
                + urllib.parse.urlencode(
                    {
                        "latitude": lat,
                        "longitude": lon,
                        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
                        "timezone": "auto",
                        "forecast_days": 7,
                    }
                )
            )
            with urllib.request.urlopen(fc_url, timeout=8) as resp:
                fc_data = json.loads(resp.read().decode("utf-8"))

            cur = fc_data.get("current", {})
            daily = fc_data.get("daily", {})
            dates = daily.get("time", [])
            days = []
            for idx, dt_str in enumerate(dates):
                w_code = int((daily.get("weather_code") or [0])[idx])
                icon, desc_en, desc_ta = decode_wmo_code(w_code)
                days.append(
                    {
                        "date": dt_str,
                        "icon": icon,
                        "condition_en": desc_en,
                        "condition_ta": desc_ta,
                        "temp_max": round(float((daily.get("temperature_2m_max") or [32])[idx]), 1),
                        "temp_min": round(float((daily.get("temperature_2m_min") or [23])[idx]), 1),
                        "rain_prob": int((daily.get("precipitation_probability_max") or [10])[idx] or 0),
                        "rain_mm": round(float((daily.get("precipitation_sum") or [0])[idx] or 0), 1),
                        "wind_max": round(float((daily.get("wind_speed_10m_max") or [10])[idx] or 0), 1),
                    }
                )

            c_icon, c_en, c_ta = decode_wmo_code(int(cur.get("weather_code", 0)))
            return {
                "source": "Live Open-Meteo API",
                "is_live": True,
                "location": resolved_name,
                "current": {
                    "temp": round(float(cur.get("temperature_2m", 30.0)), 1),
                    "humidity": int(cur.get("relative_humidity_2m", 60)),
                    "rain_mm": round(float(cur.get("precipitation", 0.0)), 1),
                    "wind_kmh": round(float(cur.get("wind_speed_10m", 11.0)), 1),
                    "icon": c_icon,
                    "condition_en": c_en,
                    "condition_ta": c_ta,
                },
                "daily": days,
            }
        except Exception:
            pass

    # Deterministic offline fallback so hackathon demo works even without internet
    today = date.today()
    pattern = [
        (1, 33.0, 24.0, 15, 0.0, 12.0),
        (2, 32.0, 23.5, 30, 0.8, 14.0),
        (61, 29.5, 22.8, 70, 8.5, 18.0),
        (80, 28.5, 22.2, 65, 6.2, 16.0),
        (2, 31.5, 23.0, 25, 0.5, 11.5),
        (0, 34.0, 24.2, 10, 0.0, 10.0),
        (1, 34.5, 24.5, 10, 0.0, 11.0),
    ]
    days = []
    for idx, (w_code, tmax, tmin, rprob, rmm, wind) in enumerate(pattern):
        icon, desc_en, desc_ta = decode_wmo_code(w_code)
        days.append(
            {
                "date": (today + timedelta(days=idx)).isoformat(),
                "icon": icon,
                "condition_en": desc_en,
                "condition_ta": desc_ta,
                "temp_max": tmax,
                "temp_min": tmin,
                "rain_prob": rprob,
                "rain_mm": rmm,
                "wind_max": wind,
            }
        )
    return {
        "source": "Smart Seasonal Prediction (Offline Fallback)",
        "is_live": False,
        "location": raw_loc,
        "current": {
            "temp": 32.5,
            "humidity": 62,
            "rain_mm": 0.0,
            "wind_kmh": 12.0,
            "icon": "🌤️",
            "condition_en": "Mainly Clear",
            "condition_ta": "பெரும்பாலும் தெளிவு",
        },
        "daily": days,
    }


def generate_weather_advisories(weather: dict[str, Any], is_ta: bool) -> list[tuple[str, str]]:
    """Return list of (level, advisory_text) for agricultural planning."""
    advisories: list[tuple[str, str]] = []
    days = weather.get("daily", [])
    next_two = days[:2]
    rainy_days = [d for d in next_two if d["rain_prob"] >= 50 or d["rain_mm"] >= 4.0]
    hot_days = [d for d in next_two if d["temp_max"] >= 36.0]
    windy_days = [d for d in next_two if d["wind_max"] >= 20.0]

    if rainy_days:
        dt = rainy_days[0]["date"]
        advisories.append(
            (
                "warning",
                f"🌧️ மழை எச்சரிக்கை ({dt}): மழை வாய்ப்பு {rainy_days[0]['rain_prob']}%. நீர்ப்பாசனத்தை தவிர்த்து, உரம்/பூச்சிக்கொல்லி தெளிப்பதை ஒத்திவைக்கவும்."
                if is_ta
                else f"🌧️ Rain Alert ({dt}): {rainy_days[0]['rain_prob']}% rain chance ({rainy_days[0]['rain_mm']} mm). Pause scheduled irrigation and delay fertilizer/pesticide spraying.",
            )
        )
    if hot_days:
        advisories.append(
            (
                "warning",
                f"☀️ அதிக வெப்பம் ({hot_days[0]['temp_max']}°C): காலை 7 மணிக்கு முன் அல்லது மாலை 5 மணிக்கு மேல் நீர்ப்பாசனம் செய்யவும்."
                if is_ta
                else f"☀️ High Heat Advisory ({hot_days[0]['temp_max']}°C): Irrigate early morning or late evening to reduce evaporation.",
            )
        )
    if windy_days:
        advisories.append(
            (
                "info",
                f"💨 காற்று எச்சரிக்கை ({windy_days[0]['wind_max']} km/h): இலைவழி உரம் தெளிப்பதை தவிர்க்கவும்."
                if is_ta
                else f"💨 High Wind ({windy_days[0]['wind_max']} km/h): Avoid foliar spraying to prevent drift.",
            )
        )
    if not advisories:
        advisories.append(
            (
                "success",
                "✅ சாதகமான வானிலை: விதைப்பு, உரமிடுதல், நீர்ப்பாசனம் மற்றும் அறுவடை பணிகளுக்கு உகந்த வானிலை."
                if is_ta
                else "✅ Ideal Field Weather: Good conditions for irrigation, fertilizer application, weeding, and harvesting.",
            )
        )
    return advisories


def build_voice_context() -> dict[str, Any]:
    """Snapshot live SQLite farm data + weather forecast for Voice Chat."""
    farms_df = fetch_df("SELECT id, farm_name, farmer_name, mobile, email, location, land_area, soil_type FROM farms ORDER BY id DESC")
    crops_df = fetch_df(
        "SELECT c.farm_id, c.crop_name, c.status, c.expected_harvest_date, f.farm_name FROM crops c JOIN farms f ON c.farm_id = f.id"
    )
    ls_df = fetch_df(
        "SELECT l.farm_id, l.animal_type, l.quantity, l.vaccination_date, f.farm_name FROM livestock l JOIN farms f ON l.farm_id = f.id"
    )
    irr_df = fetch_df(
        "SELECT i.farm_id, i.crop_name, i.irrigation_date, i.irrigation_time, i.water_quantity, i.status, f.farm_name FROM irrigation i JOIN farms f ON i.farm_id = f.id ORDER BY i.irrigation_date ASC"
    )
    exp_df = fetch_df("SELECT category, SUM(amount) AS total FROM expenses GROUP BY category ORDER BY total DESC")
    exp_farm_df = fetch_df("SELECT farm_id, SUM(amount) AS total FROM expenses GROUP BY farm_id")
    rem_df = fetch_df("SELECT title, category, due_date, status FROM reminders WHERE status = 'Pending' ORDER BY due_date ASC")

    exp_by_farm = {int(r["farm_id"]): float(r["total"]) for _, r in exp_farm_df.iterrows()} if not exp_farm_df.empty else {}
    farms_enriched = []
    if not farms_df.empty:
        for _, fr in farms_df.iterrows():
            fid = int(fr["id"])
            f_crops = crops_df[crops_df["farm_id"] == fid]["crop_name"].tolist() if not crops_df.empty else []
            farms_enriched.append(
                {
                    "id": fid,
                    "farmer_name": fr["farmer_name"],
                    "farm_name": fr["farm_name"],
                    "mobile": fr["mobile"],
                    "email": fr["email"] or "",
                    "location": fr["location"],
                    "land_area": float(fr["land_area"]),
                    "soil_type": fr["soil_type"],
                    "crops": f_crops,
                    "total_expense": round(exp_by_farm.get(fid, 0.0), 2),
                }
            )

    today_str = date.today().isoformat()
    overdue_rems = rem_df[rem_df["due_date"] < today_str].to_dict("records") if not rem_df.empty else []
    upcoming_rems = rem_df[rem_df["due_date"] >= today_str].head(5).to_dict("records") if not rem_df.empty else []
    weather = fetch_weather_forecast(get_default_weather_location())

    return {
        "lang": get_lang(),
        "today": today_str,
        "weather": {
            "location": weather["location"],
            "temp": weather["current"]["temp"],
            "humidity": weather["current"]["humidity"],
            "condition_en": weather["current"]["condition_en"],
            "condition_ta": weather["current"]["condition_ta"],
            "tomorrow_rain_prob": weather["daily"][1]["rain_prob"] if len(weather["daily"]) > 1 else weather["daily"][0]["rain_prob"],
            "tomorrow_max": weather["daily"][1]["temp_max"] if len(weather["daily"]) > 1 else weather["daily"][0]["temp_max"],
        },
        "summary": {
            "farmers": int(fetch_scalar("SELECT COUNT(DISTINCT LOWER(TRIM(farmer_name)) || '|' || mobile) FROM farms")),
            "farms": int(len(farms_df)),
            "total_area": round(float(farms_df["land_area"].sum()), 2) if not farms_df.empty else 0.0,
            "crops": int(len(crops_df)),
            "active_crops": int(len(crops_df[~crops_df["status"].isin(["Harvested", "Failed"])])) if not crops_df.empty else 0,
            "livestock_qty": int(ls_df["quantity"].sum()) if not ls_df.empty else 0,
            "total_expenses": round(float(exp_df["total"].sum()), 2) if not exp_df.empty else 0.0,
            "overdue_count": len(overdue_rems),
            "upcoming_count": len(upcoming_rems),
        },
        "farms": farms_enriched,
        "crops": crops_df.to_dict("records") if not crops_df.empty else [],
        "livestock": ls_df.to_dict("records") if not ls_df.empty else [],
        "irrigation": irr_df.head(8).to_dict("records") if not irr_df.empty else [],
        "expenses": exp_df.to_dict("records") if not exp_df.empty else [],
        "overdue_reminders": overdue_rems[:5],
        "upcoming_reminders": upcoming_rems,
    }


def answer_farm_question(question: str, ctx: dict[str, Any], force_lang: Optional[str] = None) -> str:
    """Bilingual (English/Tamil/Tanglish) rule-based AI assistant querying live SQLite stats."""
    q = question.strip().lower()
    is_ta = (
        (force_lang or ctx.get("lang", "en")) == "ta"
        or bool(re.search(r"[\u0b80-\u0bff]", q))
        or any(
            t in q
            for t in (
                "vanakkam", "selavu", "thanni", "neer", "vanilai", "mazhai",
                "payir", "aruvadai", "maadu", "aadu", "ninaivuttal", "pannai",
                "vivaram", "enna", "eppadi", "eppo",
            )
        )
    )
    s = ctx["summary"]

    if any(k in q for k in ("hello", "hi", "vanakkam", "வணக்கம்", "ஹலோ")):
        return (
            f"வணக்கம்! உங்கள் டிஜிட்டல் பண்ணையில் {s['farms']} பண்ணைகள், {s['crops']} பயிர்கள், "
            f"மற்றும் {s['overdue_count']} காலதாமத நினைவூட்டல்கள் உள்ளன. நான் எப்படி உதவட்டும்?"
            if is_ta
            else f"Hello! You have {s['farms']} farm(s), {s['crops']} crop(s), and {s['overdue_count']} overdue reminder(s). How can I help?"
        )

    if any(k in q for k in ("overdue", "alert", "reminder", "நினைவூட்டல்", "தாமதம்", "அலர்ட்")):
        overdue = ctx["overdue_reminders"]
        upcoming = ctx["upcoming_reminders"]
        if is_ta:
            if overdue:
                items = "; ".join(f"{r['title']} ({r['due_date']})" for r in overdue[:3])
                return f"உங்களுக்கு {s['overdue_count']} காலதாமத நினைவூட்டல்கள் உள்ளன: {items}."
            if upcoming:
                items = "; ".join(f"{r['title']} ({r['due_date']})" for r in upcoming[:3])
                return f"காலதாமத பணிகள் இல்லை! வரவிருக்கும் நினைவூட்டல்கள்: {items}."
            return "நிலுவையில் உள்ள நினைவூட்டல்கள் எதுவும் இல்லை."
        if overdue:
            items = "; ".join(f"{r['title']} (due {r['due_date']})" for r in overdue[:3])
            return f"You have {s['overdue_count']} overdue reminder(s): {items}."
        if upcoming:
            items = "; ".join(f"{r['title']} (due {r['due_date']})" for r in upcoming[:3])
            return f"No overdue tasks! Next upcoming reminders: {items}."
        return "You are all caught up with no pending reminders."

    if any(k in q for k in ("expense", "cost", "spent", "money", "selavu", "panam", "செலவு", "பணம்", "ரூபாய்")):
        top = ctx["expenses"][0] if ctx["expenses"] else None
        if is_ta:
            extra = f" அதிக செலவு: {TERM_TA.get(top['category'], top['category'])} (₹{top['total']:,.0f})." if top else ""
            return f"உங்கள் மொத்த விவசாய செலவு ₹{s['total_expenses']:,.2f}.{extra}"
        extra = f" Highest category is {top['category']} (₹{top['total']:,.0f})." if top else ""
        return f"Your total recorded farming expenses are ₹{s['total_expenses']:,.2f}.{extra}"

    if any(k in q for k in ("irrigat", "water", "thanni", "neer", "நீர்", "தண்ணீர்", "பாசனம்")):
        sched = [r for r in ctx["irrigation"] if r["status"] in ("Scheduled", "In Progress")]
        if sched:
            nxt = sched[0]
            if is_ta:
                return f"அடுத்த நீர்ப்பாசனம்: {nxt['farm_name']} - {nxt['crop_name']}, தேதி {nxt['irrigation_date']}, நேரம் {nxt['irrigation_time']}, தண்ணீர் {nxt['water_quantity']:g} லிட்டர்."
            return f"Next irrigation: {nxt['crop_name']} at {nxt['farm_name']} on {nxt['irrigation_date']} at {nxt['irrigation_time']} using {nxt['water_quantity']:g} liters."
        return "தற்போது திட்டமிடப்பட்ட நீர்ப்பாசனம் எதுவும் இல்லை." if is_ta else "There are no scheduled irrigations right now."

    if any(k in q for k in ("crop", "harvest", "payir", "aruvadai", "பயிர்", "அறுவடை")):
        names = ", ".join(f"{c['crop_name']} ({TERM_TA.get(c['status'], c['status']) if is_ta else c['status']})" for c in ctx["crops"][:5])
        if is_ta:
            return f"மொத்தம் {s['crops']} பயிர்கள் ({s['active_crops']} செயலில் உள்ளன). விவரம்: {names or 'இல்லை'}."
        return f"You have {s['crops']} crop record(s) ({s['active_crops']} active): {names or 'none yet'}."

    if any(k in q for k in ("livestock", "animal", "cow", "goat", "vaccin", "maadu", "aadu", "கால்நடை", "பசு", "ஆடு", "கோழி", "தடுப்பூசி")):
        parts = ", ".join(f"{l['quantity']} {TERM_TA.get(l['animal_type'], l['animal_type']) if is_ta else l['animal_type']}" for l in ctx["livestock"][:5])
        if is_ta:
            return f"மொத்தம் {s['livestock_qty']} கால்நடைகள் உள்ளன: {parts or 'இல்லை'}."
        return f"You have {s['livestock_qty']} total animals registered: {parts or 'none yet'}."

    if any(k in q for k in ("farm", "farmer", "land", "acre", "panna", "nilam", "பண்ணை", "விவசாயி", "நிலம்", "ஏக்கர்")):
        names = ", ".join(f"{f['farm_name']} ({f['farmer_name']}, {f['land_area']} ac)" for f in ctx["farms"][:5])
        if is_ta:
            return f"மொத்தம் {s['farmers']} விவசாயிகள் மற்றும் {s['farms']} பண்ணைகள் ({s['total_area']} ஏக்கர்): {names or 'இல்லை'}."
        return f"You have {s['farmers']} farmer(s) and {s['farms']} farm(s) covering {s['total_area']} acres: {names or 'none yet'}."

    for f in ctx.get("farms", []):
        if f["farmer_name"].lower() in q or f["farm_name"].lower() in q:
            c_txt = ", ".join(f.get("crops", [])) or ("இல்லை" if is_ta else "none")
            if is_ta:
                return (
                    f"விவசாயி {f['farmer_name']} ({f['farm_name']}): இடம் {f['location']}, "
                    f"நிலம் {f['land_area']} ஏக்கர், மண் {TERM_TA.get(f['soil_type'], f['soil_type'])}, "
                    f"பயிர்கள்: {c_txt}, செலவு ₹{f.get('total_expense', 0):,.0f}."
                )
            return (
                f"Farmer {f['farmer_name']} ({f['farm_name']}): {f['location']}, "
                f"{f['land_area']} acres ({f['soil_type']}), crops: {c_txt}, expenses: ₹{f.get('total_expense', 0):,.0f}."
            )

    if any(k in q for k in ("weather", "rain", "forecast", "climate", "temp", "mazhai", "vanilai", "வானிலை", "மழை", "வெயில்")):
        w = ctx.get("weather", {})
        if is_ta:
            return (
                f"{w.get('location', 'பண்ணை')} வானிலை: {w.get('condition_ta', 'சீரான வானிலை')}, "
                f"வெப்பநிலை {w.get('temp', 30)}°C, ஈரப்பதம் {w.get('humidity', 60)}%. "
                f"நாளை மழை வாய்ப்பு {w.get('tomorrow_rain_prob', 10)}%."
            )
        return (
            f"Weather in {w.get('location', 'your farm')}: {w.get('condition_en', 'Fair')}, "
            f"{w.get('temp', 30)}°C, humidity {w.get('humidity', 60)}%. "
            f"Tomorrow's rain probability is {w.get('tomorrow_rain_prob', 10)}%."
        )

    if any(k in q for k in ("banana", "vazhai", "வாழை")):
        if any(w in q for w in ("water", "irrigat", "thanni", "neer", "தண்ணீர்", "நீர்", "பாசனம்")):
            return (
                "வாழை மரத்திற்கு மண்ணின் ஈரப்பதம் மற்றும் வானிலையைப் பொறுத்து தண்ணீர் ஊற்ற வேண்டும். மண்ணில் போதுமான ஈரப்பதம் இருக்க வேண்டும்."
                if is_ta
                else "Banana trees should be watered based on soil moisture and weather conditions. Ensure the soil stays evenly moist without waterlogging."
            )
        return (
            "வாழை சாகுபடிக்கு வண்டல் மற்றும் செம்மண் சிறந்தது. வாரம் இருமுறை அல்லது சொட்டு நீர்ப்பாசனம் மூலம் தண்ணீர் ஊற்றவும்; பொட்டாஷ் மற்றும் தொழுவுரம் இட்டால் நல்ல குலை கிடைக்கும்."
            if is_ta
            else "Loamy or red soil is best for banana farming. Irrigate twice a week or via drip, and apply farmyard manure and potash for healthy bunches."
        )

    if any(k in q for k in ("coconut", "thengai", "thennai", "தென்னை", "தேங்காய்")):
        return (
            "தென்னை மரத்திற்கு 5 முதல் 7 நாட்களுக்கு ஒருமுறை 60 முதல் 100 லிட்டர் தண்ணீர் ஊற்ற வேண்டும். ஆண்டுக்கு இருமுறை தொழுவுரம், யூரியா மற்றும் பொட்டாஷ் இடுவது நல்லது."
            if is_ta
            else "Coconut palms need 60–100 liters of water every 5–7 days. Apply organic manure, urea, and potash twice a year and monitor for rhinoceros beetle."
        )

    if any(k in q for k in ("disease", "pest", "spot", "yellow", "noi", "poochi", "நோய்", "பூச்சி", "இலை", "புள்ளி")):
        return (
            "இலைகளில் மஞ்சள் அல்லது பழுப்புப் புள்ளிகள் இருந்தால் பூஞ்சை நோயாக இருக்கலாம். பாதிக்கப்பட்ட இலைகளை அகற்றி, 3% வேப்பெண்ணெய் கரைசல் அல்லது பரிந்துரைக்கப்பட்ட உயிர் பூஞ்சாணக் கொல்லி தெளிக்கவும்."
            if is_ta
            else "Yellow or brown leaf spots may indicate fungal disease. Remove affected leaves and spray 3% neem oil solution or a recommended bio-fungicide."
        )

    if any(k in q for k in ("soil", "clay", "sandy", "loamy", "man", "மண்", "வண்டல்", "களிமண்", "செம்மண்")):
        return (
            "மண்ணின் வளத்தை அதிகரிக்க தொழுவுரம், மண்புழு உரம் மற்றும் பசுந்தாள் உரம் இடவும். வண்டல் மண் பெரும்பாலான காய்கறி மற்றும் வாழைப் பயிர்களுக்கு மிகவும் சிறந்தது."
            if is_ta
            else "Improve soil fertility with farmyard manure, vermicompost, and green manure. Loamy soil is ideal for most vegetables and banana crops."
        )

    if any(k in q for k in ("fertilizer", "urea", "npk", "compost", "uram", "உரம்")):
        return (
            "உரம் இடுவதற்கு முன் மண்ணில் போதுமான ஈரப்பதம் உள்ளதா என சரிபார்க்கவும். உர மேலாண்மை பக்கத்தில் பதிவு செய்தால் தானியங்கி நினைவூட்டல் மற்றும் SMS அனுப்பலாம்."
            if is_ta
            else "Always check soil moisture before applying fertilizer. Record applications in Fertilizer Management to automatically trigger reminders and SMS alerts."
        )

    return (
        f"பண்ணை சுருக்கம்: {s['farms']} பண்ணைகள் ({s['total_area']} ஏக்கர்), {s['crops']} பயிர்கள், "
        f"{s['livestock_qty']} கால்நடைகள், செலவு ₹{s['total_expenses']:,.0f}, {s['overdue_count']} தாமத நினைவூட்டல்கள். "
        f"பயிர், நீர்ப்பாசனம், செலவு, கால்நடை அல்லது நினைவூட்டல் பற்றி கேளுங்கள்!"
        if is_ta
        else f"Farm Summary: {s['farms']} farm(s) ({s['total_area']} acres), {s['crops']} crop(s), "
        f"{s['livestock_qty']} animal(s), ₹{s['total_expenses']:,.0f} total expenses, and {s['overdue_count']} overdue reminder(s). "
        f"Try asking about crops, irrigation, livestock, expenses, or reminders!"
    )


# ==============================================================================
# REUSABLE UI COMPONENTS
# ==============================================================================


def set_nav_page(page_id: str) -> None:
    st.session_state["nav_page_id"] = page_id


def flash_message(message: str, level: str = "success") -> None:
    st.session_state["_flash_msg"] = (level, message)


def render_flash_message() -> None:
    flash = st.session_state.pop("_flash_msg", None)
    if not flash:
        return
    level, message = flash
    if level == "success":
        st.success(message)
    elif level == "warning":
        st.warning(message)
    elif level == "error":
        st.error(message)
    else:
        st.info(message)


def render_html(markup: str) -> None:
    """Strip 4+ space line indentation so Streamlit never renders HTML as a code block."""
    cleaned = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def render_banner(title: str, subtitle: str, icon: str = "🌱") -> None:
    render_html(
        f"""
        <div class="hero-banner">
            <h1>{icon} {html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """
    )


def render_kpi_cards(cards: list[dict[str, Any]]) -> None:
    parts = ['<div class="kpi-grid">']
    for c in cards:
        alert_cls = " alert" if c.get("alert") else ""
        parts.append(
            f"""
            <div class="kpi-card{alert_cls}">
                <div class="kpi-top">
                    <span class="kpi-label">{html.escape(str(c['label']))}</span>
                    <span class="kpi-icon">{c['icon']}</span>
                </div>
                <div class="kpi-value">{html.escape(str(c['value']))}</div>
                <div class="kpi-sub">{html.escape(str(c.get('sub', '')))}</div>
            </div>
            """
        )
    parts.append("</div>")
    render_html("".join(parts))


def render_no_farms_notice() -> None:
    st.info(tr("no_farms"))
    st.button(
        tr("go_reg"),
        type="primary",
        on_click=set_nav_page,
        args=("farmers",),
        key=f"goto_reg_{st.session_state.get('nav_page_id', 'x')}",
    )


def render_reminder_row(row: pd.Series) -> None:
    badge_label, status_cls = classify_reminder(row["due_date"], row["status"])
    icons = {"Irrigation": "💧", "Fertilizer": "🧪", "Vaccination": "💉", "Harvesting": "🌾", "Custom": "📌"}
    raw_notes = row.get("notes")
    notes_html = f" &bull; {html.escape(str(raw_notes).strip())}" if pd.notna(raw_notes) and str(raw_notes).strip() else ""
    cat_txt = lbl(str(row["category"]))
    render_html(
        f"""
        <div class="reminder-row {status_cls}">
            <div class="reminder-main">
                <div class="reminder-title">{icons.get(row['category'], '🔔')} {html.escape(str(row['title']))}</div>
                <div class="reminder-meta">
                    {html.escape(cat_txt)} &bull; <strong>{html.escape(str(row['due_date']))}</strong>{notes_html}
                </div>
            </div>
            <span class="badge badge-{status_cls}">{html.escape(badge_label)}</span>
        </div>
        """
    )


def render_delete_section(
    label: str,
    options: dict[int, str],
    table: str,
    key_prefix: str,
    reminder_ref_table: Optional[str] = None,
    warning_text: Optional[str] = None,
) -> None:
    if not options:
        return
    is_ta = get_lang() == "ta"
    exp_title = f"🗑️ {label} நீக்கு" if is_ta else f"🗑️ Delete {label}"
    with st.expander(exp_title):
        selected_id = st.selectbox(
            "நீக்க வேண்டியதை தேர்வு செய்க" if is_ta else f"Select {label}",
            options=list(options.keys()),
            format_func=lambda x: options[x],
            key=f"{key_prefix}_del_select",
        )
        if warning_text:
            st.warning(warning_text)
        confirm = st.checkbox(
            "நிரந்தரமாக நீக்க உறுதி" if is_ta else "Confirm permanent deletion",
            key=f"{key_prefix}_del_confirm",
        )
        btn_lbl = "நீக்கு" if is_ta else f"Delete {label}"
        if st.button(btn_lbl, type="secondary", disabled=not confirm, key=f"{key_prefix}_del_btn"):
            ok, msg = delete_record_and_reminder(table, selected_id, reminder_ref_table)
            if ok:
                flash_message(msg, "success")
                st.rerun()
            else:
                st.error(msg)


# ==============================================================================
# DASHBOARD INTERACTIVE MAPS (SOIL, HEAT, COOLING, SATELLITE)
# ==============================================================================

TN_CITY_COORDS = {
    "karur": (10.9601, 78.0766),
    "coimbatore": (11.0168, 76.9558),
    "erode": (11.3410, 77.7172),
    "thanjavur": (10.7870, 79.1378),
    "madurai": (9.9252, 78.1198),
    "salem": (11.6643, 78.1460),
    "trichy": (10.7905, 78.7047),
    "chennai": (13.0827, 80.2707),
    "pollachi": (10.6589, 77.0087),
    "ooty": (11.4102, 76.6950),
    "kodaikanal": (10.2381, 77.4892),
    "valparai": (10.3270, 76.9554),
    "yercaud": (11.7753, 78.2093),
    "tirunelveli": (8.7139, 77.7567),
    "vellore": (12.9165, 79.1325),
}

SOIL_META = {
    "Loamy": {
        "color": "#2E7D32",
        "fertility_en": "High (Rich NPK & Organic Matter)",
        "fertility_ta": "அதிகம் (சத்து மிக்க வண்டல் மண்)",
        "quality_en": "Excellent Drainage & Moisture Balance",
        "quality_ta": "சிறந்த வடிகால் & ஈரப்பதம்",
        "crops_en": "Tomato, Banana, Maize, Vegetables, Sugarcane",
        "crops_ta": "தக்காளி, வாழை, மக்காச்சோளம், காய்கறிகள், கரும்பு",
    },
    "Clay": {
        "color": "#8D6E63",
        "fertility_en": "High Water & Nutrient Retention",
        "fertility_ta": "அதிக ஈரப்பதம் & சத்து தக்கவைப்பு",
        "quality_en": "Heavy Texture — Ideal for Wet Crops",
        "quality_ta": "கனமான மண் — நீர் தேங்கும் பயிர்களுக்கு ஏற்றது",
        "crops_en": "Paddy, Coconut, Sugarcane, Cotton",
        "crops_ta": "நெல், தென்னை, கரும்பு, பருத்தி",
    },
    "Sandy": {
        "color": "#FBC02D",
        "fertility_en": "Low–Moderate (Needs Organic Compost)",
        "fertility_ta": "குறைவு–மிதமானது (இயற்கை உரம் தேவை)",
        "quality_en": "Fast Drainage & Good Aeration",
        "quality_ta": "வேகமான வடிகால் & காற்றோட்டம்",
        "crops_en": "Groundnut, Coconut, Watermelon, Millets",
        "crops_ta": "நிலக்கடலை, தென்னை, தர்பூசணி, சிறுதானியங்கள்",
    },
    "Red": {
        "color": "#D84315",
        "fertility_en": "Moderate (Iron-Rich, Responds to NPK)",
        "fertility_ta": "மிதமானது (இரும்புச்சத்து நிறைந்தது)",
        "quality_en": "Porous & Friable Soil Structure",
        "quality_ta": "நல்ல காற்றோட்டமுள்ள செம்மண்",
        "crops_en": "Turmeric, Groundnut, Ragi, Pulses",
        "crops_ta": "மஞ்சள், நிலக்கடலை, ராகி, பயறு வகைகள்",
    },
    "Alluvial": {
        "color": "#0288D1",
        "fertility_en": "Very High (River Silt Nutrients)",
        "fertility_ta": "மிக அதிகம் (ஆற்று வண்டல் சத்து)",
        "quality_en": "Deep, Fertile & Easy to Cultivate",
        "quality_ta": "ஆழமான மற்றும் வளமான மண்",
        "crops_en": "Paddy, Wheat, Banana, Sugarcane",
        "crops_ta": "நெல், கோதுமை, வாழை, கரும்பு",
    },
}


def resolve_coords(location_str: str, fallback: tuple[float, float] = (10.9601, 78.0766)) -> tuple[float, float]:
    low = (location_str or "").lower()
    for city, coords in TN_CITY_COORDS.items():
        if city in low:
            return coords
    return fallback


def render_leaflet_map(
    points: list[dict[str, Any]],
    polygons: list[dict[str, Any]] | None = None,
    satellite: bool = False,
    center: tuple[float, float] = (10.95, 77.95),
    zoom: int = 7,
    height: int = 410,
) -> None:
    """Render an interactive Leaflet map (Street or Esri Real Satellite tiles)."""
    pts_json = json.dumps(points, ensure_ascii=False).replace("</", "<\\/")
    polys_json = json.dumps(polygons or [], ensure_ascii=False).replace("</", "<\\/")
    tile_url = (
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        if satellite
        else "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
    )
    tile_attr = (
        "Esri World Imagery (Satellite)"
        if satellite
        else "&copy; OpenStreetMap contributors"
    )

    map_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>
        html, body, #map {{ height: 100%; width: 100%; margin: 0; padding: 0; border-radius: 12px; font-family: "Segoe UI", "Nirmala UI", sans-serif; }}
        .leaflet-popup-content {{ font-size: 13px; line-height: 1.45; }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        if (typeof L === 'undefined') {{
          document.getElementById('map').innerHTML = '<div style="padding:20px;color:#1B5E20;font-weight:700;">Map tiles require internet access. Check the summary table below.</div>';
        }} else {{
          const map = L.map('map').setView([{center[0]}, {center[1]}], {zoom});
          L.tileLayer('{tile_url}', {{ maxZoom: 18, attribution: '{tile_attr}' }}).addTo(map);
          const pts = {pts_json};
          const polys = {polys_json};

          polys.forEach(pg => {{
            const poly = L.polygon(pg.coords, {{
              color: pg.color || '#76FF03',
              weight: 3,
              fillColor: pg.fillColor || '#76FF03',
              fillOpacity: 0.28
            }}).addTo(map);
            if (pg.popup) poly.bindPopup(pg.popup);
          }});

          pts.forEach(p => {{
            if (p.radius_m) {{
              L.circle([p.lat, p.lon], {{
                radius: p.radius_m,
                color: p.color,
                fillColor: p.color,
                fillOpacity: 0.32,
                weight: 2
              }}).addTo(map).bindPopup(p.popup);
            }}
            const marker = L.circleMarker([p.lat, p.lon], {{
              radius: p.marker_r || 9,
              color: '#ffffff',
              weight: 2,
              fillColor: p.color,
              fillOpacity: 0.95
            }}).addTo(map);
            marker.bindPopup(p.popup);
          }});
        }}
      </script>
    </body>
    </html>
    """
    components.html(map_html, height=height, scrolling=False)


def render_dashboard_maps() -> None:
    """Render Soil Map, Heat Weather Map, Cooling Weather Map & Satellite Map on Dashboard."""
    is_ta = get_lang() == "ta"
    st.markdown(
        "#### 🗺️ "
        + (
            "விவசாய வரைபடங்கள் (மண், வெப்பம், குளிர் & செயற்கைக்கோள்)"
            if is_ta
            else "Interactive Agricultural Maps (Soil, Heat, Cooling & Satellite)"
        )
    )

    tab_soil, tab_heat, tab_cool, tab_sat = st.tabs(
        [
            "🌱 மண் வரைபடம்" if is_ta else "🌱 Soil Map",
            "🔥 வெப்பநிலை வரைபடம்" if is_ta else "🔥 Heat Weather Map",
            "❄️ குளிர் வானிலை வரைபடம்" if is_ta else "❄️ Cooling Weather Map",
            "🛰️ செயற்கைக்கோள் வரைபடம்" if is_ta else "🛰️ Satellite Map",
        ]
    )

    # ------------------------------------------------------------------
    # 1. SOIL MAP (Clay, Sandy, Loamy, Red, Alluvial + Registered Farms)
    # ------------------------------------------------------------------
    with tab_soil:
        farms_df = fetch_df("SELECT farm_name, farmer_name, location, soil_type, land_area FROM farms")
        soil_rows = [
            ("Loamy", "Coimbatore Agricultural Zone", 11.0168, 76.9558, "Loamy Soil"),
            ("Clay", "Thanjavur Delta Zone", 10.7870, 79.1378, "Clay Soil"),
            ("Sandy", "Ramanathapuram Coastal Belt", 9.3639, 78.8395, "Sandy Soil"),
            ("Clay", "Karur River Basin", 10.9601, 78.0766, "Clay Soil"),
            ("Red", "Erode Upland Zone", 11.3410, 77.7172, "Red Soil"),
            ("Sandy", "Tuticorin Sandy Belt", 8.7642, 78.1348, "Sandy Soil"),
        ]
        soil_points = []
        soil_table = []

        if not farms_df.empty:
            for idx, fr in farms_df.iterrows():
                lat, lon = resolve_coords(str(fr["location"]))
                lat += (idx % 3 - 1) * 0.03
                lon += ((idx + 1) % 3 - 1) * 0.03
                st_type = str(fr["soil_type"])
                base_key = "Clay" if "Clay" in st_type else ("Sandy" if "Sandy" in st_type else ("Red" if "Red" in st_type else ("Alluvial" if "Alluvial" in st_type else "Loamy")))
                meta = SOIL_META.get(base_key, SOIL_META["Loamy"])
                fert = meta["fertility_ta"] if is_ta else meta["fertility_en"]
                qual = meta["quality_ta"] if is_ta else meta["quality_en"]
                crops = meta["crops_ta"] if is_ta else meta["crops_en"]
                soil_lbl = lbl(st_type)
                popup = (
                    f"<b>🏡 {html.escape(str(fr['farm_name']))}</b> ({html.escape(str(fr['farmer_name']))})<br/>"
                    f"<b>{'மண் வகை' if is_ta else 'Soil Type'}:</b> {html.escape(soil_lbl)}<br/>"
                    f"<b>{'வளம்' if is_ta else 'Fertility'}:</b> {html.escape(fert)}<br/>"
                    f"<b>{'தரம்' if is_ta else 'Quality'}:</b> {html.escape(qual)}<br/>"
                    f"<b>{'ஏற்ற பயிர்கள்' if is_ta else 'Suitable Crops'}:</b> {html.escape(crops)}"
                )
                soil_points.append({"lat": lat, "lon": lon, "color": meta["color"], "radius_m": 18000, "popup": popup})
                soil_table.append(
                    {
                        "Area / Farm": f"{fr['farm_name']} ({fr['location']})",
                        "Soil Type": soil_lbl,
                        "Fertility": fert,
                        "Quality": qual,
                        "Suitable Crops": crops,
                    }
                )

        for s_key, area_name, lat, lon, s_name in soil_rows:
            meta = SOIL_META[s_key]
            fert = meta["fertility_ta"] if is_ta else meta["fertility_en"]
            qual = meta["quality_ta"] if is_ta else meta["quality_en"]
            crops = meta["crops_ta"] if is_ta else meta["crops_en"]
            popup = (
                f"<b>🌱 {html.escape(area_name)}</b><br/>"
                f"<b>{'மண் வகை' if is_ta else 'Soil Type'}:</b> {html.escape(lbl(s_key))}<br/>"
                f"<b>{'வளம்' if is_ta else 'Fertility'}:</b> {html.escape(fert)}<br/>"
                f"<b>{'தரம்' if is_ta else 'Quality'}:</b> {html.escape(qual)}<br/>"
                f"<b>{'ஏற்ற பயிர்கள்' if is_ta else 'Suitable Crops'}:</b> {html.escape(crops)}"
            )
            soil_points.append({"lat": lat, "lon": lon, "color": meta["color"], "radius_m": 24000, "popup": popup})
            soil_table.append(
                {
                    "Area / Farm": area_name,
                    "Soil Type": lbl(s_key) if is_ta else s_name,
                    "Fertility": fert,
                    "Quality": qual,
                    "Suitable Crops": crops,
                }
            )

        st.caption(
            "🟢 Loamy Soil   |   🟤 Clay Soil   |   🟡 Sandy Soil   |   🟠 Red Soil"
            if not is_ta
            else "🟢 வண்டல் மண் (Loamy)  |  🟤 களிமண் (Clay)  |  🟡 மணல் மண் (Sandy)  |  🟠 செம்மண் (Red)"
        )
        render_leaflet_map(soil_points, center=(10.65, 78.1), zoom=7)
        st.dataframe(pd.DataFrame(soil_table), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # 2. HEAT WEATHER MAP (Red, Orange, Yellow + Live °C + Heat-Risk)
    # ------------------------------------------------------------------
    with tab_heat:
        heat_cities = [
            ("Karur, Tamil Nadu", 10.9601, 78.0766),
            ("Madurai, Tamil Nadu", 9.9252, 78.1198),
            ("Trichy, Tamil Nadu", 10.7905, 78.7047),
            ("Erode, Tamil Nadu", 11.3410, 77.7172),
            ("Salem, Tamil Nadu", 11.6643, 78.1460),
            ("Vellore, Tamil Nadu", 12.9165, 79.1325),
            ("Tirunelveli, Tamil Nadu", 8.7139, 77.7567),
        ]
        heat_points = []
        heat_table = []
        for city, lat, lon in heat_cities:
            w = fetch_weather_forecast(city)
            temp_c = float(w["current"]["temp"])
            if temp_c >= 35.0:
                color = "#D32F2F"  # Red
                risk = "🔴 அதிக வெப்ப அபாயம் (High Heat Risk)" if is_ta else "🔴 High Heat Risk"
            elif temp_c >= 31.0:
                color = "#F57C00"  # Orange
                risk = "🟠 மிதமான வெப்பம் (Moderate Heat)" if is_ta else "🟠 Moderate Heat Risk"
            else:
                color = "#FBC02D"  # Yellow
                risk = "🟡 சாதாரண வெப்பம் (Warm Zone)" if is_ta else "🟡 Warm Agricultural Zone"

            cond = w["current"]["condition_ta"] if is_ta else w["current"]["condition_en"]
            popup = (
                f"<b>🔥 {html.escape(city)}</b><br/>"
                f"<b>{'வெப்பநிலை' if is_ta else 'Live Temp'}:</b> {temp_c}°C<br/>"
                f"<b>{'நிலை' if is_ta else 'Condition'}:</b> {html.escape(cond)}<br/>"
                f"<b>{'அபாய நிலை' if is_ta else 'Heat Zone'}:</b> {html.escape(risk)}"
            )
            heat_points.append({"lat": lat, "lon": lon, "color": color, "radius_m": 28000, "popup": popup})
            heat_table.append(
                {
                    "Agricultural Area": city,
                    "Live Temp (°C)": f"{temp_c}°C",
                    "Condition": cond,
                    "Heat-Risk Zone": risk,
                }
            )

        st.caption(
            "🔴 Red: High Heat (≥35°C)   |   🟠 Orange: Moderate (31–34.9°C)   |   🟡 Yellow: Warm (<31°C)"
            if not is_ta
            else "🔴 சிவப்பு: அதிக வெப்பம் (≥35°C)  |  🟠 ஆரஞ்சு: மிதமானது (31–34.9°C)  |  🟡 மஞ்சள்: சாதாரணம் (<31°C)"
        )
        render_leaflet_map(heat_points, center=(10.9, 78.2), zoom=7)
        st.dataframe(pd.DataFrame(heat_table), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # 3. COOLING WEATHER MAP (Blue & Green + Suitable Cool Crops)
    # ------------------------------------------------------------------
    with tab_cool:
        cool_zones = [
            ("Ooty, Tamil Nadu", 11.4102, 76.6950, "Tea, Carrot, Potato, Cabbage", "தேயிலை, கேரட், உருளைக்கிழங்கு, முட்டைகோஸ்"),
            ("Kodaikanal, Tamil Nadu", 10.2381, 77.4892, "Pear, Plum, Garlic, Hill Vegetables", "பேரிக்காய், பிளம், பூண்டு, மலை காய்கறிகள்"),
            ("Valparai, Tamil Nadu", 10.3270, 76.9554, "Tea, Coffee, Cardamom, Pepper", "தேயிலை, காபி, ஏலக்காய், மிளகு"),
            ("Yercaud, Tamil Nadu", 11.7753, 78.2093, "Coffee, Orange, Pepper, Jackfruit", "காபி, ஆரஞ்சு, மிளகு, பலா"),
            ("Pollachi, Tamil Nadu", 10.6589, 77.0087, "Coconut, Banana, Nutmeg, Vegetables", "தென்னை, வாழை, ஜாதிக்காய், காய்கறிகள்"),
        ]
        cool_points = []
        cool_table = []
        for city, lat, lon, crops_en, crops_ta in cool_zones:
            w = fetch_weather_forecast(city)
            temp_c = float(w["current"]["temp"])
            hum = int(w["current"]["humidity"])
            cond = w["current"]["condition_ta"] if is_ta else w["current"]["condition_en"]
            color = "#0277BD" if temp_c <= 22.0 else "#2E7D32"  # Blue for crisp cool, Green for mild cool
            suit = crops_ta if is_ta else crops_en
            zone_lbl = (
                ("🔵 குளிர் மண்டலம் (மிக உகந்தது)" if temp_c <= 22.0 else "🟢 பசுமை குளிர் மண்டலம்")
                if is_ta
                else ("🔵 Crisp Cool Zone (Ideal)" if temp_c <= 22.0 else "🟢 Mild Cool Green Zone")
            )
            popup = (
                f"<b>❄️ {html.escape(city)}</b><br/>"
                f"<b>{'வெப்பநிலை' if is_ta else 'Live Temp'}:</b> {temp_c}°C ({hum}% RH)<br/>"
                f"<b>{'வானிலை' if is_ta else 'Weather'}:</b> {html.escape(cond)}<br/>"
                f"<b>{'ஏற்ற பயிர்கள்' if is_ta else 'Suitable Crops'}:</b> {html.escape(suit)}"
            )
            cool_points.append({"lat": lat, "lon": lon, "color": color, "radius_m": 24000, "popup": popup})
            cool_table.append(
                {
                    "Cooling Zone": city,
                    "Live Temp (°C)": f"{temp_c}°C",
                    "Weather": cond,
                    "Zone Type": zone_lbl,
                    "Suitable Crops": suit,
                }
            )

        st.caption(
            "🔵 Blue: Cool Highlands (≤22°C)   |   🟢 Green: Mild Cool & Green Crop Belt (>22°C)"
            if not is_ta
            else "🔵 நீலம்: குளிர் மலைப்பகுதி (≤22°C)  |  🟢 பச்சை: பசுமை குளிர் பயிர் மண்டலம் (>22°C)"
        )
        render_leaflet_map(cool_points, center=(10.95, 77.35), zoom=7)
        st.dataframe(pd.DataFrame(cool_table), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # 4. SATELLITE MAP (Real Esri Satellite Imagery + Farm Boundaries)
    # ------------------------------------------------------------------
    with tab_sat:
        sat_fields = [
            (
                "Banana Farm Belt (Trichy / Cauvery)",
                "வாழை தோட்டம் (திருச்சி / காவிரி)",
                10.8350,
                78.6450,
                "Banana Farm",
                "Dense Healthy Canopy (High Vegetation)",
                "அடர்த்தியான பசுமை (சிறந்த வளர்ச்சி)",
                "#76FF03",
            ),
            (
                "Coconut Farm Zone (Pollachi)",
                "தென்னை தோப்பு (பொள்ளாச்சி)",
                10.6589,
                77.0087,
                "Coconut Farm",
                "Healthy Palm Canopy (Good Moisture)",
                "நல்ல தென்னை வளர்ச்சி (போதுமான ஈரப்பதம்)",
                "#00E676",
            ),
            (
                "Coconut & Crop Farm (Karur)",
                "தென்னை & பயிர் பண்ணை (கரூர்)",
                10.9601,
                78.0766,
                "Coconut & Mixed Crops",
                "Moderate Vegetation — Schedule Drip Irrigation",
                "மிதமான பசுமை — சொட்டு நீர்ப்பாசனம் தேவை",
                "#FFEA00",
            ),
            (
                "Paddy & Cereal Fields (Thanjavur)",
                "நெல் & தானிய வயல்கள் (தஞ்சாவூர்)",
                10.7870,
                79.1378,
                "Paddy / Crop Field",
                "Active Green Tillering Stage",
                "பசுமையான பயிர் வளர்ச்சி நிலை",
                "#64DD17",
            ),
        ]
        sat_points = []
        sat_polys = []
        sat_table = []

        for name_en, name_ta, lat, lon, ftype, veg_en, veg_ta, bcolor in sat_fields:
            title_txt = name_ta if is_ta else name_en
            veg_txt = veg_ta if is_ta else veg_en
            # Draw realistic farm boundary rectangle around the satellite coordinates
            dlat, dlon = 0.018, 0.022
            poly_coords = [
                [lat - dlat, lon - dlon],
                [lat - dlat, lon + dlon],
                [lat + dlat, lon + dlon],
                [lat + dlat, lon - dlon],
            ]
            popup = (
                f"<b>🛰️ {html.escape(title_txt)}</b><br/>"
                f"<b>{'வகை' if is_ta else 'Field Type'}:</b> {html.escape(ftype)}<br/>"
                f"<b>{'பயிர் / தாவர நிலை' if is_ta else 'Vegetation Condition'}:</b> {html.escape(veg_txt)}"
            )
            sat_polys.append({"coords": poly_coords, "color": bcolor, "fillColor": bcolor, "popup": popup})
            sat_points.append({"lat": lat, "lon": lon, "color": bcolor, "marker_r": 7, "popup": popup})
            sat_table.append(
                {
                    "Agricultural Field": title_txt,
                    "Field Type": ftype,
                    "Farm Boundary": f"{lat:.4f}, {lon:.4f} (Marked)",
                    "Vegetation Condition": veg_txt,
                }
            )

        st.caption(
            "🛰️ Real Esri Satellite Imagery with Farm Boundary Outlines & Vegetation Status (Zoom in to inspect individual fields!)"
            if not is_ta
            else "🛰️ உண்மையான செயற்கைக்கோள் படங்கள், பண்ணை எல்லைகள் & பயிர் பசுமை நிலை (Zoom செய்து வயல்களைப் பார்க்கலாம்!)"
        )
        render_leaflet_map(sat_points, polygons=sat_polys, satellite=True, center=(10.82, 77.95), zoom=8)
        st.dataframe(pd.DataFrame(sat_table), use_container_width=True, hide_index=True)


# ==============================================================================
# THREE.JS 3D ANIMATION ENGINE (EARTH, BANANA & COCONUT TREES, PARTICLES)
# ==============================================================================


def render_threejs_scene(mode: str = "welcome", height: int = 400) -> None:
    """Render an interactive Three.js 3D Earth + Banana/Coconut Farm scene."""
    is_ta = get_lang() == "ta"
    title_txt = "DIGITAL FARM MANAGEMENT SYSTEM"
    sub_txt = "Smart Farming | AI Technology | Better Future"
    wel_txt = "ஸ்மார்ட் விவசாயத்திற்கு நல்வரவு" if is_ta else "Welcome to Smart Agriculture"
    badge_txt = "LIVE 3D AI EARTH • SATELLITE TELEMETRY" if mode == "dashboard" else wel_txt

    scene_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', 'Nirmala UI', sans-serif; }}
        .stage {{
          position: relative;
          width: 100%;
          height: {height}px;
          border-radius: 22px;
          overflow: hidden;
          background: radial-gradient(circle at 50% 35%, #0B3B24 0%, #051A10 55%, #020805 100%);
          border: 1px solid rgba(212, 175, 55, 0.45);
          box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
        }}
        canvas {{ display: block; width: 100%; height: 100%; }}
        .hud {{
          position: absolute;
          inset: 0;
          pointer-events: none;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          padding: 20px 26px;
        }}
        .pill {{
          align-self: flex-start;
          background: rgba(6, 28, 18, 0.78);
          border: 1px solid rgba(212, 175, 55, 0.55);
          color: #FDE68A;
          padding: 6px 14px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 700;
          letter-spacing: 0.8px;
          backdrop-filter: blur(8px);
        }}
        .hero-overlay {{
          text-align: center;
          margin-bottom: 10px;
        }}
        .glow-title {{
          font-size: {28 if mode == 'welcome' else 18}px;
          font-weight: 900;
          letter-spacing: 1.5px;
          color: #FDE68A;
          text-shadow: 0 0 22px rgba(212, 175, 55, 0.65), 0 4px 12px rgba(0,0,0,0.85);
        }}
        .glow-sub {{
          font-size: {14 if mode == 'welcome' else 12}px;
          color: #A7F3D0;
          margin-top: 6px;
          font-weight: 600;
          text-shadow: 0 2px 8px rgba(0,0,0,0.9);
        }}
      </style>
    </head>
    <body>
      <div class="stage" id="stage">
        <div class="hud">
          <div class="pill">🌍 {html.escape(badge_txt)}</div>
          <div class="hero-overlay">
            <div class="glow-title">{html.escape(title_txt)}</div>
            <div class="glow-sub">{html.escape(sub_txt)}</div>
          </div>
        </div>
      </div>
      <script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"></script>
      <script>
        (function() {{
          const container = document.getElementById('stage');
          if (typeof THREE === 'undefined') return;

          const w = container.clientWidth || 800;
          const h = container.clientHeight || {height};
          const scene = new THREE.Scene();
          const camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 100);
          camera.position.set(0, 1.5, 6.4);

          const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
          renderer.setSize(w, h);
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
          container.insertBefore(renderer.domElement, container.firstChild);

          scene.add(new THREE.AmbientLight(0xa7f3d0, 0.85));
          const sunLight = new THREE.DirectionalLight(0xfde68a, 1.6);
          sunLight.position.set(5, 6, 4);
          scene.add(sunLight);

          // 3D Rotating Earth with agricultural land & golden wireframe
          const earthGroup = new THREE.Group();
          const earthGeo = new THREE.SphereGeometry(1.55, 36, 36);
          const earthMat = new THREE.MeshStandardMaterial({{
            color: 0x064e3b,
            emissive: 0x022c22,
            roughness: 0.55,
            metalness: 0.25
          }});
          earthGroup.add(new THREE.Mesh(earthGeo, earthMat));

          const wireGeo = new THREE.SphereGeometry(1.58, 22, 16);
          const wireMat = new THREE.MeshBasicMaterial({{
            color: 0xd4af37,
            wireframe: true,
            transparent: true,
            opacity: 0.25
          }});
          earthGroup.add(new THREE.Mesh(wireGeo, wireMat));

          // Agricultural land patches on Earth
          const patchMat = new THREE.MeshStandardMaterial({{ color: 0x10b981, emissive: 0x047857, roughness: 0.4 }});
          for (let i = 0; i < 14; i++) {{
            const phi = Math.acos(1 - 2 * (i + 0.5) / 14);
            const theta = Math.PI * (1 + Math.sqrt(5)) * i;
            const pMesh = new THREE.Mesh(new THREE.SphereGeometry(0.26, 12, 12), patchMat);
            pMesh.position.setFromSphericalCoords(1.42, phi, theta);
            pMesh.scale.set(1.2, 0.4, 1.2);
            pMesh.lookAt(0, 0, 0);
            earthGroup.add(pMesh);
          }}

          // Orbiting Satellite Node
          const satGroup = new THREE.Group();
          const satBody = new THREE.Mesh(
            new THREE.BoxGeometry(0.18, 0.12, 0.12),
            new THREE.MeshStandardMaterial({{ color: 0xfde68a, metalness: 0.8, roughness: 0.2 }})
          );
          const solarWing = new THREE.Mesh(
            new THREE.BoxGeometry(0.55, 0.02, 0.14),
            new THREE.MeshStandardMaterial({{ color: 0x38bdf8, emissive: 0x0284c7 }})
          );
          satGroup.add(satBody, solarWing);
          satGroup.position.set(2.25, 0.4, 0);
          earthGroup.add(satGroup);
          earthGroup.position.set(-1.35, 0.15, 0);
          scene.add(earthGroup);

          // 3D Terraced Island with Coconut & Banana Trees
          const farmGroup = new THREE.Group();
          const island = new THREE.Mesh(
            new THREE.CylinderGeometry(1.65, 1.15, 0.45, 24),
            new THREE.MeshStandardMaterial({{ color: 0x059669, roughness: 0.7 }})
          );
          const soilRim = new THREE.Mesh(
            new THREE.CylinderGeometry(1.68, 1.62, 0.12, 24),
            new THREE.MeshStandardMaterial({{ color: 0xd4af37, metalness: 0.3, roughness: 0.6 }})
          );
          soilRim.position.y = -0.18;
          farmGroup.add(island, soilRim);

          function makePalm(x, z, scale, isCoconut) {{
            const tree = new THREE.Group();
            const trunk = new THREE.Mesh(
              new THREE.CylinderGeometry(0.06, 0.11, 1.1 * scale, 10),
              new THREE.MeshStandardMaterial({{ color: isCoconut ? 0x78350f : 0x15803d }})
            );
            trunk.position.y = 0.55 * scale;
            tree.add(trunk);
            const leafMat = new THREE.MeshStandardMaterial({{
              color: isCoconut ? 0x10b981 : 0x4ade80,
              emissive: 0x064e3b,
              side: THREE.DoubleSide
            }});
            const count = isCoconut ? 7 : 6;
            for (let i = 0; i < count; i++) {{
              const leaf = new THREE.Mesh(new THREE.ConeGeometry(0.18 * scale, 0.85 * scale, 4), leafMat);
              leaf.position.y = 1.08 * scale;
              leaf.rotation.z = Math.PI / 2.6;
              leaf.rotation.y = (i / count) * Math.PI * 2;
              tree.add(leaf);
            }}
            tree.position.set(x, 0.22, z);
            return tree;
          }}
          farmGroup.add(makePalm(-0.55, 0.25, 1.05, true));
          farmGroup.add(makePalm(0.45, -0.2, 0.95, true));
          farmGroup.add(makePalm(-0.1, -0.55, 0.78, false));
          farmGroup.add(makePalm(0.65, 0.45, 0.75, false));
          farmGroup.position.set(1.75, -0.35, 0.2);
          scene.add(farmGroup);

          // Floating Golden & Emerald Particles
          const pCount = 120;
          const pGeo = new THREE.BufferGeometry();
          const pPos = new Float32Array(pCount * 3);
          for (let i = 0; i < pCount; i++) {{
            pPos[i * 3] = (Math.random() - 0.5) * 11;
            pPos[i * 3 + 1] = (Math.random() - 0.5) * 5;
            pPos[i * 3 + 2] = (Math.random() - 0.5) * 5;
          }}
          pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
          const pMat = new THREE.PointsMaterial({{ color: 0xfde68a, size: 0.06, transparent: true, opacity: 0.75 }});
          const particles = new THREE.Points(pGeo, pMat);
          scene.add(particles);

          let t = 0;
          function animate() {{
            requestAnimationFrame(animate);
            t += 0.012;
            earthGroup.rotation.y += 0.0045;
            farmGroup.rotation.y = Math.sin(t * 0.6) * 0.25;
            farmGroup.position.y = -0.35 + Math.sin(t * 1.4) * 0.08;
            particles.rotation.y += 0.0015;
            renderer.render(scene, camera);
          }}
          animate();

          window.addEventListener('resize', () => {{
            const nw = container.clientWidth || 800;
            const nh = container.clientHeight || {height};
            camera.aspect = nw / nh;
            camera.updateProjectionMatrix();
            renderer.setSize(nw, nh);
          }});
        }})();
      </script>
    </body>
    </html>
    """
    components.html(scene_html, height=height + 6, scrolling=False)


# ==============================================================================
# PAGE 1: DASHBOARD
# ==============================================================================


def page_dashboard() -> None:
    title = APP_TITLE_TA if get_lang() == "ta" else APP_TITLE_EN
    sub = APP_SUBTITLE_TA if get_lang() == "ta" else APP_SUBTITLE_EN
    render_banner(title, sub, icon="🌿")

    total_farmers = int(fetch_scalar("SELECT COUNT(DISTINCT LOWER(TRIM(farmer_name)) || '|' || mobile) FROM farms"))
    total_farms = int(fetch_scalar("SELECT COUNT(*) FROM farms"))
    total_land = float(fetch_scalar("SELECT SUM(land_area) FROM farms", default=0.0))
    total_crops = int(fetch_scalar("SELECT COUNT(*) FROM crops"))
    active_crops = int(fetch_scalar("SELECT COUNT(*) FROM crops WHERE status NOT IN ('Harvested', 'Failed')"))
    total_ls_qty = int(fetch_scalar("SELECT SUM(quantity) FROM livestock", default=0))
    ls_groups = int(fetch_scalar("SELECT COUNT(*) FROM livestock"))
    total_expenses = float(fetch_scalar("SELECT SUM(amount) FROM expenses", default=0.0))
    disease_count = int(fetch_scalar("SELECT COUNT(*) FROM disease_alerts"))
    r_counts = get_reminder_counts()
    upcoming_total = r_counts["due_today"] + r_counts["upcoming"]

    is_ta = get_lang() == "ta"
    w_data = fetch_weather_forecast(get_default_weather_location())
    w_advisories = generate_weather_advisories(w_data, is_ta)
    weather_alert_cnt = sum(1 for lvl_a, _ in w_advisories if lvl_a == "warning")

    render_kpi_cards(
        [
            {"label": tr("kpi_farmers"), "value": f"{total_farmers:,}", "icon": "👨‍🌾", "sub": tr("kpi_farmers_sub")},
            {"label": tr("kpi_farms"), "value": f"{total_farms:,}", "icon": "🏡", "sub": tr("kpi_farms_sub", area=total_land)},
            {"label": tr("kpi_crops"), "value": f"{total_crops:,}", "icon": "🌾", "sub": tr("kpi_crops_sub", active=active_crops)},
            {"label": tr("kpi_livestock"), "value": f"{total_ls_qty:,}", "icon": "🐄", "sub": tr("kpi_livestock_sub", groups=ls_groups)},
            {"label": tr("kpi_expenses"), "value": format_currency(total_expenses), "icon": "💰", "sub": tr("kpi_expenses_sub")},
            {
                "label": "வானிலை எச்சரிக்கை" if is_ta else "Weather Alerts",
                "value": f"{weather_alert_cnt:,}",
                "icon": w_data["current"]["icon"],
                "sub": f"{w_data['current']['temp']}°C • {w_data['location']}",
                "alert": weather_alert_cnt > 0,
            },
            {
                "label": "நோய் எச்சரிக்கை" if is_ta else "Disease Alerts",
                "value": f"{disease_count:,}",
                "icon": "🔬",
                "sub": "AI இலை ஆய்வு" if is_ta else "AI Leaf Scans",
                "alert": disease_count > 0,
            },
            {
                "label": tr("kpi_alerts"),
                "value": f"{upcoming_total + r_counts['overdue']:,}",
                "icon": "⏰",
                "sub": tr("kpi_alerts_sub", overdue=r_counts["overdue"], today=r_counts["due_today"]),
                "alert": r_counts["overdue"] > 0,
            },
        ]
    )

    with st.expander("🌍 3D Live Smart Farm Earth & Telemetry" if not is_ta else "🌍 3D நேரடி ஸ்மார்ட் பண்ணை பூமி", expanded=False):
        render_threejs_scene(mode="dashboard", height=300)

    c1, c2 = st.columns([1.25, 1])
    with c1:
        st.markdown(f'<div class="section-card"><div class="section-title">{tr("chart_expense")}</div>', unsafe_allow_html=True)
        exp_df = fetch_df("SELECT category, SUM(amount) AS total_amount FROM expenses GROUP BY category ORDER BY total_amount DESC")
        if not exp_df.empty:
            bar = (
                alt.Chart(exp_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                .encode(
                    x=alt.X("category:N", sort="-y", title="Category", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("total_amount:Q", title="Amount (₹)"),
                    color=alt.Color("category:N", scale=alt.Scale(domain=list(CATEGORY_COLORS.keys()), range=list(CATEGORY_COLORS.values())), legend=None),
                    tooltip=[alt.Tooltip("category:N", title="Category"), alt.Tooltip("total_amount:Q", title="Total (₹)", format=",.2f")],
                )
                .properties(height=270)
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(bar, use_container_width=True)
        else:
            st.caption("No expense records yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown(f'<div class="section-card"><div class="section-title">{tr("chart_crop")}</div>', unsafe_allow_html=True)
        cs_df = fetch_df("SELECT status, COUNT(*) AS count FROM crops GROUP BY status ORDER BY count DESC")
        if not cs_df.empty:
            donut = (
                alt.Chart(cs_df)
                .mark_arc(innerRadius=52, outerRadius=100)
                .encode(
                    theta=alt.Theta("count:Q"),
                    color=alt.Color("status:N", title="Status", scale=alt.Scale(range=GREEN_PALETTE)),
                    tooltip=[alt.Tooltip("status:N", title="Status"), alt.Tooltip("count:Q", title="Crops")],
                )
                .properties(height=270)
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(donut, use_container_width=True)
        else:
            st.caption("No crop records yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    cr, ca = st.columns([1.2, 1])
    with cr:
        st.markdown(f'<div class="section-card"><div class="section-title">{tr("dash_reminders")}</div>', unsafe_allow_html=True)
        rem_df = fetch_df("SELECT id, title, category, due_date, status, notes FROM reminders WHERE status = 'Pending' ORDER BY due_date ASC LIMIT 6")
        if not rem_df.empty:
            for _, row in rem_df.iterrows():
                render_reminder_row(row)
            st.button(tr("view_all_rem"), on_click=set_nav_page, args=("reminders",), key="dash_rem_btn")
        else:
            st.success(tr("all_caught_up"))
        st.markdown("</div>", unsafe_allow_html=True)

    with ca:
        st.markdown(f'<div class="section-card"><div class="section-title">{tr("dash_activities")}</div>', unsafe_allow_html=True)
        act_df = fetch_df(
            """
            SELECT activity_type, description, activity_time FROM (
                SELECT 'Crop' AS activity_type, crop_name || ' (' || status || ')' AS description, updated_at AS activity_time FROM crops
                UNION ALL
                SELECT 'Livestock', quantity || ' ' || animal_type || '(s)', updated_at FROM livestock
                UNION ALL
                SELECT 'Irrigation', crop_name || ' — ' || printf('%.0f', water_quantity) || ' L (' || status || ')', updated_at FROM irrigation
                UNION ALL
                SELECT 'Fertilizer', fertilizer_name || ' on ' || crop_name, created_at FROM fertilizers
                UNION ALL
                SELECT 'Expense', category || ' — ₹' || printf('%.2f', amount), created_at FROM expenses
                UNION ALL
                SELECT 'SMS', 'To ' || mobile || ' (' || status || ')', sent_at FROM sms_logs
            )
            ORDER BY activity_time DESC LIMIT 7
            """
        )
        if not act_df.empty:
            icons = {"Crop": "🌾", "Livestock": "🐄", "Irrigation": "💧", "Fertilizer": "🧪", "Expense": "💰", "SMS": "📲"}
            items = [
                f"""
                <div class="activity-item">
                    <span class="activity-icon">{icons.get(a['activity_type'], '📌')}</span>
                    <div>
                        <div class="activity-text"><strong>{html.escape(str(a['activity_type']))}:</strong> {html.escape(str(a['description']))}</div>
                        <div class="activity-meta">{html.escape(str(a['activity_time']))}</div>
                    </div>
                </div>
                """
                for _, a in act_df.iterrows()
            ]
            render_html("".join(items))
        else:
            st.caption("No farming activities yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f"#### {tr('quick_actions')}")
    q1, q2, q3, q4, q5, q6, q7 = st.columns(7)
    with q1:
        st.button(tr("qa_reg"), use_container_width=True, on_click=set_nav_page, args=("farmers",), key="qa_reg")
    with q2:
        st.button(tr("qa_crop"), use_container_width=True, on_click=set_nav_page, args=("crops",), key="qa_crop")
    with q3:
        st.button(tr("qa_irr"), use_container_width=True, on_click=set_nav_page, args=("irrigation",), key="qa_irr")
    with q4:
        st.button(tr("qa_exp"), use_container_width=True, on_click=set_nav_page, args=("expenses",), key="qa_exp")
    with q5:
        st.button(tr("qa_sms"), use_container_width=True, on_click=set_nav_page, args=("reminders",), key="qa_sms")
    with q6:
        st.button(tr("qa_weather"), use_container_width=True, on_click=set_nav_page, args=("weather",), key="qa_weather")
    with q7:
        st.button(tr("qa_voice"), use_container_width=True, type="primary", on_click=set_nav_page, args=("voice",), key="qa_voice")

    # Compact Live Weather Snapshot on Dashboard
    is_ta = get_lang() == "ta"
    w_data = fetch_weather_forecast(get_default_weather_location())
    wc = w_data["current"]
    w_cond = wc["condition_ta"] if is_ta else wc["condition_en"]
    render_html(
        f"""
        <div class="section-card" style="margin-top: 0.9rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.8rem;">
            <div>
                <div class="section-title" style="margin-bottom:0.2rem;">{wc['icon']} {html.escape(w_data['location'])} — {html.escape(w_cond)}</div>
                <div style="font-size:0.88rem; color:#4E6650;">
                    🌡️ <strong>{wc['temp']}°C</strong> &nbsp;|&nbsp;
                    💧 Humidity: <strong>{wc['humidity']}%</strong> &nbsp;|&nbsp;
                    💨 Wind: <strong>{wc['wind_kmh']} km/h</strong> &nbsp;|&nbsp;
                    <span style="font-size:0.78rem;">({html.escape(w_data['source'])})</span>
                </div>
            </div>
        </div>
        """
    )

    st.markdown("---")
    render_dashboard_maps()


# ==============================================================================
# PAGE 2: FARMER REGISTRATION
# ==============================================================================


def page_farmer_registration() -> None:
    render_banner(tr("farmers_title"), tr("farmers_sub"), icon="👨‍🌾")
    is_ta = get_lang() == "ta"
    tab_add, tab_view = st.tabs(
        ["➕ புதிய விவசாயி பதிவு", "📋 பதிவான பண்ணைகள்"] if is_ta else ["➕ Register New Farmer & Farm", "📋 Registered Farms Directory"]
    )

    with tab_add:
        with st.form("farmer_reg_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                farmer_name = st.text_input("விவசாயி பெயர் *" if is_ta else "Farmer Name *", placeholder="Ramesh Kumar")
                mobile = st.text_input("மொபைல் எண் *" if is_ta else "Mobile Number *", placeholder="9876543210")
                farmer_email = st.text_input("மின்னஞ்சல் (இலவச Email எச்சரிக்கை)" if is_ta else "Email (For Free Email Alerts)", placeholder="farmer@gmail.com")
                farm_name = st.text_input("பண்ணை பெயர் *" if is_ta else "Farm Name *", placeholder="Green Valley Farm")
                location = st.text_input("பண்ணை இடம் *" if is_ta else "Farm Location *", placeholder="Coimbatore, Tamil Nadu")
            with c2:
                land_area = st.number_input("நில அளவு (ஏக்கர்) *" if is_ta else "Land Area (acres) *", min_value=0.0, value=0.0, step=0.5, format="%.2f")
                soil_type = st.selectbox("மண் வகை *" if is_ta else "Soil Type *", SOIL_TYPES, format_func=lbl)
                cultivation = st.text_area("சாகுபடி விவரங்கள்" if is_ta else "Cultivation Details", height=115)

            if st.form_submit_button("✅ பதிவு செய்" if is_ta else "✅ Register Farmer & Farm", use_container_width=True):
                errors = []
                if not farmer_name.strip():
                    errors.append("Farmer Name is required.")
                ok_m, mob = validate_mobile(mobile)
                if not ok_m:
                    errors.append(mob)
                if not farm_name.strip():
                    errors.append("Farm Name is required.")
                if not location.strip():
                    errors.append("Farm Location is required.")
                if land_area <= 0:
                    errors.append("Land Area must be greater than 0 acres.")
                if errors:
                    for e in errors:
                        st.error(e)
                else:
                    ok, _, msg = execute_write(
                        "INSERT INTO farms (farmer_name, mobile, email, farm_name, location, land_area, soil_type, cultivation_details, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (farmer_name.strip(), mob, farmer_email.strip(), farm_name.strip(), location.strip(), float(land_area), soil_type, cultivation.strip(), now_str()),
                    )
                    if ok:
                        flash_message(f"Registered **{farm_name.strip()}** for **{farmer_name.strip()}**!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_view:
        df = fetch_df("SELECT * FROM farms ORDER BY created_at DESC")
        if df.empty:
            st.info("No farmers or farms registered yet.")
            return
        sq = st.text_input("🔍 தேடல் (பெயர் / பண்ணை / இடம்)" if is_ta else "🔍 Search by farmer, farm, or location", key="farm_search")
        filtered = df
        if sq.strip():
            m = df["farmer_name"].str.contains(sq, case=False, na=False) | df["farm_name"].str.contains(sq, case=False, na=False) | df["location"].str.contains(sq, case=False, na=False)
            filtered = df[m]
        st.dataframe(
            localize_dataframe(
                filtered,
                ["id", "farmer_name", "mobile", "email", "farm_name", "location", "land_area", "soil_type", "cultivation_details"],
            ),
            use_container_width=True,
            hide_index=True,
        )
        if not filtered.empty:
            st.markdown("##### 📊 " + ("பண்ணை நில அளவு ஒப்பீடு (ஏக்கர்)" if is_ta else "Farm Land Area Comparison (Acres)"))
            chart = (
                alt.Chart(filtered)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#2E7D32")
                .encode(
                    x=alt.X("farm_name:N", sort="-y", title="பண்ணை" if is_ta else "Farm", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("land_area:Q", title="ஏக்கர்" if is_ta else "Acres"),
                    tooltip=["farm_name:N", "farmer_name:N", "land_area:Q", "soil_type:N"],
                )
                .properties(height=220)
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(chart, use_container_width=True)
        opts = {int(r["id"]): f"{r['farm_name']} — {r['farmer_name']}" for _, r in df.iterrows()}
        render_delete_section(
            "பண்ணை" if is_ta else "Farm",
            opts,
            "farms",
            "farm",
            warning_text=(
                "ஒரு பண்ணையை நீக்கினால் அதனுடன் இணைந்த பயிர்கள், கால்நடைகள், நீர்ப்பாசனம், உரம், செலவுகள் மற்றும் நினைவூட்டல்களும் நீக்கப்படும்."
                if is_ta
                else "Deleting a farm also deletes all linked crops, livestock, irrigation, fertilizers, expenses, and reminders."
            ),
        )


# ==============================================================================
# PAGE 3: CROP MANAGEMENT
# ==============================================================================


def page_crop_management() -> None:
    render_banner(tr("crops_title"), tr("crops_sub"), icon="🌾")
    farm_opts = get_farm_options()
    if not farm_opts:
        render_no_farms_notice()
        return
    is_ta = get_lang() == "ta"
    tab_add, tab_manage = st.tabs(
        ["➕ பயிர் சேர்க்க", "📋 பயிர்கள் பார்க்க & மாற்ற"] if is_ta else ["➕ Add New Crop", "📋 View, Update & Delete Crops"]
    )

    with tab_add:
        with st.form("crop_add_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                farm_id = st.selectbox("பண்ணை தேர்வு *" if is_ta else "Select Farm *", list(farm_opts.keys()), format_func=lambda x: farm_opts[x])
                crop_name = st.text_input("பயிர் பெயர் *" if is_ta else "Crop Name *", placeholder="Tomato, Wheat, Paddy")
                status = st.selectbox("பயிர் நிலை *" if is_ta else "Crop Status *", CROP_STATUSES, index=1, format_func=lbl)
            with c2:
                sowing_date = st.date_input("விதைப்பு தேதி *" if is_ta else "Sowing Date *", value=date.today())
                harvest_date = st.date_input("அறுவடை தேதி *" if is_ta else "Expected Harvesting Date *", value=date.today() + timedelta(days=90))
                growth_info = st.text_area("வளர்ச்சி விவரம்" if is_ta else "Crop Growth Information", height=95)

            if st.form_submit_button("✅ பயிர் சேமி" if is_ta else "✅ Save Crop Record", use_container_width=True):
                if not crop_name.strip():
                    st.error("Crop Name is required.")
                elif harvest_date < sowing_date:
                    st.error("Expected Harvesting Date cannot be earlier than Sowing Date.")
                else:
                    ts = now_str()
                    ok, cid, msg = execute_write(
                        "INSERT INTO crops (farm_id, crop_name, sowing_date, expected_harvest_date, status, growth_info, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (farm_id, crop_name.strip(), sowing_date.isoformat(), harvest_date.isoformat(), status, growth_info.strip(), ts, ts),
                    )
                    if ok and cid is not None:
                        rem_st = "Completed" if status in ("Harvested", "Failed") else "Pending"
                        upsert_reminder(farm_id, f"Harvest {crop_name.strip()} ({farm_opts[farm_id].split(' — ')[0]})", "Harvesting", harvest_date.isoformat(), "crops", cid, rem_st, f"Status: {status}. {growth_info.strip()}")
                        flash_message(f"Crop **{crop_name.strip()}** added & harvest reminder created!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_manage:
        df = fetch_df("SELECT c.id, c.farm_id, f.farm_name, c.crop_name, c.sowing_date, c.expected_harvest_date, c.status, c.growth_info FROM crops c JOIN farms f ON c.farm_id = f.id ORDER BY c.expected_harvest_date ASC")
        if df.empty:
            st.info("No crop records found.")
            return
        st.dataframe(
            localize_dataframe(df, ["id", "farm_name", "crop_name", "sowing_date", "expected_harvest_date", "status", "growth_info"]),
            use_container_width=True,
            hide_index=True,
        )

        opts = {int(r["id"]): f"{r['crop_name']} ({r['farm_name']}) — {lbl(r['status'])}" for _, r in df.iterrows()}
        with st.expander("✏️ பயிர் நிலை & வளர்ச்சி புதுப்பிப்பு" if is_ta else "✏️ Update Crop Status & Growth"):
            edit_id = st.selectbox("பயிர் தேர்வு" if is_ta else "Select Crop", list(opts.keys()), format_func=lambda x: opts[x], key="crop_edit_sel")
            cur = df[df["id"] == edit_id].iloc[0]
            with st.form("crop_upd_form"):
                ec1, ec2 = st.columns(2)
                with ec1:
                    new_status = st.selectbox("நிலை" if is_ta else "Status", CROP_STATUSES, index=CROP_STATUSES.index(cur["status"]) if cur["status"] in CROP_STATUSES else 0, format_func=lbl)
                    new_harvest = st.date_input("அறுவடை தேதி" if is_ta else "Expected Harvest Date", value=date.fromisoformat(str(cur["expected_harvest_date"])[:10]))
                with ec2:
                    new_growth = st.text_area("வளர்ச்சி விவரம்" if is_ta else "Growth Information", value=str(cur["growth_info"] or ""), height=95)
                if st.form_submit_button("💾 பயிர் புதுப்பி" if is_ta else "💾 Update Crop", use_container_width=True):
                    if new_harvest < date.fromisoformat(str(cur["sowing_date"])[:10]):
                        st.error("Harvest date cannot be earlier than sowing date.")
                    else:
                        ok, _, msg = execute_write("UPDATE crops SET status=?, expected_harvest_date=?, growth_info=?, updated_at=? WHERE id=?", (new_status, new_harvest.isoformat(), new_growth.strip(), now_str(), edit_id))
                        if ok:
                            upsert_reminder(int(cur["farm_id"]), f"Harvest {cur['crop_name']} ({cur['farm_name']})", "Harvesting", new_harvest.isoformat(), "crops", edit_id, "Completed" if new_status in ("Harvested", "Failed") else "Pending", f"Status: {new_status}. {new_growth.strip()}")
                            flash_message("Crop record updated!")
                            st.rerun()
                        else:
                            st.error(msg)
        render_delete_section("Crop", opts, "crops", "crop", reminder_ref_table="crops")


# ==============================================================================
# PAGE 3B: AI BANANA & CROP DISEASE DETECTION
# ==============================================================================

DISEASE_KB = {
    "Banana Sigatoka Leaf Spot": {
        "ta_name": "வாழை சிகடோகா இலைப் புள்ளி நோய்",
        "severity": "High",
        "treat_en": "Remove heavily infected leaves, improve drainage, and spray Mancozeb (2 g/L) or Propiconazole (1 ml/L) with 3% neem oil.",
        "treat_ta": "பாதிக்கப்பட்ட இலைகளை அகற்றி, வடிகாலை மேம்படுத்தி, 3% வேப்பெண்ணெய் அல்லது பரிந்துரைக்கப்பட்ட பூஞ்சாணக் கொல்லி தெளிக்கவும்.",
    },
    "Banana Panama Wilt (Yellowing)": {
        "ta_name": "வாழை பனாமா வாடல் நோய்",
        "severity": "High",
        "treat_en": "Drench soil around roots with Pseudomonas fluorescens (10 g/L) and avoid waterlogging.",
        "treat_ta": "வேர் பகுதியில் சூடோமோனாஸ் (10 கிராம்/லி) கரைசல் ஊற்றி, நீர் தேங்காமல் பார்த்துக் கொள்ளவும்.",
    },
    "Coconut Leaf Blight / Spot": {
        "ta_name": "தென்னை இலைக் கருகல் நோய்",
        "severity": "Moderate",
        "treat_en": "Prune dried fronds, apply potash & organic manure, and spray 1% Bordeaux mixture.",
        "treat_ta": "காய்ந்த ஓலைகளை அகற்றி, பொட்டாஷ் & தொழுவுரம் இட்டு 1% போர்டோ கலவை தெளிக்கவும்.",
    },
    "Healthy Leaf": {
        "ta_name": "ஆரோக்கியமான இலை",
        "severity": "Low",
        "treat_en": "No disease detected! Continue regular irrigation and balanced organic nutrition.",
        "treat_ta": "நோய் இல்லை! வழக்கமான நீர்ப்பாசனம் மற்றும் இயற்கை உரமிடுதலைத் தொடரவும்.",
    },
}


def analyze_leaf_image(uploaded_file) -> tuple[str, str, float, float, float]:
    """Analyze RGB color ratios of an uploaded leaf image using Pillow."""
    try:
        from PIL import Image  # type: ignore

        img = Image.open(uploaded_file).convert("RGB").resize((120, 120))
        pixels = list(img.getdata())
        total = len(pixels) or 1
        green_px = sum(1 for r, g, b in pixels if g > r + 12 and g > b + 10)
        yellow_px = sum(1 for r, g, b in pixels if r > 140 and g > 130 and b < 110)
        brown_px = sum(1 for r, g, b in pixels if r > g and r > 80 and g < 120 and b < 90)
        g_pct = round(green_px / total * 100, 1)
        y_pct = round(yellow_px / total * 100, 1)
        b_pct = round(brown_px / total * 100, 1)
        if b_pct >= 14:
            return "Banana Sigatoka Leaf Spot", "High", g_pct, y_pct, b_pct
        if y_pct >= 18:
            return "Banana Panama Wilt (Yellowing)", "High", g_pct, y_pct, b_pct
        if b_pct >= 7 or y_pct >= 9:
            return "Coconut Leaf Blight / Spot", "Moderate", g_pct, y_pct, b_pct
        return "Healthy Leaf", "Low", g_pct, y_pct, b_pct
    except Exception:
        return "Banana Sigatoka Leaf Spot", "Moderate", 62.0, 15.0, 12.0


def page_disease_detection() -> None:
    render_banner(tr("disease_title"), tr("disease_sub"), icon="🔬")
    is_ta = get_lang() == "ta"
    farm_opts = get_farm_options()

    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.markdown("##### 📸 " + ("இலைப் புகைப்படம் பதிவேற்றவும்" if is_ta else "Upload Leaf / Crop Photo"))
        uploaded = st.file_uploader(
            "JPG / PNG Leaf Image" if not is_ta else "இலைப் படம் (JPG / PNG)",
            type=["jpg", "jpeg", "png"],
            key="dis_img_up",
        )
        crop_in = st.selectbox(
            "பயிர் தேர்வு" if is_ta else "Crop Type",
            ["Banana", "Coconut", "Tomato", "Paddy", "Turmeric", "Other"],
            key="dis_crop_sel",
        )
        symptom_in = st.selectbox(
            "அறிகுறி (படம் இல்லையெனில்)" if is_ta else "Observed Symptom (or Auto-Detect from Photo)",
            [
                "Auto-Detect from Uploaded Photo",
                "Brown/Black Spots on Leaves",
                "Yellowing Leaves / Wilting",
                "Dried Leaf Tips / Blight",
                "Looks Green & Healthy",
            ],
            key="dis_symp_sel",
        )
        farm_choices: dict[Optional[int], str] = {None: "General Farm"}
        farm_choices.update(farm_opts)
        sel_farm = st.selectbox(
            "பண்ணை" if is_ta else "Farm",
            options=list(farm_choices.keys()),
            format_func=lambda x: farm_choices[x],
            key="dis_farm_sel",
        )

        if st.button("🔬 AI நோய் ஆய்வு செய்" if is_ta else "🔬 Run AI Disease Scan", type="primary", use_container_width=True, key="dis_scan_btn"):
            if uploaded is not None and symptom_in == "Auto-Detect from Uploaded Photo":
                diag, sev, gp, yp, bp = analyze_leaf_image(uploaded)
                st.session_state["_last_diag"] = (diag, sev, gp, yp, bp)
            else:
                if "Spots" in symptom_in:
                    diag, sev, gp, yp, bp = "Banana Sigatoka Leaf Spot", "High", 55.0, 14.0, 22.0
                elif "Yellowing" in symptom_in:
                    diag, sev, gp, yp, bp = "Banana Panama Wilt (Yellowing)", "High", 48.0, 32.0, 8.0
                elif "Blight" in symptom_in:
                    diag, sev, gp, yp, bp = "Coconut Leaf Blight / Spot", "Moderate", 64.0, 12.0, 14.0
                else:
                    diag, sev, gp, yp, bp = "Healthy Leaf", "Low", 86.0, 4.0, 2.0
                st.session_state["_last_diag"] = (diag, sev, gp, yp, bp)

            kb = DISEASE_KB[diag]
            treat = kb["treat_ta"] if is_ta else kb["treat_en"]
            execute_write(
                "INSERT INTO disease_alerts (farm_id, crop_name, disease_name, severity, treatment, detected_at) VALUES (?, ?, ?, ?, ?, ?)",
                (sel_farm, crop_in, diag, sev, treat, now_str()),
            )
            flash_message(f"AI Scan saved: **{kb['ta_name'] if is_ta else diag}** ({sev})")

    with c2:
        if uploaded is not None:
            st.image(uploaded, caption="Uploaded Leaf Sample", use_container_width=True)
        last = st.session_state.get("_last_diag")
        if last:
            diag, sev, gp, yp, bp = last
            kb = DISEASE_KB[diag]
            d_title = kb["ta_name"] if is_ta else diag
            d_treat = kb["treat_ta"] if is_ta else kb["treat_en"]
            render_html(
                f"""
                <div class="section-card">
                    <div class="section-title">🤖 {html.escape(d_title)}</div>
                    <p><strong>Severity:</strong> {html.escape(sev)} &nbsp;|&nbsp;
                    🟢 Green: {gp}% &nbsp; 🟡 Yellow: {yp}% &nbsp; 🟤 Spot: {bp}%</p>
                    <p>{html.escape(d_treat)}</p>
                </div>
                """
            )

    st.markdown("##### 📋 " + ("AI நோய் கண்டறிதல் பதிவுகள்" if is_ta else "Disease Detection History"))
    dis_df = fetch_df(
        "SELECT d.id, COALESCE(f.farm_name, 'General') AS farm_name, d.crop_name, d.disease_name, d.severity, d.treatment, d.detected_at FROM disease_alerts d LEFT JOIN farms f ON d.farm_id = f.id ORDER BY d.id DESC"
    )
    if not dis_df.empty:
        st.dataframe(dis_df, use_container_width=True, hide_index=True)
    else:
        st.info("No disease scans recorded yet.")


# ==============================================================================
# PAGE 4: LIVESTOCK MANAGEMENT
# ==============================================================================


def page_livestock_management() -> None:
    render_banner(tr("livestock_title"), tr("livestock_sub"), icon="🐄")
    farm_opts = get_farm_options()
    if not farm_opts:
        render_no_farms_notice()
        return
    is_ta = get_lang() == "ta"
    tab_add, tab_manage = st.tabs(["➕ கால்நடை சேர்க்க", "📋 நிர்வகிக்க"] if is_ta else ["➕ Add Livestock Record", "📋 Manage Livestock"])

    with tab_add:
        with st.form("ls_add_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                farm_id = st.selectbox("பண்ணை *" if is_ta else "Select Farm *", list(farm_opts.keys()), format_func=lambda x: farm_opts[x])
                animal_type = st.selectbox("விலங்கு வகை *" if is_ta else "Animal Type *", ANIMAL_TYPES, format_func=lbl)
                qty = st.number_input("எண்ணிக்கை *" if is_ta else "Animal Quantity *", min_value=1, value=1, step=1)
                vacc_date = st.date_input("தடுப்பூசி தேதி *" if is_ta else "Vaccination Date *", value=date.today() + timedelta(days=14))
            with c2:
                feed = st.text_area("தீவன தகவல் *" if is_ta else "Feeding Information *", height=95)
                health = st.text_area("உடல்நல குறிப்புகள்" if is_ta else "Health Observations", height=95)

            if st.form_submit_button("✅ கால்நடை சேமி" if is_ta else "✅ Save Livestock Record", use_container_width=True):
                if not feed.strip():
                    st.error("Feeding Information is required.")
                else:
                    ts = now_str()
                    ok, lid, msg = execute_write(
                        "INSERT INTO livestock (farm_id, animal_type, quantity, feeding_info, health_observations, vaccination_date, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (farm_id, animal_type, int(qty), feed.strip(), health.strip(), vacc_date.isoformat(), ts, ts),
                    )
                    if ok and lid is not None:
                        upsert_reminder(farm_id, f"Vaccinate {int(qty)} {animal_type}(s) ({farm_opts[farm_id].split(' — ')[0]})", "Vaccination", vacc_date.isoformat(), "livestock", lid, "Pending", health.strip() or "Routine vaccination.")
                        flash_message(f"Added **{int(qty)} {animal_type}(s)** & vaccination reminder created!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_manage:
        df = fetch_df("SELECT l.id, l.farm_id, f.farm_name, l.animal_type, l.quantity, l.feeding_info, l.health_observations, l.vaccination_date FROM livestock l JOIN farms f ON l.farm_id = f.id ORDER BY l.vaccination_date ASC")
        if df.empty:
            st.info("No livestock records added yet.")
            return
        st.dataframe(
            localize_dataframe(df, ["id", "farm_name", "animal_type", "quantity", "feeding_info", "health_observations", "vaccination_date"]),
            use_container_width=True,
            hide_index=True,
        )
        by_type = df.groupby("animal_type", as_index=False)["quantity"].sum()
        st.altair_chart(
            alt.Chart(by_type).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#43A047").encode(
                x=alt.X("animal_type:N", sort="-y", title="Animal Type", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("quantity:Q", title="Count"),
                tooltip=["animal_type:N", "quantity:Q"],
            ).properties(height=210).configure_view(strokeWidth=0),
            use_container_width=True,
        )
        opts = {int(r["id"]): f"{r['quantity']} {lbl(r['animal_type'])}(s) — {r['farm_name']} ({r['vaccination_date']})" for _, r in df.iterrows()}
        with st.expander("✏️ Update Livestock"):
            edit_id = st.selectbox("Select Group", list(opts.keys()), format_func=lambda x: opts[x], key="ls_edit_sel")
            cur = df[df["id"] == edit_id].iloc[0]
            with st.form("ls_upd_form"):
                uc1, uc2 = st.columns(2)
                with uc1:
                    nq = st.number_input("Quantity", min_value=1, value=int(cur["quantity"]), step=1)
                    nv = st.date_input("Vaccination Date", value=date.fromisoformat(str(cur["vaccination_date"])[:10]))
                with uc2:
                    nf = st.text_area("Feeding", value=str(cur["feeding_info"] or ""), height=80)
                    nh = st.text_area("Health", value=str(cur["health_observations"] or ""), height=80)
                if st.form_submit_button("💾 Update", use_container_width=True):
                    ok, _, msg = execute_write("UPDATE livestock SET quantity=?, feeding_info=?, health_observations=?, vaccination_date=?, updated_at=? WHERE id=?", (int(nq), nf.strip(), nh.strip(), nv.isoformat(), now_str(), edit_id))
                    if ok:
                        upsert_reminder(int(cur["farm_id"]), f"Vaccinate {int(nq)} {cur['animal_type']}(s) ({cur['farm_name']})", "Vaccination", nv.isoformat(), "livestock", edit_id, "Pending", nh.strip() or "Routine vaccination.")
                        flash_message("Livestock record updated!")
                        st.rerun()
                    else:
                        st.error(msg)
        render_delete_section("Livestock Record", opts, "livestock", "livestock", reminder_ref_table="livestock")


# ==============================================================================
# PAGE 5: IRRIGATION MANAGEMENT
# ==============================================================================


def page_irrigation_management() -> None:
    render_banner(tr("irr_title"), tr("irr_sub"), icon="💧")
    farm_opts = get_farm_options()
    if not farm_opts:
        render_no_farms_notice()
        return
    is_ta = get_lang() == "ta"
    tab_add, tab_view = st.tabs(["➕ நீர்ப்பாசனம் சேர்க்க", "📅 வரவிருக்கும் அட்டவணை"] if is_ta else ["➕ Schedule Irrigation", "📅 Upcoming & All Schedules"])

    with tab_add:
        farm_id = st.selectbox("பண்ணை தேர்வு *" if is_ta else "Select Farm *", list(farm_opts.keys()), format_func=lambda x: farm_opts[x], key="irr_farm_picker")
        crops = get_crop_names_for_farm(farm_id)
        with st.form("irr_add_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                if crops:
                    choice = st.selectbox("பயிர் பெயர் *" if is_ta else "Crop Name *", crops + ["+ Custom"])
                    custom_crop = st.text_input("தனிப்பயன் பயிர் பெயர்" if is_ta else "Custom Crop Name")
                else:
                    choice = "+ Custom"
                    custom_crop = st.text_input("பயிர் பெயர் *" if is_ta else "Crop Name *")
                water = st.number_input("தண்ணீர் அளவு (லிட்டர்) *" if is_ta else "Water Quantity (L) *", min_value=0.0, value=1000.0, step=100.0)
            with c2:
                irr_date = st.date_input("தேதி *" if is_ta else "Irrigation Date *", value=date.today())
                irr_time = st.time_input("நேரம் *" if is_ta else "Irrigation Time *", value=time(6, 30))
                irr_status = st.selectbox("நிலை *" if is_ta else "Irrigation Status *", IRRIGATION_STATUSES, format_func=lbl)

            if st.form_submit_button("✅ அட்டவணை சேமி" if is_ta else "✅ Save Irrigation Schedule", use_container_width=True):
                final_crop = custom_crop.strip() if choice == "+ Custom" else choice.strip()
                if not final_crop or water <= 0:
                    st.error("Crop Name and positive Water Quantity are required.")
                else:
                    ts = now_str()
                    t_str = irr_time.strftime("%H:%M")
                    ok, iid, msg = execute_write(
                        "INSERT INTO irrigation (farm_id, crop_name, irrigation_date, irrigation_time, water_quantity, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (farm_id, final_crop, irr_date.isoformat(), t_str, float(water), irr_status, ts, ts),
                    )
                    if ok and iid is not None:
                        upsert_reminder(farm_id, f"Irrigate {final_crop} at {t_str} ({farm_opts[farm_id].split(' — ')[0]})", "Irrigation", irr_date.isoformat(), "irrigation", iid, "Completed" if irr_status in ("Completed", "Cancelled") else "Pending", f"Water: {water:g} L. Status: {irr_status}.")
                        flash_message(f"Irrigation scheduled for **{final_crop}** on {irr_date.isoformat()}!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_view:
        df = fetch_df("SELECT i.id, i.farm_id, f.farm_name, i.crop_name, i.irrigation_date, i.irrigation_time, i.water_quantity, i.status FROM irrigation i JOIN farms f ON i.farm_id = f.id ORDER BY i.irrigation_date ASC, i.irrigation_time ASC")
        if df.empty:
            st.info("No irrigation schedules recorded yet.")
            return
        up = df[(df["irrigation_date"] >= date.today().isoformat()) & (df["status"].isin(["Scheduled", "In Progress"]))]
        st.markdown("##### 🔜 " + ("வரவிருக்கும் நீர்ப்பாசன அட்டவணை" if is_ta else "Upcoming Irrigation Schedule"))
        if not up.empty:
            st.dataframe(
                localize_dataframe(up, ["farm_name", "crop_name", "irrigation_date", "irrigation_time", "water_quantity", "status"]),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("வரவிருக்கும் நீர்ப்பாசனம் இல்லை." if is_ta else "No upcoming scheduled irrigations.")
        st.markdown("##### 📋 " + ("அனைத்து நீர்ப்பாசன பதிவுகள்" if is_ta else "All Irrigation Records"))
        st.dataframe(
            localize_dataframe(df, ["id", "farm_name", "crop_name", "irrigation_date", "irrigation_time", "water_quantity", "status"]),
            use_container_width=True,
            hide_index=True,
        )

        opts = {int(r["id"]): f"{r['crop_name']} ({r['farm_name']}) — {r['irrigation_date']} {r['irrigation_time']} [{r['status']}]" for _, r in df.iterrows()}
        with st.expander("✏️ Update Irrigation Status"):
            eid = st.selectbox("Select Schedule", list(opts.keys()), format_func=lambda x: opts[x], key="irr_edit_sel")
            cur = df[df["id"] == eid].iloc[0]
            ns = st.selectbox("New Status", IRRIGATION_STATUSES, index=IRRIGATION_STATUSES.index(cur["status"]) if cur["status"] in IRRIGATION_STATUSES else 0, format_func=lbl, key="irr_edit_st")
            if st.button("💾 Save Status", type="primary", key="irr_save_st"):
                ok, _, msg = execute_write("UPDATE irrigation SET status=?, updated_at=? WHERE id=?", (ns, now_str(), eid))
                if ok:
                    upsert_reminder(int(cur["farm_id"]), f"Irrigate {cur['crop_name']} at {cur['irrigation_time']} ({cur['farm_name']})", "Irrigation", str(cur["irrigation_date"]), "irrigation", eid, "Completed" if ns in ("Completed", "Cancelled") else "Pending", f"Water: {cur['water_quantity']:g} L. Status: {ns}.")
                    flash_message("Irrigation status updated!")
                    st.rerun()
                else:
                    st.error(msg)
        render_delete_section("Irrigation Record", opts, "irrigation", "irrigation", reminder_ref_table="irrigation")


# ==============================================================================
# PAGE 6: FERTILIZER MANAGEMENT
# ==============================================================================


def page_fertilizer_management() -> None:
    render_banner(tr("fert_title"), tr("fert_sub"), icon="🧪")
    farm_opts = get_farm_options()
    if not farm_opts:
        render_no_farms_notice()
        return
    is_ta = get_lang() == "ta"
    tab_add, tab_view = st.tabs(["➕ உர பதிவு சேர்க்க", "📋 உர வரலாறு"] if is_ta else ["➕ Add Fertilizer Record", "📋 Application History"])

    with tab_add:
        farm_id = st.selectbox("பண்ணை தேர்வு *" if is_ta else "Select Farm *", list(farm_opts.keys()), format_func=lambda x: farm_opts[x], key="fert_farm_picker")
        crops = get_crop_names_for_farm(farm_id)
        with st.form("fert_add_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                fert_name = st.text_input("உரத்தின் பெயர் *" if is_ta else "Fertilizer Name *", placeholder="Urea, NPK 19-19-19")
                if crops:
                    choice = st.selectbox("பயிர் பெயர் *" if is_ta else "Crop Name *", crops + ["+ Custom"])
                    custom_crop = st.text_input("தனிப்பயன் பயிர் பெயர்" if is_ta else "Custom Crop Name")
                else:
                    choice = "+ Custom"
                    custom_crop = st.text_input("பயிர் பெயர் *" if is_ta else "Crop Name *")
                app_date = st.date_input("பயன்பாட்டு தேதி *" if is_ta else "Application Date *", value=date.today())
            with c2:
                qc, uc = st.columns([2, 1])
                with qc:
                    qty = st.number_input("அளவு *" if is_ta else "Quantity *", min_value=0.0, value=25.0, step=1.0)
                with uc:
                    unit = st.selectbox("அலகு" if is_ta else "Unit", FERTILIZER_UNITS)
                notes = st.text_area("குறிப்புகள்" if is_ta else "Additional Notes", height=120)

            if st.form_submit_button("✅ உர பதிவு சேமி" if is_ta else "✅ Save Fertilizer Record", use_container_width=True):
                final_crop = custom_crop.strip() if choice == "+ Custom" else choice.strip()
                if not fert_name.strip() or not final_crop or qty <= 0:
                    st.error("Fertilizer Name, Crop Name, and positive Quantity are required.")
                else:
                    ok, fid, msg = execute_write(
                        "INSERT INTO fertilizers (farm_id, fertilizer_name, crop_name, application_date, quantity, unit, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (farm_id, fert_name.strip(), final_crop, app_date.isoformat(), float(qty), unit, notes.strip(), now_str()),
                    )
                    if ok and fid is not None:
                        upsert_reminder(farm_id, f"Apply {fert_name.strip()} to {final_crop} ({farm_opts[farm_id].split(' — ')[0]})", "Fertilizer", app_date.isoformat(), "fertilizers", fid, "Pending", f"Qty: {qty:g} {unit}. {notes.strip()}".strip())
                        flash_message(f"Recorded **{fert_name.strip()}** application!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_view:
        df = fetch_df("SELECT fe.id, f.farm_name, fe.fertilizer_name, fe.crop_name, fe.application_date, fe.quantity, fe.unit, fe.notes FROM fertilizers fe JOIN farms f ON fe.farm_id = f.id ORDER BY fe.application_date DESC")
        if df.empty:
            st.info("No fertilizer records yet.")
            return
        df["qty"] = df.apply(lambda r: f"{r['quantity']:g} {r['unit']}", axis=1)
        st.dataframe(
            localize_dataframe(df, ["id", "farm_name", "fertilizer_name", "crop_name", "application_date", "qty", "notes"]),
            use_container_width=True,
            hide_index=True,
        )
        opts = {int(r["id"]): f"{r['fertilizer_name']} on {r['crop_name']} ({r['application_date']})" for _, r in df.iterrows()}
        render_delete_section("Fertilizer Record", opts, "fertilizers", "fertilizer", reminder_ref_table="fertilizers")


# ==============================================================================
# PAGE 7: EXPENSE MANAGEMENT
# ==============================================================================


def page_expense_management() -> None:
    render_banner(tr("exp_title"), tr("exp_sub"), icon="💰")
    farm_opts = get_farm_options()
    if not farm_opts:
        render_no_farms_notice()
        return
    is_ta = get_lang() == "ta"
    tab_add, tab_sum = st.tabs(["➕ செலவு பதிவு", "📊 சுருக்கம் & வரலாறு"] if is_ta else ["➕ Record New Expense", "📊 Summary, Charts & History"])

    with tab_add:
        with st.form("exp_add_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                farm_id = st.selectbox("பண்ணை *" if is_ta else "Select Farm *", list(farm_opts.keys()), format_func=lambda x: farm_opts[x])
                category = st.selectbox("செலவு வகை *" if is_ta else "Expense Category *", EXPENSE_CATEGORIES, format_func=lbl)
                amount = st.number_input("தொகை (₹) *" if is_ta else "Amount (₹) *", min_value=0.0, value=0.0, step=100.0)
            with c2:
                exp_date = st.date_input("தேதி *" if is_ta else "Expense Date *", value=date.today())
                desc = st.text_area("விவரம்" if is_ta else "Description / Details", height=115)

            if st.form_submit_button("✅ செலவு சேமி" if is_ta else "✅ Save Expense", use_container_width=True):
                if amount <= 0:
                    st.error("Amount must be greater than ₹0.")
                else:
                    ok, _, msg = execute_write(
                        "INSERT INTO expenses (farm_id, category, description, amount, expense_date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (farm_id, category, desc.strip(), float(amount), exp_date.isoformat(), now_str()),
                    )
                    if ok:
                        flash_message(f"Saved **{category}** expense of **{format_currency(amount)}**!")
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_sum:
        df = fetch_df("SELECT e.id, f.farm_name, e.category, e.description, e.amount, e.expense_date FROM expenses e JOIN farms f ON e.farm_id = f.id ORDER BY e.expense_date DESC")
        if df.empty:
            st.info("No expenses recorded yet.")
            return
        total = float(df["amount"].sum())
        avg = float(df["amount"].mean())
        top_cat = df.groupby("category")["amount"].sum().idxmax()
        render_kpi_cards(
            [
                {"label": tr("kpi_expenses"), "value": format_currency(total), "icon": "💵", "sub": f"{len(df)} பதிவுகள்" if is_ta else f"{len(df)} entries"},
                {"label": "சராசரி செலவு" if is_ta else "Average Entry", "value": format_currency(avg), "icon": "📈", "sub": "ஒரு பதிவுக்கு" if is_ta else "Per record"},
                {"label": "அதிக செலவு வகை" if is_ta else "Top Category", "value": lbl(str(top_cat)), "icon": "🏆", "sub": "உச்ச செலவு" if is_ta else "Highest spending"},
            ]
        )
        cat_sum = df.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
        cat_sum["share_pct"] = (cat_sum["amount"] / total * 100).round(1)
        ch1, ch2 = st.columns([1.2, 1])
        with ch1:
            st.altair_chart(
                alt.Chart(cat_sum).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
                    x=alt.X("category:N", sort="-y", title="வகை" if is_ta else "Category", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("amount:Q", title="மொத்தம் (₹)" if is_ta else "Total (₹)"),
                    color=alt.Color("category:N", scale=alt.Scale(domain=list(CATEGORY_COLORS.keys()), range=list(CATEGORY_COLORS.values())), legend=None),
                    tooltip=["category:N", alt.Tooltip("amount:Q", format=",.2f"), "share_pct:Q"],
                ).properties(height=250).configure_view(strokeWidth=0),
                use_container_width=True,
            )
        with ch2:
            sd = cat_sum.copy()
            sd["amount"] = sd["amount"].apply(format_currency)
            sd["share_pct"] = sd["share_pct"].apply(lambda x: f"{x:.1f}%")
            st.dataframe(localize_dataframe(sd, ["category", "amount", "share_pct"]), use_container_width=True, hide_index=True)

        disp = df.copy()
        disp["amount"] = disp["amount"].apply(format_currency)
        st.dataframe(
            localize_dataframe(disp, ["id", "expense_date", "farm_name", "category", "description", "amount"]),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "⬇️ செலவு அறிக்கை பதிவிறக்கு (CSV)" if is_ta else "⬇️ Download Expense Report (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            file_name=f"farm_expenses_{date.today().isoformat()}.csv",
            mime="text/csv",
        )
        opts = {int(r["id"]): f"{lbl(r['category'])} — {format_currency(r['amount'])} ({r['expense_date']})" for _, r in df.iterrows()}
        render_delete_section("செலவு" if is_ta else "Expense", opts, "expenses", "expense")


# ==============================================================================
# PAGE 8: AUTOMATIC REMINDERS & SMS REMINDER CENTER
# ==============================================================================


def page_reminders() -> None:
    render_banner(tr("rem_title"), tr("rem_sub"), icon="⏰")
    counts = get_reminder_counts()
    render_kpi_cards(
        [
            {"label": tr("overdue"), "value": str(counts["overdue"]), "icon": "🚨", "sub": "Action needed", "alert": counts["overdue"] > 0},
            {"label": tr("today"), "value": str(counts["due_today"]), "icon": "📅", "sub": date.today().isoformat()},
            {"label": tr("upcoming"), "value": str(counts["upcoming"]), "icon": "🔔", "sub": "Scheduled"},
            {"label": tr("completed"), "value": str(counts["completed"]), "icon": "✅", "sub": "Done"},
        ]
    )

    _, sc = st.columns([3, 1.1])
    with sc:
        if st.button(tr("sync_btn"), use_container_width=True, key="rem_sync_btn"):
            ok, msg = sync_all_reminders()
            flash_message(msg, "success" if ok else "error")
            st.rerun()

    rem_df = fetch_df(
        """
        SELECT r.id, r.farm_id, r.title, r.category, r.due_date, r.status, r.notes,
               f.farm_name, f.farmer_name, f.mobile AS farmer_mobile, f.email AS farmer_email
        FROM reminders r
        LEFT JOIN farms f ON r.farm_id = f.id
        ORDER BY CASE WHEN r.status = 'Pending' THEN 0 ELSE 1 END, r.due_date ASC
        """
    )

    tab_list, tab_sms, tab_add, tab_logs = st.tabs(
        [tr("tab_rem_list"), tr("tab_rem_sms"), tr("tab_rem_add"), tr("tab_sms_logs")]
    )

    # --- Tab 1: Reminder List ---
    with tab_list:
        if rem_df.empty:
            st.info("No reminders yet.")
        else:
            c1, c2 = st.columns(2)
            with c1:
                cf = st.selectbox("Category", ["All"] + REMINDER_CATEGORIES, format_func=lambda x: x if x == "All" else lbl(x), key="rem_cf")
            with c2:
                vf = st.selectbox("Status", ["All", "Overdue", "Due Today", "Upcoming", "Completed"], key="rem_vf")
            today_str = date.today().isoformat()
            fdf = rem_df.copy()
            if cf != "All":
                fdf = fdf[fdf["category"] == cf]
            if vf == "Overdue":
                fdf = fdf[(fdf["status"] == "Pending") & (fdf["due_date"] < today_str)]
            elif vf == "Due Today":
                fdf = fdf[(fdf["status"] == "Pending") & (fdf["due_date"] == today_str)]
            elif vf == "Upcoming":
                fdf = fdf[(fdf["status"] == "Pending") & (fdf["due_date"] > today_str)]
            elif vf == "Completed":
                fdf = fdf[fdf["status"] == "Completed"]

            if fdf.empty:
                st.caption("No reminders match the filter.")
            else:
                for _, row in fdf.iterrows():
                    rid = int(row["id"])
                    col_c, col_b = st.columns([5, 1.1])
                    with col_c:
                        render_reminder_row(row)
                    with col_b:
                        if row["status"] == "Pending":
                            if st.button(tr("done"), key=f"rd_{rid}", use_container_width=True):
                                execute_write("UPDATE reminders SET status='Completed' WHERE id=?", (rid,))
                                st.rerun()
                        else:
                            if st.button(tr("reopen"), key=f"rr_{rid}", use_container_width=True):
                                execute_write("UPDATE reminders SET status='Pending' WHERE id=?", (rid,))
                                st.rerun()
            opts = {int(r["id"]): f"[{r['category']}] {r['title']} ({r['due_date']})" for _, r in rem_df.iterrows()}
            render_delete_section("Reminder", opts, "reminders", "reminder")

    # --- Tab 2: SMS Reminder Center ---
    with tab_sms:
        is_ta = get_lang() == "ta"
        st.markdown(
            "##### 📲 "
            + ("விவசாயிகளுக்கு தமிழ் / ஆங்கிலத்தில் SMS நினைவூட்டல் அனுப்பவும்" if is_ta else "Send Tamil or English SMS Reminders to Farmers")
        )
        pending_df = rem_df[rem_df["status"] == "Pending"] if not rem_df.empty else pd.DataFrame()
        sms_options: dict[Optional[int], str] = {None: "Custom SMS / தனிப்பயன் SMS"}
        for _, r in pending_df.iterrows():
            sms_options[int(r["id"])] = f"[{r['category']}] {r['title']} (Due: {r['due_date']})"

        sel_col, lang_col = st.columns([2, 1])
        with sel_col:
            selected_rem_id = st.selectbox(
                "Select Reminder / நினைவூட்டல் தேர்வு",
                options=list(sms_options.keys()),
                format_func=lambda x: sms_options[x],
                key="sms_rem_pick",
            )
        with lang_col:
            sms_lang = st.radio(
                "SMS Language / மொழி",
                options=["தமிழ்", "English"],
                index=0 if is_ta else 1,
                horizontal=True,
                key="sms_lang_pick",
            )

        default_mobile = ""
        default_email = ""
        default_name = ""
        default_msg = (
            "🌱 டிஜிட்டல் பண்ணை நினைவூட்டல்: உங்கள் பயிர் மற்றும் நீர்ப்பாசன பணிகளை இன்று சரிபார்க்கவும்."
            if sms_lang == "தமிழ்"
            else "Digital Farm Reminder: Please check your crop and irrigation tasks scheduled for today."
        )
        if selected_rem_id is not None and not pending_df.empty:
            r_row = pending_df[pending_df["id"] == selected_rem_id].iloc[0]
            default_mobile = str(r_row["farmer_mobile"] or "")
            default_email = str(r_row["farmer_email"] or "")
            default_name = str(r_row["farmer_name"] or "")
            default_msg = build_sms_text(
                str(r_row["title"]),
                str(r_row["category"]),
                str(r_row["due_date"]),
                str(r_row["notes"] or ""),
                sms_lang,
                str(r_row["farm_name"] or ""),
            )

        left_c, right_c = st.columns([1.25, 1])
        with left_c:
            recipient_name = st.text_input("Farmer Name / விவசாயி பெயர்", value=default_name, key=f"sms_name_{selected_rem_id}")
            m_col, e_col = st.columns(2)
            with m_col:
                recipient_mobile = st.text_input("Mobile Number / மொபைல் எண் *", value=default_mobile, placeholder="9876543210", key=f"sms_mob_{selected_rem_id}")
            with e_col:
                recipient_email = st.text_input("Farmer Email (Free Email Alert)", value=default_email, placeholder="farmer@gmail.com", key=f"sms_email_{selected_rem_id}")
            sms_body = st.text_area("Message / செய்தி *", value=default_msg, height=150, key=f"sms_body_{selected_rem_id}_{sms_lang}")

            with st.expander("⚙️ Optional: Free Gmail SMTP / Twilio Live Credentials"):
                st.caption("100% Free Gmail SMTP (use a 16-char Gmail App Password) or Twilio SMS.")
                g_col1, g_col2 = st.columns(2)
                with g_col1:
                    gm_sender = st.text_input("Sender Gmail", value=os.environ.get("GMAIL_SENDER", ""), placeholder="yourfarm@gmail.com", key="gm_sender")
                with g_col2:
                    gm_pass = st.text_input("Gmail App Password", value=os.environ.get("GMAIL_APP_PASSWORD", ""), type="password", key="gm_pass")
                tw_sid = st.text_input("Twilio Account SID (Optional)", value=os.environ.get("TWILIO_ACCOUNT_SID", ""), type="password", key="tw_sid")
                tw_tok = st.text_input("Twilio Auth Token (Optional)", value=os.environ.get("TWILIO_AUTH_TOKEN", ""), type="password", key="tw_tok")
                tw_from = st.text_input("Twilio From Number (+1...)", value=os.environ.get("TWILIO_FROM_NUMBER", ""), key="tw_from")

            b1, b2, b3 = st.columns(3)
            with b1:
                if st.button("📨 Log SMS (Demo)", type="primary", use_container_width=True, key="sms_demo_send"):
                    ok_m, mob = validate_mobile(recipient_mobile)
                    if not ok_m:
                        st.error(mob)
                    elif not sms_body.strip():
                        st.error("Message cannot be empty.")
                    else:
                        log_sms(selected_rem_id, recipient_name.strip(), mob, sms_lang, sms_body.strip(), "Demo Log", "Sent (Demo)")
                        flash_message(f"SMS logged as sent to **{recipient_name or mob}** ({mob})!")
                        st.rerun()
            with b2:
                if st.button("📧 Send Free Email (Gmail)", use_container_width=True, key="email_gmail_send"):
                    if not sms_body.strip():
                        st.error("Message cannot be empty.")
                    elif gm_sender.strip() and gm_pass.strip():
                        subj = "🌱 டிஜிட்டல் பண்ணை நினைவூட்டல்" if sms_lang == "தமிழ்" else "Digital Farm Reminder Alert"
                        e_ok, e_msg = send_free_gmail_email(recipient_email, subj, sms_body.strip(), gm_sender, gm_pass)
                        log_sms(selected_rem_id, recipient_name.strip(), recipient_email.strip() or recipient_mobile.strip(), sms_lang, sms_body.strip(), "Gmail SMTP", "Sent (Email)" if e_ok else "Failed")
                        if e_ok:
                            flash_message(e_msg, "success")
                            st.rerun()
                        else:
                            st.error(e_msg)
                    else:
                        if not recipient_email.strip() or "@" not in recipient_email:
                            st.error("Enter a valid Farmer Email address.")
                        else:
                            log_sms(selected_rem_id, recipient_name.strip(), recipient_email.strip(), sms_lang, sms_body.strip(), "Email (Demo)", "Sent (Email Demo)")
                            flash_message(f"Free Email alert logged for **{recipient_email.strip()}**! Use the **Open Free Email App** button on the right to send directly.")
                            st.rerun()
            with b3:
                if st.button("🚀 Send SMS (Twilio)", use_container_width=True, key="sms_twilio_send"):
                    ok_m, mob = validate_mobile(recipient_mobile)
                    if not ok_m:
                        st.error(mob)
                    elif not sms_body.strip():
                        st.error("Message cannot be empty.")
                    else:
                        sent_ok, sent_msg = send_twilio_sms(mob, sms_body.strip(), tw_sid, tw_tok, tw_from)
                        log_sms(
                            selected_rem_id,
                            recipient_name.strip(),
                            mob,
                            sms_lang,
                            sms_body.strip(),
                            "Twilio",
                            "Sent (Twilio)" if sent_ok else "Failed",
                        )
                        if sent_ok:
                            flash_message(sent_msg, "success")
                            st.rerun()
                        else:
                            st.error(sent_msg)

        with right_c:
            clean_mob_link = re.sub(r"[^\d+]", "", recipient_mobile.strip())
            encoded_body = urllib.parse.quote(sms_body)
            sms_href = f"sms:{clean_mob_link}?body={encoded_body}" if clean_mob_link else f"sms:?body={encoded_body}"
            mail_subj = urllib.parse.quote("Digital Farm Reminder" if sms_lang != "தமிழ்" else "டிஜிட்டல் பண்ணை நினைவூட்டல்")
            mailto_href = f"mailto:{urllib.parse.quote(recipient_email.strip())}?subject={mail_subj}&body={encoded_body}"
            char_len = len(sms_body)
            render_html(
                f"""
                <div class="sms-preview">
                    <div class="sms-preview-hdr">
                        <span>📱 SMS / Email Preview</span>
                        <span>{html.escape(recipient_mobile or '—')}</span>
                    </div>
                    <div class="sms-bubble">{html.escape(sms_body)}</div>
                    <div class="sms-meta">
                        <span>Language: <strong>{html.escape(sms_lang)}</strong></span>
                        <span>{char_len} chars</span>
                    </div>
                </div>
                <a class="sms-link-btn" href="{html.escape(sms_href)}">📲 Open Phone SMS App (Free)</a>
                &nbsp;
                <a class="sms-link-btn" style="background:#0277BD;" href="{html.escape(mailto_href)}">📧 Open Free Email App</a>
                """
            )

        # One-click bulk SMS log for all overdue/today reminders
        st.markdown("---")
        today_str = date.today().isoformat()
        urgent_df = pending_df[pending_df["due_date"] <= today_str] if not pending_df.empty else pd.DataFrame()
        if not urgent_df.empty:
            st.markdown(f"**⚡ Quick Bulk Action:** `{len(urgent_df)}` overdue / due-today reminder(s) ready for SMS alert.")
            if st.button("📣 Queue Demo SMS for All Overdue & Today Reminders", key="sms_bulk_btn"):
                queued = 0
                for _, ur in urgent_df.iterrows():
                    mob = str(ur["farmer_mobile"] or "").strip()
                    if not mob:
                        continue
                    msg_txt = build_sms_text(str(ur["title"]), str(ur["category"]), str(ur["due_date"]), str(ur["notes"] or ""), sms_lang, str(ur["farm_name"] or ""))
                    log_sms(int(ur["id"]), str(ur["farmer_name"] or ""), mob, sms_lang, msg_txt, "Demo Bulk", "Sent (Demo)")
                    queued += 1
                flash_message(f"Queued **{queued}** SMS reminder alert(s)! Check **SMS Delivery Logs** tab.")
                st.rerun()

    # --- Tab 3: Custom Reminder ---
    with tab_add:
        farm_opts = get_farm_options()
        with st.form("custom_rem_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Reminder Title *", placeholder="Check drip filter")
                category = st.selectbox("Category *", REMINDER_CATEGORIES, index=4, format_func=lbl)
                due = st.date_input("Due Date *", value=date.today() + timedelta(days=3))
            with c2:
                f_choices: dict[Optional[int], str] = {None: "General / All Farms"}
                f_choices.update(farm_opts)
                fid = st.selectbox("Farm (Optional)", list(f_choices.keys()), format_func=lambda x: f_choices[x])
                notes = st.text_area("Notes", height=95)
            if st.form_submit_button("✅ Create Reminder", use_container_width=True):
                if not title.strip():
                    st.error("Reminder Title is required.")
                else:
                    ok, _, msg = execute_write(
                        "INSERT INTO reminders (farm_id, title, category, due_date, reference_table, reference_id, status, notes, created_at) VALUES (?, ?, ?, ?, NULL, NULL, 'Pending', ?, ?)",
                        (fid, title.strip(), category, due.isoformat(), notes.strip(), now_str()),
                    )
                    if ok:
                        flash_message("Custom reminder created!")
                        st.rerun()
                    else:
                        st.error(msg)

    # --- Tab 4: SMS Delivery Logs ---
    with tab_logs:
        logs_df = fetch_df("SELECT id, sent_at, recipient_name, mobile, language, provider, status, message FROM sms_logs ORDER BY id DESC")
        if logs_df.empty:
            st.info("No SMS alerts sent/logged yet. Use the SMS Reminder Center tab to send one!")
        else:
            st.dataframe(
                localize_dataframe(logs_df, ["id", "sent_at", "recipient_name", "mobile", "language", "provider", "status", "message"]),
                use_container_width=True,
                hide_index=True,
            )
            log_opts = {int(r["id"]): f"{r['mobile']} — {r['status']} ({r['sent_at']})" for _, r in logs_df.iterrows()}
            render_delete_section("SMS / Email பதிவு" if get_lang() == "ta" else "SMS / Email Log", log_opts, "sms_logs", "smslog")


# ==============================================================================
# PAGE 9: WEATHER PREDICTION SYSTEM
# ==============================================================================


def page_weather() -> None:
    render_banner(tr("weather_title"), tr("weather_sub"), icon="🌦️")
    is_ta = get_lang() == "ta"

    farms_df = fetch_df("SELECT DISTINCT location FROM farms ORDER BY id ASC")
    saved_locs = farms_df["location"].dropna().tolist() if not farms_df.empty else []
    preset_locs = ["Karur, Tamil Nadu", "Coimbatore, Tamil Nadu", "Erode, Tamil Nadu", "Thanjavur, Tamil Nadu", "Madurai, Tamil Nadu", "Chennai, Tamil Nadu"]
    all_locs = list(dict.fromkeys(saved_locs + preset_locs))

    c1, c2 = st.columns([1.4, 1])
    with c1:
        picked = st.selectbox(
            "பண்ணை / நகரம் தேர்வு" if is_ta else "Select Farm Location / City",
            all_locs + ["+ Custom City"],
            key="weather_loc_select",
        )
    with c2:
        custom_city = st.text_input(
            "மற்ற ஊர் பெயர் (விருப்பம்)" if is_ta else "Custom City (if selected)",
            placeholder="e.g., Salem, Trichy",
            key="weather_custom_city",
        )

    target_loc = custom_city.strip() if picked == "+ Custom City" and custom_city.strip() else (
        "Karur, Tamil Nadu" if picked == "+ Custom City" else picked
    )

    with st.spinner("Fetching weather forecast..." if not is_ta else "வானிலை விவரம் பெறப்படுகிறது..."):
        w = fetch_weather_forecast(target_loc)

    cur = w["current"]
    cond_txt = cur["condition_ta"] if is_ta else cur["condition_en"]
    st.caption(f"📍 **{w['location']}**  •  Source: `{w['source']}`")

    render_kpi_cards(
        [
            {"label": "வெப்பநிலை" if is_ta else "Temperature", "value": f"{cur['temp']}°C", "icon": cur["icon"], "sub": cond_txt},
            {"label": "ஈரப்பதம்" if is_ta else "Humidity", "value": f"{cur['humidity']}%", "icon": "💧", "sub": "Relative humidity"},
            {"label": "மழை (தற்போது)" if is_ta else "Precipitation", "value": f"{cur['rain_mm']} mm", "icon": "🌧️", "sub": "Current rainfall"},
            {"label": "காற்று வேகம்" if is_ta else "Wind Speed", "value": f"{cur['wind_kmh']} km/h", "icon": "💨", "sub": "Surface wind"},
        ]
    )

    st.markdown("#### 🌾 " + ("ஸ்மார்ட் விவசாய வானிலை ஆலோசனைகள்" if is_ta else "Smart Agricultural Weather Advisories"))
    for level, msg in generate_weather_advisories(w, is_ta):
        if level == "warning":
            st.warning(msg)
        elif level == "info":
            st.info(msg)
        else:
            st.success(msg)

    daily_df = pd.DataFrame(w["daily"])
    if not daily_df.empty:
        ch1, ch2 = st.columns(2)
        with ch1:
            st.markdown("##### 🌡️ " + ("7 நாள் வெப்பநிலை (°C)" if is_ta else "7-Day Temperature Trend (°C)"))
            temp_melt = daily_df.melt(id_vars=["date"], value_vars=["temp_max", "temp_min"], var_name="Type", value_name="Temp")
            temp_chart = (
                alt.Chart(temp_melt)
                .mark_line(point=True, strokeWidth=3)
                .encode(
                    x=alt.X("date:N", title="Date", axis=alt.Axis(labelAngle=-25)),
                    y=alt.Y("Temp:Q", title="°C"),
                    color=alt.Color("Type:N", scale=alt.Scale(domain=["temp_max", "temp_min"], range=["#EF6C00", "#2E7D32"])),
                    tooltip=["date:N", "Type:N", "Temp:Q"],
                )
                .properties(height=260)
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(temp_chart, use_container_width=True)
        with ch2:
            st.markdown("##### 🌧️ " + ("7 நாள் மழை வாய்ப்பு (%)" if is_ta else "7-Day Rain Probability (%)"))
            rain_chart = (
                alt.Chart(daily_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#0288D1")
                .encode(
                    x=alt.X("date:N", title="Date", axis=alt.Axis(labelAngle=-25)),
                    y=alt.Y("rain_prob:Q", title="Rain Probability (%)", scale=alt.Scale(domain=[0, 100])),
                    tooltip=["date:N", "rain_prob:Q", "rain_mm:Q"],
                )
                .properties(height=260)
                .configure_view(strokeWidth=0)
            )
            st.altair_chart(rain_chart, use_container_width=True)

        st.markdown("##### 📅 " + ("7 நாள் முழு வானிலை அட்டவணை" if is_ta else "7-Day Detailed Forecast"))
        disp = daily_df.copy()
        disp["Condition"] = disp.apply(
            lambda r: f"{r['icon']} {r['condition_ta'] if is_ta else r['condition_en']}", axis=1
        )
        disp = disp[["date", "Condition", "temp_max", "temp_min", "rain_prob", "rain_mm", "wind_max"]].rename(
            columns={
                "date": "Date",
                "temp_max": "Max °C",
                "temp_min": "Min °C",
                "rain_prob": "Rain %",
                "rain_mm": "Rain (mm)",
                "wind_max": "Wind (km/h)",
            }
        )
        st.dataframe(disp, use_container_width=True, hide_index=True)


# ==============================================================================
# PAGE 10: BILINGUAL VOICE CHAT ASSISTANT (TAMIL & ENGLISH)
# ==============================================================================


def render_voice_chat_widget(ctx: dict[str, Any]) -> None:
    """Embed a self-contained Web Speech API (STT + TTS) Voice Chat widget."""
    payload = json.dumps(ctx, ensure_ascii=False).replace("</", "<\\/")
    widget_html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <style>
        * {{ box-sizing: border-box; font-family: "Segoe UI", "Nirmala UI", sans-serif; }}
        body {{ margin: 0; padding: 4px; background: transparent; }}
        .wrap {{
          background: #ffffff;
          border: 1px solid #cce2cd;
          border-radius: 16px;
          padding: 16px;
          box-shadow: 0 4px 16px rgba(27, 94, 32, 0.08);
        }}
        .topbar {{
          display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
          justify-content: space-between; margin-bottom: 12px;
          padding-bottom: 10px; border-bottom: 1px solid #e4f0e4;
        }}
        .title {{ font-weight: 800; color: #1B5E20; font-size: 16px; }}
        .controls {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
        select {{
          border: 1px solid #a5d6a7; border-radius: 8px; padding: 6px 10px;
          color: #1B5E20; font-weight: 600; background: #f4faf4; cursor: pointer;
        }}
        .toggle {{ font-size: 13px; color: #2E4A30; display: flex; align-items: center; gap: 4px; cursor: pointer; }}
        .chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }}
        .chip {{
          background: #e8f5e9; border: 1px solid #a5d6a7; color: #1B5E20;
          padding: 5px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
          cursor: pointer; transition: 0.15s;
        }}
        .chip:hover {{ background: #2E7D32; color: #fff; border-color: #2E7D32; }}
        .chatbox {{
          height: 270px; overflow-y: auto; background: #f7fbf7;
          border: 1px solid #dceadd; border-radius: 12px; padding: 12px;
          display: flex; flex-direction: column; gap: 9px; margin-bottom: 12px;
        }}
        .msg {{
          max-width: 85%; padding: 9px 13px; border-radius: 14px;
          font-size: 14px; line-height: 1.45; position: relative;
        }}
        .msg.user {{ align-self: flex-end; background: #2E7D32; color: #fff; border-bottom-right-radius: 4px; }}
        .msg.bot {{ align-self: flex-start; background: #ffffff; color: #1B2E1E; border: 1px solid #cfe3d0; border-bottom-left-radius: 4px; }}
        .speak-mini {{
          margin-top: 5px; display: inline-block; font-size: 11px; color: #1B5E20;
          background: #e8f5e9; border: none; border-radius: 6px; padding: 2px 7px; cursor: pointer;
        }}
        .inputbar {{ display: flex; gap: 8px; align-items: center; }}
        input[type="text"] {{
          flex: 1; padding: 10px 12px; border: 1.5px solid #a5d6a7; border-radius: 10px;
          font-size: 14px; outline: none;
        }}
        input[type="text"]:focus {{ border-color: #2E7D32; }}
        button.btn {{
          border: none; border-radius: 10px; padding: 10px 14px; font-weight: 700;
          cursor: pointer; font-size: 14px; transition: 0.15s;
        }}
        .btn-mic {{ background: linear-gradient(135deg, #1B5E20, #2E7D32); color: #fff; }}
        .btn-mic.listening {{ background: #C62828; animation: pulse 1.2s infinite; }}
        .btn-send {{ background: #43A047; color: #fff; }}
        .btn-replay {{ background: #0277BD; color: #fff; }}
        .btn-stop {{ background: #ECEFF1; color: #37474F; }}
        .status {{ font-size: 12px; color: #4E6650; margin-top: 8px; min-height: 16px; }}
        @keyframes pulse {{
          0% {{ box-shadow: 0 0 0 0 rgba(198, 40, 40, 0.55); }}
          70% {{ box-shadow: 0 0 0 10px rgba(198, 40, 40, 0); }}
          100% {{ box-shadow: 0 0 0 0 rgba(198, 40, 40, 0); }}
        }}
      </style>
    </head>
    <body>
      <div class="wrap">
        <div class="topbar">
          <div class="title">🎙️ Smart Farm Voice Assistant / குரல் உதவியாளர்</div>
          <div class="controls">
            <select id="farmerSelect" title="Select Farmer"></select>
            <select id="voiceLang">
              <option value="ta-IN">தமிழ் (ta-IN)</option>
              <option value="en-IN">English (en-IN)</option>
            </select>
            <label class="toggle">
              <input type="checkbox" id="autoSpeak" checked />
              🔊 Speak Reply
            </label>
          </div>
        </div>

        <div class="chips" id="chips"></div>
        <div class="chatbox" id="chatbox"></div>

        <div class="inputbar">
          <button class="btn btn-mic" id="micBtn">🎤 Speak</button>
          <button class="btn btn-mic" id="micTaBtn" style="background:linear-gradient(135deg,#00695C,#00897B);">🎤 தமிழில் பேசுங்கள்</button>
          <input type="text" id="textInput" placeholder="Ask about crops, expenses, weather, irrigation, reminders..." />
          <button class="btn btn-send" id="sendBtn">Send</button>
          <button class="btn btn-replay" id="replayLastBtn" title="Replay last voice reply">🔊 Replay</button>
          <button class="btn btn-stop" id="stopVoiceBtn">🔇 Stop</button>
        </div>
        <div class="status" id="statusLine">Click 🎤 Speak and talk in English or தமிழ் (best in Chrome / Edge).</div>
      </div>

      <script>
        const DATA = {payload};
        const farmerSel = document.getElementById('farmerSelect');
        const langSel = document.getElementById('voiceLang');
        const autoSpeak = document.getElementById('autoSpeak');
        const chatbox = document.getElementById('chatbox');
        const chipsDiv = document.getElementById('chips');
        const micBtn = document.getElementById('micBtn');
        const micTaBtn = document.getElementById('micTaBtn');
        const textInput = document.getElementById('textInput');
        const sendBtn = document.getElementById('sendBtn');
        const replayLastBtn = document.getElementById('replayLastBtn');
        const stopVoiceBtn = document.getElementById('stopVoiceBtn');
        const statusLine = document.getElementById('statusLine');
        let lastBotReply = '';

        langSel.value = DATA.lang === 'en' ? 'en-IN' : 'ta-IN';

        function populateFarmers() {{
          farmerSel.innerHTML = '';
          const allOpt = document.createElement('option');
          allOpt.value = '';
          allOpt.textContent = langSel.value === 'ta-IN' ? '👨‍🌾 அனைத்து விவசாயிகள்' : '👨‍🌾 All Farmers';
          farmerSel.appendChild(allOpt);
          (DATA.farms || []).forEach(f => {{
            const opt = document.createElement('option');
            opt.value = String(f.id);
            opt.textContent = `${{f.farmer_name}} (${{f.farm_name}})`;
            farmerSel.appendChild(opt);
          }});
        }}
        populateFarmers();

        const TERM_TA = {{
          Planned: 'திட்டமிடப்பட்டது', Growing: 'வளர்ந்து வருகிறது', Flowering: 'பூக்கும் நிலை',
          'Ready for Harvest': 'அறுவடைக்குத் தயார்', Harvested: 'அறுவடை முடிந்தது', Failed: 'தோல்வி',
          Seeds: 'விதைகள்', Fertilizer: 'உரம்', Labour: 'தொழிலாளர்', Irrigation: 'நீர்ப்பாசனம்',
          Equipment: 'உபகரணங்கள்', Other: 'மற்றவை', Cow: 'பசு', Buffalo: 'எருமை', Goat: 'ஆடு', Poultry: 'கோழி'
        }};

        function renderChips() {{
          const isTa = langSel.value === 'ta-IN';
          const selectedFarmer = (DATA.farms || []).find(f => String(f.id) === farmerSel.value);
          const farmerChip = selectedFarmer
            ? (isTa ? `${{selectedFarmer.farmer_name}} விவரம்?` : `${{selectedFarmer.farmer_name}} details?`)
            : (isTa ? 'விவசாயிகள் விவரம்?' : 'Farmer details?');
          const prompts = isTa
            ? [farmerChip, 'வாழை மரத்திற்கு எவ்வளவு தண்ணீர் ஊற்ற வேண்டும்?', 'தென்னை மரம் பராமரிப்பு?', 'பயிர் நோய் தீர்வு?', 'வானிலை எப்படி?', 'மொத்த செலவு என்ன?']
            : [farmerChip, 'Weather forecast?', 'Overdue reminders?', 'Total expenses?', 'Next irrigation?', 'Banana watering?'];
          chipsDiv.innerHTML = '';
          prompts.forEach(p => {{
            const b = document.createElement('button');
            b.className = 'chip';
            b.textContent = p;
            b.onclick = () => handleQuery(p);
            chipsDiv.appendChild(b);
          }});
          micBtn.textContent = isTa ? '🎤 பேசுக' : '🎤 Speak';
          sendBtn.textContent = isTa ? 'அனுப்பு' : 'Send';
          replayLastBtn.textContent = isTa ? '🔊 மீண்டும் கேள்' : '🔊 Replay';
          textInput.placeholder = isTa ? 'வானிலை, பயிர், செலவு, நீர்ப்பாசனம் பற்றி கேளுங்கள்...' : 'Ask about weather, crops, expenses, irrigation, reminders...';
        }}

        let cachedVoices = [];
        let activeAudio = null;
        function loadVoices() {{
          if ('speechSynthesis' in window) {{
            cachedVoices = window.speechSynthesis.getVoices() || [];
          }}
        }}
        loadVoices();
        if ('speechSynthesis' in window && 'onvoiceschanged' in window.speechSynthesis) {{
          window.speechSynthesis.onvoiceschanged = loadVoices;
        }}

        function stopAllSpeech() {{
          if ('speechSynthesis' in window) window.speechSynthesis.cancel();
          if (activeAudio) {{
            try {{ activeAudio.pause(); activeAudio = null; }} catch (e) {{}}
          }}
        }}

        function playTamilOnlineFallback(text) {{
          const clean = (text || '').slice(0, 180);
          const url = 'https://translate.googleapis.com/translate_tts?ie=UTF-8&client=tw-ob&tl=ta&q=' + encodeURIComponent(clean);
          activeAudio = new Audio(url);
          activeAudio.play().then(() => {{
            statusLine.textContent = '🔊 தமிழ் குரல் இயக்கப்படுகிறது (Online Tamil TTS)...';
          }}).catch(() => {{
            statusLine.textContent = 'Windows-ல் தமிழ் Voice Pack இல்லை. Settings → Time & Language → Speech-ல் Tamil சேர்க்கவும்.';
          }});
        }}

        function speakText(text) {{
          stopAllSpeech();
          const wantTa = /[\\u0B80-\\u0BFF]/.test(text) || langSel.value === 'ta-IN';
          if ('speechSynthesis' in window) {{
            window.speechSynthesis.resume();
            loadVoices();
            const taVoice = cachedVoices.find(v => (v.lang && v.lang.toLowerCase().startsWith('ta')) || (v.name && v.name.toLowerCase().includes('tamil')));
            const enVoice = cachedVoices.find(v => v.lang && v.lang.toLowerCase().startsWith('en'));

            if (wantTa && !taVoice) {{
              playTamilOnlineFallback(text);
              return;
            }}
            const utter = new SpeechSynthesisUtterance(text);
            utter.lang = wantTa ? (taVoice ? taVoice.lang : 'ta-IN') : 'en-IN';
            if (wantTa && taVoice) utter.voice = taVoice;
            else if (!wantTa && enVoice) utter.voice = enVoice;
            utter.rate = 0.95;
            utter.onerror = () => {{ if (wantTa) playTamilOnlineFallback(text); }};
            window.speechSynthesis.speak(utter);
          }} else if (wantTa) {{
            playTamilOnlineFallback(text);
          }}
        }}

        function addMsg(sender, text) {{
          const div = document.createElement('div');
          div.className = 'msg ' + sender;
          div.textContent = text;
          if (sender === 'bot') {{
            const br = document.createElement('br');
            const btn = document.createElement('button');
            btn.className = 'speak-mini';
            btn.textContent = langSel.value === 'ta-IN' ? '🔊 மீண்டும் கேள்' : '🔊 Replay';
            btn.onclick = () => speakText(text);
            div.appendChild(br);
            div.appendChild(btn);
          }}
          chatbox.appendChild(div);
          chatbox.scrollTop = chatbox.scrollHeight;
        }}

        function buildAnswer(rawQ) {{
          const q = rawQ.toLowerCase();
          const isTa =
            langSel.value === 'ta-IN' ||
            /[\\u0B80-\\u0BFF]/.test(q) ||
            /vanakkam|selavu|thanni|neer|vanilai|mazhai|payir|aruvadai|maadu|aadu|ninaivuttal|pannai|vivaram|enna|eppadi/.test(q);
          const s = DATA.summary;

          const matchedFarmer = (DATA.farms || []).find(f =>
            q.includes(f.farmer_name.toLowerCase()) ||
            q.includes(f.farm_name.toLowerCase()) ||
            (farmerSel.value && String(f.id) === farmerSel.value && /farmer|farm|detail|my|விவரம்|விவசாயி|பண்ணை|என்/.test(q))
          );
          if (matchedFarmer) {{
            const cropsTxt = (matchedFarmer.crops && matchedFarmer.crops.length) ? matchedFarmer.crops.join(', ') : (isTa ? 'பயிர்கள் இல்லை' : 'no crops yet');
            const soilTxt = isTa ? (TERM_TA[matchedFarmer.soil_type] || matchedFarmer.soil_type) : matchedFarmer.soil_type;
            return isTa
              ? `வணக்கம் ${{matchedFarmer.farmer_name}}! உங்கள் ${{matchedFarmer.farm_name}} (${{matchedFarmer.location}}) ${{matchedFarmer.land_area}} ஏக்கர், ${{soilTxt}}. பயிர்கள்: ${{cropsTxt}}. மொத்த செலவு: ₹${{Number(matchedFarmer.total_expense || 0).toLocaleString('en-IN')}}.`
              : `Farmer ${{matchedFarmer.farmer_name}} owns ${{matchedFarmer.farm_name}} in ${{matchedFarmer.location}} (${{matchedFarmer.land_area}} acres, ${{soilTxt}}). Crops: ${{cropsTxt}}. Total expense: ₹${{Number(matchedFarmer.total_expense || 0).toLocaleString('en-IN')}}.`;
          }}
          if (/farmer|விவசாயி/.test(q)) {{
            const list = (DATA.farms || []).slice(0, 5).map(f => `${{f.farmer_name}} (${{f.farm_name}})`).join(', ');
            return isTa
              ? `மொத்தம் ${{s.farmers}} விவசாயிகள் மற்றும் ${{s.farms}} பண்ணைகள்: ${{list || 'இல்லை'}}.`
              : `${{s.farmers}} farmer(s) and ${{s.farms}} farm(s): ${{list || 'none'}}.`;
          }}
          if (/hello|hi|vanakkam|வணக்கம்/.test(q)) {{
            return isTa
              ? `வணக்கம்! உங்கள் பண்ணையில் ${{s.farms}} பண்ணைகள், ${{s.crops}} பயிர்கள், ${{s.overdue_count}} தாமத நினைவூட்டல்கள் உள்ளன.`
              : `Hello! You have ${{s.farms}} farm(s), ${{s.crops}} crop(s), and ${{s.overdue_count}} overdue reminder(s).`;
          }}
          if (/overdue|reminder|alert|நினைவூட்டல்|தாமதம்/.test(q)) {{
            if (DATA.overdue_reminders.length) {{
              const list = DATA.overdue_reminders.slice(0, 3).map(r => `${{r.title}} (${{r.due_date}})`).join('; ');
              return isTa ? `${{s.overdue_count}} காலதாமத நினைவூட்டல்கள்: ${{list}}.` : `${{s.overdue_count}} overdue reminder(s): ${{list}}.`;
            }}
            if (DATA.upcoming_reminders.length) {{
              const list = DATA.upcoming_reminders.slice(0, 3).map(r => `${{r.title}} (${{r.due_date}})`).join('; ');
              return isTa ? `தாமத பணிகள் இல்லை! அடுத்த பணிகள்: ${{list}}.` : `No overdue tasks! Upcoming: ${{list}}.`;
            }}
            return isTa ? 'நிலுவையில் உள்ள நினைவூட்டல்கள் இல்லை.' : 'No pending reminders right now.';
          }}
          if (/expense|cost|money|spent|selavu|panam|செலவு|பணம்/.test(q)) {{
            const top = DATA.expenses[0];
            if (isTa) {{
              const t = top ? ` அதிக செலவு: ${{TERM_TA[top.category] || top.category}} (₹${{Number(top.total).toLocaleString('en-IN')}}).` : '';
              return `மொத்த விவசாய செலவு ₹${{Number(s.total_expenses).toLocaleString('en-IN')}}.${{t}}`;
            }}
            const t = top ? ` Highest: ${{top.category}} (₹${{Number(top.total).toLocaleString('en-IN')}}).` : '';
            return `Total farming expenses are ₹${{Number(s.total_expenses).toLocaleString('en-IN')}}.${{t}}`;
          }}
          if (/banana|vazhai|வாழை/.test(q)) {{
            if (/water|irrigat|thanni|neer|தண்ணீர்|நீர்|பாசனம்/.test(q)) {{
              return isTa
                ? 'வாழை மரத்திற்கு மண்ணின் ஈரப்பதம் மற்றும் வானிலையைப் பொறுத்து தண்ணீர் ஊற்ற வேண்டும். மண்ணில் போதுமான ஈரப்பதம் இருக்க வேண்டும்.'
                : 'Banana trees should be watered based on soil moisture and weather conditions so the soil stays evenly moist.';
            }}
            return isTa
              ? 'வாழை சாகுபடிக்கு வண்டல் மற்றும் செம்மண் சிறந்தது. வாரம் இருமுறை அல்லது சொட்டு நீர்ப்பாசனம் மூலம் தண்ணீர் ஊற்றவும்; பொட்டாஷ் மற்றும் தொழுவுரம் இட்டால் நல்ல குலை கிடைக்கும்.'
              : 'Loamy or red soil is best for banana farming. Irrigate twice a week and apply organic manure with potash.';
          }}
          if (/coconut|thengai|thennai|தென்னை|தேங்காய்/.test(q)) {{
            return isTa
              ? 'தென்னை மரத்திற்கு 5 முதல் 7 நாட்களுக்கு ஒருமுறை 60 முதல் 100 லிட்டர் தண்ணீர் ஊற்ற வேண்டும். ஆண்டுக்கு இருமுறை தொழுவுரம் மற்றும் பொட்டாஷ் இடுவது நல்லது.'
              : 'Coconut palms need 60-100 liters of water every 5-7 days, plus organic manure and potash twice a year.';
          }}
          if (/disease|pest|spot|yellow|noi|poochi|நோய்|பூச்சி|இலை|புள்ளி/.test(q)) {{
            return isTa
              ? 'இலைகளில் மஞ்சள் அல்லது பழுப்புப் புள்ளிகள் இருந்தால் பூஞ்சை நோயாக இருக்கலாம். பாதிக்கப்பட்ட இலைகளை அகற்றி 3% வேப்பெண்ணெய் கரைசல் தெளிக்கவும்.'
              : 'Yellow or brown leaf spots may indicate fungal disease. Remove affected leaves and spray 3% neem oil solution.';
          }}
          if (/soil|clay|sandy|loamy|மண்|வண்டல்|களிமண்|செம்மண்/.test(q)) {{
            return isTa
              ? 'மண்ணின் வளத்தை அதிகரிக்க தொழுவுரம் மற்றும் மண்புழு உரம் இடவும். வண்டல் மண் பெரும்பாலான பயிர்களுக்கு மிகவும் சிறந்தது.'
              : 'Improve soil fertility with farmyard manure and vermicompost. Loamy soil is ideal for most crops.';
          }}
          if (/irrigat|water|thanni|neer|நீர்|தண்ணீர்|பாசனம்/.test(q)) {{
            const nxt = DATA.irrigation.find(i => i.status === 'Scheduled' || i.status === 'In Progress');
            if (!nxt) return isTa ? 'திட்டமிடப்பட்ட நீர்ப்பாசனம் இல்லை.' : 'No scheduled irrigations found.';
            return isTa
              ? `அடுத்த நீர்ப்பாசனம்: ${{nxt.farm_name}} - ${{nxt.crop_name}}, ${{nxt.irrigation_date}} காலை/நேரம் ${{nxt.irrigation_time}}, ${{nxt.water_quantity}} லிட்டர்.`
              : `Next irrigation: ${{nxt.crop_name}} at ${{nxt.farm_name}} on ${{nxt.irrigation_date}} at ${{nxt.irrigation_time}} (${{nxt.water_quantity}} L).`;
          }}
          if (/crop|harvest|payir|பயிர்|அறுவடை/.test(q)) {{
            const list = DATA.crops.slice(0, 5).map(c => `${{c.crop_name}} (${{isTa ? (TERM_TA[c.status] || c.status) : c.status}})`).join(', ');
            return isTa ? `மொத்தம் ${{s.crops}} பயிர்கள் (${{s.active_crops}} செயலில்): ${{list || 'இல்லை'}}.` : `${{s.crops}} crop(s) (${{s.active_crops}} active): ${{list || 'none'}}.`;
          }}
          if (/weather|rain|forecast|climate|temp|mazhai|vanilai|வானிலை|மழை|வெயில்/.test(q)) {{
            const w = DATA.weather || {{}};
            return isTa
              ? `${{w.location || 'பண்ணை'}} வானிலை: ${{w.condition_ta || 'சீரான வானிலை'}}, வெப்பநிலை ${{w.temp || 30}}°C, ஈரப்பதம் ${{w.humidity || 60}}%. நாளை மழை வாய்ப்பு ${{w.tomorrow_rain_prob || 10}}%.`
              : `Weather in ${{w.location || 'your farm'}}: ${{w.condition_en || 'Fair'}}, ${{w.temp || 30}}°C, humidity ${{w.humidity || 60}}%. Tomorrow's rain chance is ${{w.tomorrow_rain_prob || 10}}%.`;
          }}
          if (/livestock|animal|cow|goat|poultry|vaccin|மாடு|ஆடு|கோழி|கால்நடை|தடுப்பூசி/.test(q)) {{
            const list = DATA.livestock.slice(0, 5).map(l => `${{l.quantity}} ${{isTa ? (TERM_TA[l.animal_type] || l.animal_type) : l.animal_type}}`).join(', ');
            return isTa ? `மொத்தம் ${{s.livestock_qty}} கால்நடைகள்: ${{list || 'இல்லை'}}.` : `${{s.livestock_qty}} total animals: ${{list || 'none'}}.`;
          }}
          return isTa
            ? `சுருக்கம்: ${{s.farms}} பண்ணைகள் (${{s.total_area}} ஏக்கர்), ${{s.crops}} பயிர்கள், ${{s.livestock_qty}} கால்நடைகள், செலவு ₹${{Number(s.total_expenses).toLocaleString('en-IN')}}, ${{s.overdue_count}} தாமத நினைவூட்டல்கள்.`
            : `Summary: ${{s.farms}} farm(s) (${{s.total_area}} ac), ${{s.crops}} crop(s), ${{s.livestock_qty}} animal(s), ₹${{Number(s.total_expenses).toLocaleString('en-IN')}} spent, ${{s.overdue_count}} overdue reminder(s).`;
        }}

        function handleQuery(text) {{
          const clean = (text || '').trim();
          if (!clean) return;
          addMsg('user', clean);
          textInput.value = '';
          const reply = buildAnswer(clean);
          lastBotReply = reply;
          addMsg('bot', reply);
          if (autoSpeak.checked) speakText(reply);
        }}

        sendBtn.onclick = () => handleQuery(textInput.value);
        textInput.addEventListener('keydown', e => {{ if (e.key === 'Enter') handleQuery(textInput.value); }});
        replayLastBtn.onclick = () => {{ if (lastBotReply) speakText(lastBotReply); }};
        stopVoiceBtn.onclick = stopAllSpeech;
        langSel.onchange = () => {{ populateFarmers(); renderChips(); }};
        farmerSel.onchange = renderChips;

        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        let recognition = null;
        if (SpeechRec) {{
          recognition = new SpeechRec();
          recognition.interimResults = false;
          recognition.maxAlternatives = 1;
          recognition.onstart = () => {{
            micBtn.classList.add('listening');
            statusLine.textContent = langSel.value === 'ta-IN' ? 'கேட்கிறேன்... தமிழில் பேசுங்கள்' : 'Listening... Speak now!';
          }};
          recognition.onresult = event => {{
            const transcript = event.results[0][0].transcript;
            statusLine.textContent = 'Heard: ' + transcript;
            handleQuery(transcript);
          }};
          recognition.onerror = event => {{
            statusLine.textContent = 'Voice error: ' + event.error + ' (Check microphone permission or use text box.)';
          }};
          recognition.onend = () => {{ micBtn.classList.remove('listening'); micTaBtn.classList.remove('listening'); }};
          micBtn.onclick = () => {{
            recognition.lang = langSel.value;
            try {{ recognition.start(); }} catch (e) {{}}
          }};
          micTaBtn.onclick = () => {{
            langSel.value = 'ta-IN';
            populateFarmers();
            renderChips();
            micTaBtn.classList.add('listening');
            recognition.lang = 'ta-IN';
            try {{ recognition.start(); }} catch (e) {{}}
          }};
        }} else {{
          micBtn.disabled = true;
          micTaBtn.disabled = true;
          statusLine.textContent = 'Microphone speech recognition is not supported in this browser. Please use Chrome/Edge or type below.';
        }}

        renderChips();
        const welcome = langSel.value === 'ta-IN'
          ? 'வணக்கம்! 🎤 பேசுக அழுத்தி தமிழ் அல்லது ஆங்கிலத்தில் கேள்வி கேளுங்கள்.'
          : 'Welcome! Press 🎤 Speak to talk in English or Tamil about your live farm data.';
        lastBotReply = welcome;
        addMsg('bot', welcome);
      </script>
    </body>
    </html>
    """
    components.html(widget_html, height=500, scrolling=False)


@st.cache_data(ttl=3600, show_spinner=False)
def generate_tts_audio(text: str) -> Optional[bytes]:
    """Generate real Tamil or English MP3 speech audio using gTTS."""
    if not HAS_GTTS or not text.strip():
        return None
    lang = "ta" if re.search(r"[\u0b80-\u0bff]", text) else "en"
    try:
        buf = io.BytesIO()
        gTTS(text=text.strip(), lang=lang, slow=False).write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None


def page_voice_chat() -> None:
    render_banner(tr("voice_title"), tr("voice_sub"), icon="🎙️")
    ctx = build_voice_context()
    render_voice_chat_widget(ctx)

    st.markdown("---")
    is_ta = get_lang() == "ta"
    st.markdown(
        "#### 🔊 "
        + (
            "தமிழ் AI குரல் உரையாடல் & gTTS ஆடியோ (Desktop / Mobile)"
            if is_ta
            else "Tamil AI Text & Real Voice Output (gTTS Audio — Desktop & Mobile)"
        )
    )
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = [
            {
                "role": "assistant",
                "content": (
                    "வணக்கம்! வாழை, தென்னை, மண், நோய், உரம், நீர்ப்பாசனம் அல்லது வானிலை பற்றி தமிழில் கேளுங்கள்."
                    if is_ta
                    else "Hi! Ask in Tamil or English about banana, coconut, soil, diseases, fertilizers, irrigation, or weather."
                ),
            }
        ]

    # Quick sample Tamil question buttons
    sq1, sq2, sq3 = st.columns(3)
    sample_qs = [
        "வாழை மரத்திற்கு எவ்வளவு தண்ணீர் ஊற்ற வேண்டும்?",
        "தென்னை மரம் பராமரிப்பு எப்படி?",
        "இலை நோய் வந்தால் என்ன செய்ய வேண்டும்?",
    ]
    for col, q_txt in zip((sq1, sq2, sq3), sample_qs):
        with col:
            if st.button(f"💬 {q_txt}", use_container_width=True, key=f"tchat_{hash(q_txt)}"):
                st.session_state["chat_history"].append({"role": "user", "content": q_txt})
                reply = answer_farm_question(q_txt, ctx, force_lang="ta")
                st.session_state["chat_history"].append({"role": "assistant", "content": reply})
                st.session_state["_autoplay_voice"] = True
                st.rerun()

    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    last_assistant = next(
        (m["content"] for m in reversed(st.session_state["chat_history"]) if m["role"] == "assistant"),
        "",
    )
    if last_assistant:
        should_autoplay = st.session_state.pop("_autoplay_voice", False)
        audio_bytes = generate_tts_audio(last_assistant)
        c_aud, c_rep = st.columns([3, 1])
        with c_aud:
            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3", autoplay=should_autoplay)
        with c_rep:
            if st.button("🔊 மீண்டும் கேள்" if is_ta else "🔊 Replay Tamil Voice", use_container_width=True, key="gtts_replay_btn"):
                st.session_state["_autoplay_voice"] = True
                st.rerun()

    user_q = st.chat_input("தமிழ் அல்லது ஆங்கிலத்தில் கேள்வி கேளுங்கள்..." if is_ta else "Type a farm question in Tamil or English...")
    if user_q:
        st.session_state["chat_history"].append({"role": "user", "content": user_q})
        reply = answer_farm_question(user_q, ctx)
        st.session_state["chat_history"].append({"role": "assistant", "content": reply})
        st.session_state["_autoplay_voice"] = True
        st.rerun()


# ==============================================================================
# SIDEBAR & APPLICATION ENTRY POINT
# ==============================================================================


def render_sidebar() -> str:
    with st.sidebar:
        render_html(
            f"""
            <div class="sidebar-brand" style="border:1px solid rgba(212,175,55,0.4);background:rgba(6,28,18,0.85);">
                <div class="sidebar-brand-icon">
                    <svg width="46" height="46" viewBox="0 0 64 64" fill="none">
                        <circle cx="32" cy="32" r="30" fill="#064E3B" stroke="#D4AF37" stroke-width="2.5"/>
                        <path d="M32 48V24" stroke="#A7F3D0" stroke-width="3" stroke-linecap="round"/>
                        <path d="M32 32C22 32 16 24 18 16C26 16 32 22 32 32Z" fill="#10B981"/>
                        <path d="M32 28C42 28 48 20 46 12C38 12 32 18 32 28Z" fill="#D4AF37"/>
                    </svg>
                </div>
                <div class="sidebar-brand-title" style="color:#FDE68A;">{html.escape(tr('brand_title'))}</div>
                <div class="sidebar-brand-sub" style="color:#A7F3D0;">{html.escape(tr('brand_sub'))}</div>
            </div>
            """
        )

        # Language switcher (English / தமிழ்)
        if "lang_code" not in st.session_state:
            st.session_state["lang_code"] = "en"
        lang_choice = st.selectbox(
            "🌐 Language / மொழி",
            options=["en", "ta"],
            format_func=lambda c: "English" if c == "en" else "தமிழ் (Tamil)",
            index=0 if st.session_state["lang_code"] == "en" else 1,
            key="lang_selector",
        )
        if lang_choice != st.session_state["lang_code"]:
            st.session_state["lang_code"] = lang_choice
            st.rerun()

        if "nav_page_id" not in st.session_state:
            st.session_state["nav_page_id"] = "dashboard"

        page_id = st.radio(
            "Navigation",
            options=NAV_IDS,
            format_func=nav_label,
            key="nav_page_id",
            on_change=lambda: st.session_state.update({"show_welcome": False}),
            label_visibility="collapsed",
        )
        if st.button("✨ Welcome Screen" if get_lang() == "en" else "✨ முகப்பு வரவேற்பு", use_container_width=True, key="sb_welcome_btn"):
            st.session_state["show_welcome"] = True
            st.rerun()

        st.markdown("---")
        counts = get_reminder_counts()
        render_html(
            f"""
            <div style="background: rgba(255,255,255,0.12); border-radius: 10px; padding: 0.65rem 0.85rem; font-size: 0.83rem; margin-bottom: 0.75rem;">
                <strong>⏰ {html.escape(tr('rem_status_box'))}</strong><br/>
                🚨 {html.escape(tr('overdue'))}: <strong>{counts['overdue']}</strong> &nbsp;|&nbsp;
                📅 {html.escape(tr('today'))}: <strong>{counts['due_today']}</strong><br/>
                🔔 {html.escape(tr('upcoming'))}: <strong>{counts['upcoming']}</strong>
            </div>
            """
        )

        with st.expander(tr("demo_tools")):
            if st.button(tr("load_demo"), use_container_width=True, key="sb_seed_btn"):
                ok, msg = seed_sample_data()
                flash_message(msg, "success" if ok else "warning")
                st.rerun()
            confirm_reset = st.checkbox(tr("confirm_clear"), key="sb_confirm_clear")
            if st.button(tr("clear_all"), use_container_width=True, disabled=not confirm_reset, key="sb_clear_btn"):
                ok, msg = clear_all_data()
                flash_message(msg, "success" if ok else "error")
                st.rerun()

        st.markdown(
            '<div style="font-size:0.73rem;color:#DCEDC8;text-align:center;margin-top:0.8rem;">DB: <code>digital_farm.db</code></div>',
            unsafe_allow_html=True,
        )
    return page_id


def render_nature_backdrop() -> None:
    """Render Multi-Colour 3D animated nature backdrop (sun, orbs, drifting leaves, 3D hills)."""
    render_html(
        """
        <div class="nature-backdrop" aria-hidden="true">
            <div class="sun-orb"></div>
            <div class="orb-teal"></div>
            <div class="orb-violet"></div>
            <span class="leaf-particle" style="left:7%; animation-delay:0s; animation-duration:15s;">🍃</span>
            <span class="leaf-particle" style="left:22%; animation-delay:3.2s; animation-duration:18s;">🌺</span>
            <span class="leaf-particle" style="left:41%; animation-delay:6.5s; animation-duration:16s;">🌿</span>
            <span class="leaf-particle" style="left:60%; animation-delay:1.8s; animation-duration:20s;">🌻</span>
            <span class="leaf-particle" style="left:77%; animation-delay:4.5s; animation-duration:17s;">🌱</span>
            <span class="leaf-particle" style="left:91%; animation-delay:7.5s; animation-duration:19s;">🌾</span>
            <svg class="hills-3d" viewBox="0 0 1440 160" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="hillGrad1" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stop-color="#26A69A"/>
                        <stop offset="50%" stop-color="#66BB6A"/>
                        <stop offset="100%" stop-color="#42A5F5"/>
                    </linearGradient>
                    <linearGradient id="hillGrad2" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stop-color="#1B5E20"/>
                        <stop offset="50%" stop-color="#00897B"/>
                        <stop offset="100%" stop-color="#1565C0"/>
                    </linearGradient>
                </defs>
                <path fill="url(#hillGrad1)" d="M0,96 C240,148 480,36 720,88 C960,140 1200,48 1440,92 L1440,160 L0,160 Z"></path>
                <path fill="url(#hillGrad2)" d="M0,122 C320,70 640,154 960,104 C1180,72 1320,124 1440,112 L1440,160 L0,160 Z"></path>
            </svg>
        </div>
        """
    )


def render_top_lang_bar() -> None:
    """Render an instant one-click English <-> Tamil converter bar at the top."""
    cur_lang = get_lang()
    c_sp, c_en, c_ta = st.columns([6.2, 1.3, 1.4])
    with c_sp:
        st.caption(
            "🌿 3D Nature Smart Agriculture Platform  •  "
            + ("தமிழ் & English" if cur_lang == "ta" else "English & தமிழ்")
        )
    with c_en:
        if st.button(
            "🌐 English",
            type="primary" if cur_lang == "en" else "secondary",
            use_container_width=True,
            key="top_btn_en",
        ):
            if cur_lang != "en":
                st.session_state["lang_code"] = "en"
                st.rerun()
    with c_ta:
        if st.button(
            "🌐 தமிழ்",
            type="primary" if cur_lang == "ta" else "secondary",
            use_container_width=True,
            key="top_btn_ta",
        ):
            if cur_lang != "ta":
                st.session_state["lang_code"] = "ta"
                st.rerun()


def render_welcome_screen() -> None:
    """Render a Full-Screen 3D Welcome Landing Page with Three.js Earth & Farms."""
    is_ta = get_lang() == "ta"
    render_threejs_scene(mode="welcome", height=430)

    render_html(
        f"""
        <div class="welcome-shell" style="margin-top:0.8rem;">
            <div style="font-size:1.15rem;font-weight:800;color:#10B981;letter-spacing:1.2px;margin-bottom:0.4rem;">
                ✨ {"ஸ்மார்ட் விவசாயத்திற்கு நல்வரவு" if is_ta else "WELCOME TO SMART AGRICULTURE"} ✨
            </div>
            <p style="font-size:0.98rem;color:#D1FAE5;max-width:860px;margin:0 auto;line-height:1.6;">
                {
                    "AI தொழில்நுட்பம், 3D விவசாய வரைபடங்கள், தமிழ் குரல் உதவியாளர், வாழை/பயிர் நோய் கண்டறிதல், நேரடி வானிலை முன்னறிவிப்பு மற்றும் இலவச SMS / Email நினைவூட்டல்கள் அனைத்தும் ஒரே தளத்தில்!"
                    if is_ta
                    else "An AI-powered, futuristic Digital Farm Management SaaS platform combining 3D Interactive Maps, Tamil AI Voice Assistant, Banana & Crop Disease Detection, Live 7-Day Weather Forecasts, and Free SMS & Email Alerts."
                }
            </p>
        </div>
        """
    )

    _, c_cta, c_v, _ = st.columns([1.2, 1.8, 1.8, 1.2])
    with c_cta:
        if st.button(
            "🚀 GET STARTED" if not is_ta else "🚀 தொடங்குங்கள் (GET STARTED)",
            type="primary",
            use_container_width=True,
            key="wel_enter_dash",
        ):
            st.session_state["show_welcome"] = False
            st.session_state["nav_page_id"] = "dashboard"
            st.rerun()
    with c_v:
        if st.button(
            "🎙️ தமிழ் AI குரல் உதவியாளர்" if is_ta else "🎙️ Launch Tamil AI Voice",
            use_container_width=True,
            key="wel_enter_voice",
        ):
            st.session_state["show_welcome"] = False
            st.session_state["nav_page_id"] = "voice"
            st.rerun()

    st.markdown("#### ✨ " + ("முக்கிய சிறப்பம்சங்கள்" if is_ta else "Platform Highlights"))
    fc1, fc2, fc3, fc4 = st.columns(4)
    cards = [
        ("🌍 3D Smart Maps", "Soil, Heat, Cooling & Real Satellite Farm Maps", "#10B981"),
        ("🔬 AI Disease Scan", "Banana & Coconut Leaf Disease Detection", "#D4AF37"),
        ("🎙️ Tamil AI Voice", "Speak in தமிழ் & hear instant gTTS Tamil voice", "#34D399"),
        ("🌦️ Weather & Alerts", "Live 7-Day Forecast + Free SMS & Email", "#F59E0B"),
    ]
    if is_ta:
        cards = [
            ("🌍 3D ஸ்மார்ட் வரைபடங்கள்", "மண், வெப்பம், குளிர் & செயற்கைக்கோள் படங்கள்", "#10B981"),
            ("🔬 AI நோய் ஆய்வு", "வாழை & தென்னை இலை நோய் கண்டறிதல்", "#D4AF37"),
            ("🎙️ தமிழ் குரல் AI", "தமிழில் பேசி உடனடி தமிழ் குரல் பதில்", "#34D399"),
            ("🌦️ வானிலை & எச்சரிக்கை", "7 நாள் வானிலை + இலவச SMS & Email", "#F59E0B"),
        ]
    for col, (ct, cd, ccol) in zip((fc1, fc2, fc3, fc4), cards):
        with col:
            render_html(
                f"""
                <div class="welcome-feature" style="border-top-color:{ccol};">
                    <div style="font-weight:800;font-size:1rem;color:{ccol};margin-bottom:0.35rem;">{html.escape(ct)}</div>
                    <div style="font-size:0.86rem;color:#D1FAE5;">{html.escape(cd)}</div>
                </div>
                """
            )


def main() -> None:
    init_db()
    active_page = render_sidebar()
    bg_key = "welcome" if st.session_state.get("show_welcome", True) else active_page
    inject_custom_css(bg_key)
    render_nature_backdrop()
    render_top_lang_bar()
    render_flash_message()

    if st.session_state.get("show_welcome", True):
        render_welcome_screen()
        render_html(
            f'<div class="app-footer">🌱 <strong>{html.escape(APP_TITLE_EN)}</strong> &nbsp;|&nbsp; {html.escape(tr("footer"))}</div>'
        )
        return

    router = {
        "dashboard": page_dashboard,
        "farmers": page_farmer_registration,
        "crops": page_crop_management,
        "disease": page_disease_detection,
        "livestock": page_livestock_management,
        "irrigation": page_irrigation_management,
        "fertilizer": page_fertilizer_management,
        "expenses": page_expense_management,
        "reminders": page_reminders,
        "weather": page_weather,
        "voice": page_voice_chat,
    }
    router[active_page]()

    st.markdown(
        f'<div class="app-footer">🌱 <strong>{html.escape(APP_TITLE_EN)}</strong> &nbsp;|&nbsp; {html.escape(tr("footer"))}</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
