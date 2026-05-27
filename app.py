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
