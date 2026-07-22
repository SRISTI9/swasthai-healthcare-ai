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
