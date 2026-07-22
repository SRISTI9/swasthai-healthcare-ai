<<<<<<< HEAD
from __future__ import annotations

import io
from datetime import date, datetime

import pandas as pd
import plotly.express as px
import streamlit as st

import database as db
from health_info import search_medlineplus

st.set_page_config(page_title="SwasthAI | Your health companion", page_icon="🩺", layout="wide")
db.init_db()

st.markdown("""
<style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {max-width: 1220px; padding-top: 1.7rem; padding-bottom: 3rem;}
    [data-testid="stSidebar"] {background: linear-gradient(180deg, #073B3A 0%, #0A5E5A 100%);}
    [data-testid="stSidebar"] * {color: #F4FFFE !important;}
    [data-testid="stSidebar"] .stRadio label {padding: .38rem .5rem; border-radius: 8px;}
    .hero {background: radial-gradient(circle at 86% 18%, #52E3D4 0, transparent 24%), linear-gradient(110deg, #073B3A, #087B73); border-radius: 24px; padding: 2.2rem 2.4rem; color: white; margin-bottom: 1.4rem; box-shadow: 0 14px 30px rgba(7,59,58,.18);}
    .hero h1 {margin: 0 0 .35rem; color: white; font-size: 2.25rem; letter-spacing: -.04em;}
    .hero p {margin: 0; color: #D6FFFB; font-size: 1.04rem;}
    .eyebrow {text-transform: uppercase; letter-spacing: .12em; font-size: .72rem; font-weight: 700; color: #6B8E8B; margin-bottom: .35rem;}
    .metric-card {background: #fff; border: 1px solid #E1ECEB; border-radius: 17px; padding: 1rem 1.05rem .9rem; min-height: 118px; box-shadow: 0 4px 14px rgba(15, 59, 55, .045);}
    .metric-label {color:#617C79; font-size:.82rem; font-weight:600;}.metric-value {color:#102A2C; font-size:1.8rem; font-weight:750; line-height:1.3; margin:.15rem 0;}.metric-hint {color:#79918E; font-size:.75rem;}
    .section-title {font-size:1.25rem; font-weight:720; color:#153B3B; margin:1.7rem 0 .15rem;}.section-subtitle {color:#6B8582; margin-bottom: .8rem;}
    .med-card {background:#fff; border:1px solid #E1ECEB; border-radius:14px; padding:.85rem 1rem; margin-bottom:.6rem;}
    .tag {display:inline-block; padding:.22rem .55rem; border-radius:999px; background:#E4F8F4; color:#087B73; font-size:.75rem; font-weight:700;}
    .privacy-note {background:#EEF8F7; border-left:4px solid #14B8A6; border-radius:8px; padding:.85rem 1rem; color:#315A57;}
    .stButton > button {border-radius:9px; font-weight:650; border:0; padding:.48rem .9rem;}
    div[data-testid="stForm"] {background:#fff; border:1px solid #E1ECEB; border-radius:16px; padding:1.2rem 1.25rem .55rem;}
    [data-testid="stDataFrame"] {border:1px solid #E1ECEB; border-radius:12px; overflow:hidden;}
</style>
""", unsafe_allow_html=True)

DISCLAIMER = "SwasthAI provides wellness tracking and general health education only. It is not medical advice, diagnosis, treatment, or an emergency service. For urgent symptoms, contact local emergency services or a qualified clinician."
INTERACTIONS = {
    frozenset(("warfarin", "aspirin")): "May increase bleeding risk.",
    frozenset(("warfarin", "ibuprofen")): "May increase bleeding risk.",
    frozenset(("paracetamol", "acetaminophen")): "These are the same medicine; avoid double-dosing.",
    frozenset(("metformin", "alcohol")): "Alcohol can increase the risk of a serious side effect.",
}


def show_notice() -> None:
    st.warning(DISCLAIMER, icon="⚕️")


def hero(title: str, subtitle: str, badge: str = "PERSONAL HEALTH HUB") -> None:
    st.markdown(f"<div class='hero'><div class='eyebrow' style='color:#A9F4EA'>{badge}</div><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)


def metric_card(label: str, value: str, hint: str) -> None:
    st.markdown(f"<div class='metric-card'><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div><div class='metric-hint'>{hint}</div></div>", unsafe_allow_html=True)


def active_meds() -> list[dict]:
    return db.rows("SELECT * FROM medications WHERE active = 1 ORDER BY schedule_time, name")


def metric_frame() -> pd.DataFrame:
    return pd.DataFrame(db.rows("SELECT * FROM metrics ORDER BY recorded_on"))


def dashboard() -> None:
    hero("Good health, one day at a time", "A calm, private place to build healthier routines.")
    show_notice()
    meds = active_meds()
    today = date.today().isoformat()
    logged = db.rows("SELECT medication_id, status FROM medication_logs WHERE taken_on = ?", (today,))
    log_map = {r["medication_id"]: r["status"] for r in logged}
    metrics = metric_frame()
    last = metrics.iloc[-1] if not metrics.empty else None
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("TODAY'S MEDICINES", f"{sum(x['id'] in log_map and log_map[x['id']] == 'Taken' for x in meds)}/{len(meds)}", "logged as taken")
    with c2: metric_card("DAILY STEPS", f"{int(last['steps']):,}" if last is not None and pd.notna(last.steps) else "—", "latest wellness check-in")
    with c3: metric_card("SLEEP", f"{last.sleep_hours:.1f} h" if last is not None and pd.notna(last.sleep_hours) else "—", "latest wellness check-in")
    with c4: metric_card("WATER", f"{last.water_litres:.1f} L" if last is not None and pd.notna(last.water_litres) else "—", "latest wellness check-in")
    st.markdown("<div class='section-title'>Medication check-in</div><div class='section-subtitle'>Mark today's routine to keep your adherence record up to date.</div>", unsafe_allow_html=True)
    if not meds:
        st.info("Add a medication to begin tracking your routine.")
    for med in meds:
        status = log_map.get(med["id"], "Not logged")
        status_tag = "✓ Taken" if status == "Taken" else ("Skipped" if status == "Skipped" else "Due today")
        st.markdown(f"<div class='med-card'><b>{med['name']}</b> <span class='tag'>{status_tag}</span><br><span style='color:#6B8582;font-size:.88rem'>{med['dose'] or 'Dose not specified'} · Scheduled {med['schedule_time']}</span></div>", unsafe_allow_html=True)
        cols = st.columns([3, 2, 1, 1])
        cols[0].caption("Update today's status")
        cols[1].caption(f"Current: {status}")
        if cols[2].button("Taken", key=f"take-{med['id']}"):
            db.execute("INSERT OR REPLACE INTO medication_logs (medication_id, taken_on, status) VALUES (?, ?, 'Taken')", (med["id"], today)); st.rerun()
        if cols[3].button("Skip", key=f"skip-{med['id']}"):
            db.execute("INSERT OR REPLACE INTO medication_logs (medication_id, taken_on, status) VALUES (?, ?, 'Skipped')", (med["id"], today)); st.rerun()
    if not metrics.empty:
        st.markdown("<div class='section-title'>Your last 14 days</div><div class='section-subtitle'>A quick view of the patterns you have recorded.</div>", unsafe_allow_html=True)
        plot_data = metrics.tail(14)
        fig = px.line(plot_data, x="recorded_on", y=["steps", "sleep_hours", "water_litres"], markers=True, labels={"value": "Value", "recorded_on": "Date", "variable": "Metric"})
        st.plotly_chart(fig, use_container_width=True)


def medications() -> None:
    hero("Medication tracker", "Keep your schedule organised and make informed, pharmacist-led safety checks.", "MEDICATION MANAGEMENT")
    show_notice()
    with st.form("add_med", clear_on_submit=True):
        st.markdown("#### Add a medication")
        c1, c2, c3 = st.columns(3)
        common = ["Choose or type a medicine", "Paracetamol", "Metformin", "Amlodipine", "Atorvastatin", "Levothyroxine", "Omeprazole", "Amoxicillin", "Other"]
        choice = c1.selectbox("Medication", common)
        name = c1.text_input("Medication name *", placeholder="Type medicine name", disabled=choice not in ("Choose or type a medicine", "Other")) if choice in ("Choose or type a medicine", "Other") else choice
        strength = c2.selectbox("Strength", ["Not specified", "100 mg", "250 mg", "500 mg", "650 mg", "1 g", "5 ml", "10 ml", "Other"])
        dose = c2.text_input("Custom strength", placeholder="e.g., 2.5 mg", disabled=strength != "Other") if strength == "Other" else strength
        timing = c3.selectbox("Routine", ["Once daily", "Morning", "Night", "Twice daily", "Three times daily", "As prescribed"])
        schedule = c3.time_input("Reminder time", value=datetime.strptime("09:00", "%H:%M").time())
        start = st.date_input("Start date", value=date.today())
        notes = st.text_area("Prescription instructions / notes", placeholder="e.g., Take with food — copy only what is written on your prescription")
        if st.form_submit_button("Add medication"):
            if not name.strip() or name == "Choose or type a medicine": st.error("Please choose or enter a medication name.")
            else:
                full_note = f"{timing}. {notes}".strip()
                db.execute("INSERT INTO medications (name, dose, schedule_time, start_date, notes) VALUES (?, ?, ?, ?, ?)", (name.strip(), "" if dose == "Not specified" else dose.strip(), schedule.strftime("%H:%M"), start.isoformat(), full_note))
                st.success("Medication added."); st.rerun()
    meds = active_meds()
    if meds:
        st.markdown("<div class='section-title'>Current medicines</div><div class='section-subtitle'>Your active medication list.</div>", unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(meds)[["name", "dose", "schedule_time", "start_date", "notes"]], use_container_width=True, hide_index=True)
        names = [m["name"] for m in meds]
        st.markdown("<div class='section-title'>Safety screen</div><div class='section-subtitle'>A limited educational screen—not a substitute for a pharmacist.</div>", unsafe_allow_html=True)
        query = st.multiselect("Select medicines, supplements, or alcohol to screen", options=names + ["Aspirin", "Ibuprofen", "Paracetamol", "Acetaminophen", "Alcohol"])
        keys = {x.lower().strip() for x in query}
        warnings = [message for pair, message in INTERACTIONS.items() if pair.issubset(keys)]
        if len(query) > 1:
            if warnings:
                for warning in warnings: st.error(f"Potential interaction: {warning} Ask a pharmacist or clinician before making changes.")
            else: st.info("No match in this small educational screen. This does not prove medicines are safe together—consult a pharmacist.")
        to_stop = st.selectbox("Stop tracking a medicine", ["Select…"] + [f"{m['id']} — {m['name']}" for m in meds])
        if st.button("Stop selected medicine") and to_stop != "Select…":
            db.execute("UPDATE medications SET active = 0 WHERE id = ?", (int(to_stop.split(" — ")[0]),)); st.rerun()


def wellness() -> None:
    hero("Wellness & fitness", "Turn small daily check-ins into a more meaningful view of your wellbeing.", "DAILY WELLNESS")
    st.markdown("<div class='privacy-note'>Enter data manually or import a CSV with: <b>recorded_on, steps, sleep_hours, water_litres, weight_kg, mood, note</b>.</div>", unsafe_allow_html=True)
    st.write("")
    with st.form("metric_form", clear_on_submit=True):
        st.markdown("#### Daily check-in")
        when = st.date_input("Date", value=date.today())
        c1,c2,c3 = st.columns(3)
        steps = c1.number_input("Steps", 0, 100000, 0)
        sleep = c2.number_input("Sleep hours", 0.0, 24.0, 0.0, step=0.5)
        water = c3.number_input("Water (litres)", 0.0, 20.0, 0.0, step=0.1)
        c4,c5 = st.columns(2)
        weight = c4.number_input("Weight (kg)", 0.0, 500.0, 0.0, step=0.1)
        mood_label = c5.select_slider("How are you feeling?", options=["1 · Low", "2 · Below average", "3 · Okay", "4 · Good", "5 · Great"], value="3 · Okay")
        mood = int(mood_label[0])
        note = st.selectbox("Reflection", ["No note", "Felt energetic", "Stressful day", "Took a walk", "Slept poorly", "Ate well", "Other"])
        if st.form_submit_button("Save daily check-in"):
            db.execute("INSERT INTO metrics (recorded_on, steps, sleep_hours, water_litres, weight_kg, mood, note) VALUES (?, ?, ?, ?, ?, ?, ?)", (when.isoformat(), steps or None, sleep or None, water or None, weight or None, mood, None if note == "No note" else note))
            st.success("Check-in saved."); st.rerun()
    upload = st.file_uploader("Import fitness CSV", type="csv")
    if upload and st.button("Import CSV"):
        try:
            incoming = pd.read_csv(upload)
            required = {"recorded_on"}
            if not required.issubset(incoming.columns): raise ValueError("CSV needs a recorded_on column.")
            accepted = [c for c in ["recorded_on", "steps", "sleep_hours", "water_litres", "weight_kg", "mood", "note"] if c in incoming.columns]
            for _, row in incoming[accepted].fillna("").iterrows():
                db.execute("INSERT INTO metrics (recorded_on, steps, sleep_hours, water_litres, weight_kg, mood, note) VALUES (?, ?, ?, ?, ?, ?, ?)", tuple(row.get(x) or None for x in ["recorded_on", "steps", "sleep_hours", "water_litres", "weight_kg", "mood", "note"]))
            st.success(f"Imported {len(incoming)} rows."); st.rerun()
        except Exception as exc: st.error(f"Import failed: {exc}")
    data = metric_frame()
    if not data.empty: st.dataframe(data.sort_values("recorded_on", ascending=False), use_container_width=True, hide_index=True)


def goals() -> None:
    hero("Health goals", "Set a small, realistic target and watch your consistency grow.", "PROGRESS TRACKER")
    with st.form("goal"):
        metric = st.selectbox("Goal", ["Daily steps", "Sleep hours", "Water intake"])
        target = st.number_input("Target", min_value=0.1, value=8000.0)
        unit = {"Daily steps":"steps", "Sleep hours":"hours", "Water intake":"litres"}[metric]
        if st.form_submit_button("Set goal"):
            db.execute("INSERT INTO goals (metric, target, unit) VALUES (?, ?, ?)", (metric, target, unit)); st.success("Goal set."); st.rerun()
    items = db.rows("SELECT * FROM goals WHERE active = 1")
    data = metric_frame()
    latest = data.iloc[-1] if not data.empty else None
    for item in items:
        mapping = {"Daily steps":"steps", "Sleep hours":"sleep_hours", "Water intake":"water_litres"}
        value = float(latest[mapping[item['metric']]]) if latest is not None and pd.notna(latest[mapping[item['metric']]]) else 0
        st.write(f"**{item['metric']}**: {value:g} / {item['target']:g} {item['unit']}")
        st.progress(min(value / item["target"], 1.0))


def learn() -> None:
    hero("Trusted health information", "Explore reliable health education from MedlinePlus, a service of the U.S. National Library of Medicine.", "HEALTH LIBRARY")
    show_notice()
    st.caption("Searches the U.S. National Library of Medicine's MedlinePlus service. Information is general education, not a diagnosis.")
    term = st.text_input("Search a condition, symptom, or medicine", placeholder="e.g., diabetes, asthma, paracetamol")
    if st.button("Search MedlinePlus") and term.strip():
        with st.spinner("Searching reliable health information…"):
            results, error = search_medlineplus(term.strip())
        if error: st.error(error)
        elif not results: st.info("No results found. Try a different term.")
        for item in results:
            st.markdown(f"### [{item['title']}]({item['url']})")
            st.write(item["summary"] or "Open the source for details.")
    st.divider(); st.caption("Source: [MedlinePlus](https://medlineplus.gov/), a service of the U.S. National Library of Medicine.")


def reports_privacy() -> None:
    hero("Reports & privacy", "Your data, your control. Export a summary or remove local demo records whenever you choose.", "YOUR DATA")
    show_notice()
    meds = pd.DataFrame(active_meds()); metrics = metric_frame(); logs = pd.DataFrame(db.rows("SELECT * FROM medication_logs ORDER BY taken_on DESC"))
    output = io.StringIO()
    output.write("SWASTHAI PERSONAL WELLNESS REPORT\nGenerated: " + datetime.now().strftime("%Y-%m-%d %H:%M") + "\n\n")
    output.write("This is a personal tracking summary, not a medical record or medical advice.\n\nMEDICATIONS\n")
    output.write(meds.to_csv(index=False) if not meds.empty else "No active medications.\n")
    output.write("\nWELLNESS METRICS\n" + (metrics.to_csv(index=False) if not metrics.empty else "No records.\n"))
    st.download_button("Download wellness report (.txt)", output.getvalue(), "swasthai-report.txt", "text/plain")
    export = pd.concat([metrics.assign(record_type="metric"), logs.assign(record_type="medication_log")], ignore_index=True, sort=False)
    st.download_button("Export raw tracking data (.csv)", export.to_csv(index=False), "swasthai-data.csv", "text/csv")
    st.subheader("Your privacy")
    st.write("Data is stored only in this app's local SQLite file. Do not enter real patient data in a shared public deployment. A production system requires authentication, encryption, consent controls, secure backups, and a legal/privacy review.")
    confirm = st.checkbox("I understand this permanently removes the demo data stored by this app")
    if st.button("Delete all local data", type="primary", disabled=not confirm):
        db.clear_all(); st.success("All local SwasthAI data was deleted."); st.rerun()


with st.sidebar:
    st.markdown("<div style='font-size:2.5rem'>✦</div><h2 style='margin:0'>SwasthAI</h2><p style='color:#B9E5DF!important;margin-top:0'>Your personal wellbeing companion</p>", unsafe_allow_html=True)
    st.divider()
    page = st.radio("NAVIGATION", ["Dashboard", "Medications", "Wellness", "Goals", "Health library", "Reports & privacy"], label_visibility="visible")
    st.divider(); st.caption("Educational wellness tracker · Track A")

{"Dashboard": dashboard, "Medications": medications, "Wellness": wellness, "Goals": goals, "Health library": learn, "Reports & privacy": reports_privacy}[page]()
=======
import gradio as gr
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from groq import Groq
from fpdf import FPDF
from datetime import datetime, date
import speech_recognition as sr
from gtts import gTTS
import os

# =====================================
# API SETUP
# =====================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(
    api_key=GROQ_API_KEY
)

# =====================================
# DATABASE
# =====================================

DB_NAME = "healthcare.db"

def get_connection():

    return sqlite3.connect(
        DB_NAME,
        check_same_thread=False
    )

conn = get_connection()

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    dosage TEXT,
    timing TEXT,
    status TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS fitness_tracker (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    steps INTEGER,
    water REAL,
    sleep REAL,
    calories INTEGER,
    date TEXT
)
""")

conn.commit()
conn.close()

# =====================================
# MEDICATION FUNCTIONS
# =====================================

def add_medication(name, dosage, timing):

    conn = get_connection()

    conn.execute(
        """
        INSERT INTO medications
        (name, dosage, timing, status)
        VALUES (?, ?, ?, ?)
        """,
        (name, dosage, timing, "Pending")
    )

    conn.commit()
    conn.close()

    return "✅ Medication added successfully"

def view_medications():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM medications",
        conn
    )

    conn.close()

    return df

def mark_taken(med_id):

    conn = get_connection()

    conn.execute(
        """
        UPDATE medications
        SET status='Taken'
        WHERE id=?
        """,
        (med_id,)
    )

    conn.commit()
    conn.close()

    return "✅ Medication marked as Taken"

# =====================================
# FITNESS FUNCTIONS
# =====================================

def add_fitness(date_value, steps, water, sleep, calories):

    conn = get_connection()

    conn.execute(
        """
        INSERT INTO fitness_tracker
        (steps, water, sleep, calories, date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            int(steps),
            float(water),
            float(sleep),
            int(calories),
            str(date_value)
        )
    )

    conn.commit()
    conn.close()

    return "✅ Fitness data saved successfully"

def view_fitness():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM fitness_tracker",
        conn
    )

    conn.close()

    if not df.empty:

        df["date"] = df["date"].astype(str)

    return df

# =====================================
# BMI
# =====================================

def calculate_bmi(weight, height):

    bmi = weight / ((height / 100) ** 2)

    if bmi < 18.5:
        status = "Underweight"
    elif bmi < 25:
        status = "Normal"
    elif bmi < 30:
        status = "Overweight"
    else:
        status = "Obese"

    return f"✅ BMI: {round(bmi,2)} | Health Status: {status}"

# =====================================
# AI ASSISTANT
# =====================================

DISCLAIMER = """
This assistant provides informational healthcare guidance only.
Consult licensed medical professionals for diagnosis and treatment.
"""

def health_chatbot(question):

    try:

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": DISCLAIMER
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        )

        return response.choices[0].message.content

    except Exception as e:

        return str(e)

# =====================================
# VOICE ASSISTANT
# =====================================

def voice_health_assistant(audio):

    try:

        recognizer = sr.Recognizer()

        with sr.AudioFile(audio) as source:

            audio_data = recognizer.record(source)

        question = recognizer.recognize_google(audio_data)

        ai_response = health_chatbot(question)

        tts = gTTS(ai_response)

        output_audio = "response.mp3"

        tts.save(output_audio)

        return question, ai_response, output_audio

    except Exception as e:

        return "", str(e), None

# =====================================
# AI INSIGHTS
# =====================================

def generate_health_insights():

    return """

✅ Drink 2-3L water daily
✅ Sleep at least 7-8 hours
✅ Maintain regular physical activity
✅ Follow medication schedules properly
✅ Include protein and fiber rich foods
✅ Reduce excessive sugar and processed foods
✅ Practice stress management regularly

"""

# =====================================
# INDIAN DIET RECOMMENDATIONS
# =====================================

def indian_diet_recommendation(goal, diet_type):

    return f"""

🍛 HEALTH GOAL: {goal}

🥗 DIET TYPE: {diet_type}

━━━━━━━━━━━━━━━━━━

🍳 BREAKFAST
• Oats / Eggs
• Banana
• Green Tea

Calories: ~350 kcal

━━━━━━━━━━━━━━━━━━

🍚 LUNCH
• Rice / Chapati
• Dal / Chicken
• Salad

Calories: ~600 kcal

━━━━━━━━━━━━━━━━━━

🍲 DINNER
• Soup
• Paneer / Fish
• Vegetables

Calories: ~450 kcal

━━━━━━━━━━━━━━━━━━

📊 DAILY NUTRITION

Protein: 85g
Carbs: 160g
Fiber: 30g
Fats: 45g

━━━━━━━━━━━━━━━━━━

💡 HEALTH TIP
Maintain hydration and consistent sleep for better recovery.

"""

# =====================================
# CHARTS
# =====================================

def medication_chart():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM medications",
        conn
    )

    conn.close()

    if df.empty:

        return go.Figure()

    fig = px.histogram(
        df,
        x="status",
        color="status",
        title="Medication Status Analytics"
    )

    return fig

def fitness_chart():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT * FROM fitness_tracker",
        conn
    )

    conn.close()

    if df.empty:

        return go.Figure()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["steps"],
            mode="lines+markers",
            name="Steps"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["water"],
            mode="lines+markers",
            name="Water Intake"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["sleep"],
            mode="lines+markers",
            name="Sleep Hours"
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["calories"],
            mode="lines+markers",
            name="Calories Burned"
        )
    )

    fig.update_layout(
        title="Fitness Analytics Dashboard",
        height=500
    )

    return fig

# =====================================
# PDF REPORT
# =====================================

def generate_pdf():

    pdf = FPDF()

    pdf.add_page()

    pdf.set_font("Arial", size=18)

    pdf.cell(
        200,
        10,
        txt="SwasthAI Healthcare Report",
        ln=True
    )

    pdf.ln(10)

    pdf.set_font("Arial", size=12)

    pdf.multi_cell(
        0,
        10,
        txt="""
This report contains healthcare monitoring data generated using SwasthAI.
Always consult healthcare professionals for medical advice.
"""
    )

    filename = "health_report.pdf"

    pdf.output(filename)

    return filename

# =====================================
# DASHBOARD STATS
# =====================================

def get_stats():

    conn = get_connection()

    med_df = pd.read_sql_query(
        "SELECT * FROM medications",
        conn
    )

    fit_df = pd.read_sql_query(
        "SELECT * FROM fitness_tracker",
        conn
    )

    conn.close()

    total_meds = len(med_df)

    total_fit = len(fit_df)

    taken = 0

    if not med_df.empty:

        taken = len(
            med_df[
                med_df["status"] == "Taken"
            ]
        )

    return f"""

    <div style='display:flex;
                gap:20px;
                justify-content:center;
                margin-bottom:20px;'>

        <div style='background:white;
                    padding:20px;
                    border-radius:15px;
                    width:220px;
                    text-align:center;
                    box-shadow:0 4px 12px rgba(0,0,0,0.05);'>

            <h2>{total_meds}</h2>
            <p>Total Medications</p>

        </div>

        <div style='background:white;
                    padding:20px;
                    border-radius:15px;
                    width:220px;
                    text-align:center;
                    box-shadow:0 4px 12px rgba(0,0,0,0.05);'>

            <h2>{taken}</h2>
            <p>Medicines Taken</p>

        </div>

        <div style='background:white;
                    padding:20px;
                    border-radius:15px;
                    width:220px;
                    text-align:center;
                    box-shadow:0 4px 12px rgba(0,0,0,0.05);'>

            <h2>{total_fit}</h2>
            <p>Fitness Entries</p>

        </div>

    </div>

    """

# =====================================
# UI
# =====================================

custom_css = """

.gradio-container {
    background: #f1f5f9;
    font-family: 'Segoe UI', sans-serif;
}

.main-title {
    text-align:center;
    font-size:58px;
    font-weight:800;
    color:#2563eb;
    margin-top:10px;
}

.subtitle {
    text-align:center;
    color:#64748b;
    font-size:20px;
    margin-bottom:25px;
}

footer {
    visibility:hidden;
}

"""

with gr.Blocks(
    theme=gr.themes.Soft(
        primary_hue="blue"
    ),
    css=custom_css,
    title="SwasthAI Healthcare Suite"
) as demo:

    gr.HTML("""

    <div style='padding:20px;'>

        <div class='main-title'>
            🩺 SwasthAI
        </div>

        <div class='subtitle'>
            Smart AI Powered Healthcare Monitoring Assistant
        </div>

    </div>

    """)

    dashboard_html = gr.HTML()

    demo.load(
        fn=get_stats,
        outputs=dashboard_html
    )

    gr.Markdown("---")

    with gr.Tabs():

        # =====================================
        # MEDICATION TRACKER
        # =====================================

        with gr.Tab("💊 Medication Tracker"):

            with gr.Row():

                with gr.Column():

                    gr.Markdown("## Add Medication")

                    med_name = gr.Dropdown(
                        choices=[
                            "Paracetamol",
                            "Dolo 650",
                            "Crocin",
                            "Azithromycin",
                            "Amoxicillin",
                            "Cetirizine",
                            "Vitamin D",
                            "Ibuprofen",
                            "Metformin"
                        ],
                        label="Medicine Name",
                        value="Paracetamol",
                        allow_custom_value=True
                    )

                    med_dosage = gr.Dropdown(
                        choices=[
                            "250 mg",
                            "500 mg",
                            "650 mg",
                            "1 tablet",
                            "2 tablets"
                        ],
                        label="Dosage",
                        value="500 mg",
                        allow_custom_value=True
                    )

                    med_timing = gr.Dropdown(
                        choices=[
                            "Morning",
                            "Afternoon",
                            "Evening",
                            "Night",
                            "Before Food",
                            "After Food"
                        ],
                        label="Timing",
                        value="Morning"
                    )

                    add_med_btn = gr.Button(
                        "Add Medication",
                        variant="primary"
                    )

                    med_status = gr.Textbox(
                        label="Status"
                    )

                with gr.Column():

                    gr.Markdown("## Medication Records")

                    med_table = gr.Dataframe(
                        interactive=False
                    )

                    refresh_med_btn = gr.Button(
                        "Refresh Records"
                    )

                    mark_id = gr.Number(
                        label="Medicine ID",
                        precision=0
                    )

                    mark_btn = gr.Button(
                        "Mark as Taken"
                    )

                    mark_output = gr.Textbox(
                        label="Update"
                    )

            add_med_btn.click(
                fn=add_medication,
                inputs=[
                    med_name,
                    med_dosage,
                    med_timing
                ],
                outputs=med_status
            )

            refresh_med_btn.click(
                fn=view_medications,
                outputs=med_table
            )

            mark_btn.click(
                fn=mark_taken,
                inputs=mark_id,
                outputs=mark_output
            )

        # =====================================
        # FITNESS TRACKER
        # =====================================

        with gr.Tab("🏃 Fitness Tracker"):

            with gr.Row():

                with gr.Column():

                    gr.Markdown("## Daily Fitness Entry")

                    fitness_date = gr.Textbox(
                        label="Date (YYYY-MM-DD)",
                        value=str(date.today())
                    )

                    steps = gr.Dropdown(
                        choices=[
                            "2000",
                            "4000",
                            "5000",
                            "7000",
                            "10000",
                            "12000"
                        ],
                        value="5000",
                        label="Daily Steps",
                        allow_custom_value=True
                    )

                    water = gr.Dropdown(
                        choices=[
                            "1",
                            "1.5",
                            "2",
                            "2.5",
                            "3",
                            "4"
                        ],
                        value="2",
                        label="Water Intake (Litres)",
                        allow_custom_value=True
                    )

                    sleep = gr.Dropdown(
                        choices=[
                            "5",
                            "6",
                            "7",
                            "8",
                            "9",
                            "10"
                        ],
                        value="8",
                        label="Sleep Hours",
                        allow_custom_value=True
                    )

                    calories = gr.Dropdown(
                        choices=[
                            "200",
                            "300",
                            "500",
                            "700",
                            "1000"
                        ],
                        value="300",
                        label="Calories Burned",
                        allow_custom_value=True
                    )

                    add_fit_btn = gr.Button(
                        "Save Fitness Data",
                        variant="primary"
                    )

                    fit_status = gr.Textbox(
                        label="Status"
                    )

                with gr.Column():

                    gr.Markdown("## Fitness Records")

                    fit_table = gr.Dataframe(
                        interactive=False
                    )

                    refresh_fit_btn = gr.Button(
                        "Refresh Fitness Data"
                    )

            add_fit_btn.click(
                fn=add_fitness,
                inputs=[
                    fitness_date,
                    steps,
                    water,
                    sleep,
                    calories
                ],
                outputs=fit_status
            )

            refresh_fit_btn.click(
                fn=view_fitness,
                outputs=fit_table
            )

        # =====================================
        # BMI
        # =====================================

        with gr.Tab("⚖️ BMI Calculator"):

            gr.Markdown("## BMI Health Analyzer")

            with gr.Row():

                weight = gr.Number(
                    label="Weight (kg)",
                    value=60
                )

                height = gr.Number(
                    label="Height (cm)",
                    value=170
                )

            bmi_btn = gr.Button(
                "Calculate BMI",
                variant="primary"
            )

            bmi_result = gr.Textbox(
                label="BMI Result"
            )

            bmi_btn.click(
                fn=calculate_bmi,
                inputs=[
                    weight,
                    height
                ],
                outputs=bmi_result
            )

        # =====================================
        # AI ASSISTANT
        # =====================================

        with gr.Tab("🤖 AI Assistant"):

            gr.Markdown("## Ask SwasthAI")

            chatbot_input = gr.Textbox(
                label="Health Question",
                lines=3
            )

            chatbot_btn = gr.Button(
                "Ask AI Assistant",
                variant="primary"
            )

            chatbot_output = gr.Textbox(
                lines=12,
                label="AI Response"
            )

            chatbot_btn.click(
                fn=health_chatbot,
                inputs=chatbot_input,
                outputs=chatbot_output
            )

        # =====================================
        # VOICE ASSISTANT
        # =====================================

        with gr.Tab("🎤 Voice Assistant"):

            gr.Markdown("## Speak With SwasthAI")

            audio_input = gr.Audio(
                sources=["microphone"],
                type="filepath"
            )

            voice_btn = gr.Button(
                "Process Voice Query",
                variant="primary"
            )

            detected_text = gr.Textbox(
                label="Detected Speech"
            )

            voice_response = gr.Textbox(
                lines=10,
                label="AI Response"
            )

            audio_output = gr.Audio(
                label="Voice Output"
            )

            voice_btn.click(
                fn=voice_health_assistant,
                inputs=audio_input,
                outputs=[
                    detected_text,
                    voice_response,
                    audio_output
                ]
            )

        # =====================================
        # AI INSIGHTS
        # =====================================

        with gr.Tab("🧠 AI Insights"):

            insight_btn = gr.Button(
                "Generate AI Insights",
                variant="primary"
            )

            insight_output = gr.Textbox(
                lines=12,
                label="Insights"
            )

            insight_btn.click(
                fn=generate_health_insights,
                outputs=insight_output
            )

        # =====================================
        # INDIAN DIET
        # =====================================

        with gr.Tab("🍛 Indian Diet"):

            diet_goal = gr.Dropdown(
                choices=[
                    "Weight Loss",
                    "Weight Gain",
                    "Muscle Gain",
                    "Fat Loss",
                    "PCOS",
                    "Diabetes",
                    "Heart Health",
                    "High Protein",
                    "Immunity Boost",
                    "Healthy Skin"
                ],
                label="Health Goal",
                value="Weight Loss"
            )

            diet_type = gr.Radio(
                choices=[
                    "Vegetarian",
                    "Non-Vegetarian"
                ],
                value="Vegetarian",
                label="Diet Preference"
            )

            diet_btn = gr.Button(
                "Get Diet Recommendation",
                variant="primary"
            )

            diet_output = gr.Textbox(
                lines=18,
                label="Diet Plan"
            )

            diet_btn.click(
                fn=indian_diet_recommendation,
                inputs=[
                    diet_goal,
                    diet_type
                ],
                outputs=diet_output
            )

        # =====================================
        # ANALYTICS
        # =====================================

        with gr.Tab("📊 Analytics"):

            gr.Markdown("## Medication Analytics")

            med_chart = gr.Plot()

            med_chart_btn = gr.Button(
                "Generate Medication Chart"
            )

            med_chart_btn.click(
                fn=medication_chart,
                outputs=med_chart
            )

            gr.Markdown("## Fitness Analytics")

            fit_chart = gr.Plot()

            fit_chart_btn = gr.Button(
                "Generate Fitness Chart"
            )

            fit_chart_btn.click(
                fn=fitness_chart,
                outputs=fit_chart
            )

        # =====================================
        # PDF REPORT
        # =====================================

        with gr.Tab("📄 Export Report"):

            gr.Markdown("## Download Health Report")

            pdf_btn = gr.Button(
                "Generate PDF Report",
                variant="primary"
            )

            pdf_output = gr.File()

            pdf_btn.click(
                fn=generate_pdf,
                outputs=pdf_output
            )

    gr.Markdown("""

    ---

    ⚠️ Disclaimer:
    SwasthAI provides informational healthcare assistance only.
    Consult licensed medical professionals for proper diagnosis.

    """)

demo.queue().launch(
    server_name="0.0.0.0",
    server_port=7860
)
>>>>>>> bf36464a49dd0bbb33a45c67e1a86c0dae6793d7
