# app.py
# ------------------------------------------------------
# AI Symptom Checker (Modern UI + Modern Layout)
# Not medical advice. For demo/education only.
# ------------------------------------------------------

import streamlit as st
from collections import defaultdict
from fpdf import FPDF
import tempfile
from io import BytesIO
st.set_page_config(page_title="Symptom Checker", page_icon="🩺", layout="wide")


# -------------------- STYLES --------------------
st.markdown("""
<style>
.card {
    background-color: #3AC059;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    margin-bottom: 15px;
}
h1, h2, h3 {
    color: #2C3E50;
}
.sidebar .st-expander {
    background-color: #EAEAEA;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)

# -------------------- SAFETY DISCLAIMER --------------------
st.markdown(
    """
    <div style="background-color:#E74C3C;padding:12px;border-radius:10px;color:white;text-align:center">
    <b>⚠️ Disclaimer:</b> This tool is for <b>educational/demo purposes only</b> and <b>NOT</b> medical advice.<br>
    Seek immediate care if you have <b>chest pain</b> or <b>severe shortness of breath</b>.
    </div>
    """,
    unsafe_allow_html=True
)

# -------------------- SYMPTOMS --------------------
SYMPTOMS = {
    "fever": {"label": "🌡 Fever", "syn": ["fever", "high temperature", "temperature"]},
    "cough": {"label": "🤧 Cough (any)", "syn": ["cough"]},
    "dry_cough": {"label": "😮‍💨 Dry Cough", "syn": ["dry cough", "dry-cough"]},
    "runny_nose": {"label": "🤧 Runny Nose", "syn": ["runny nose", "nasal discharge", "cold"]},
    "sneezing": {"label": "🤧 Sneezing", "syn": ["sneeze", "sneezing"]},
    "sore_throat": {"label": "😖 Sore Throat", "syn": ["sore throat", "throat pain"]},
    "headache": {"label": "🤯 Headache", "syn": ["headache", "head pain"]},
    "body_ache": {"label": "💪 Body Ache", "syn": ["body pain", "muscle pain", "body ache", "myalgia"]},
    "fatigue": {"label": "😴 Fatigue / Tiredness", "syn": ["fatigue", "tired", "tiredness", "exhausted"]},
    "shortness_of_breath": {"label": "😤 Shortness of Breath", "syn": ["shortness of breath", "breathless", "dyspnea"]},
    "chest_pain": {"label": "❤️ Chest Pain/Tightness", "syn": ["chest pain", "chest tightness", "pressure chest"]},
    "loss_of_smell": {"label": "👃 Loss of Smell", "syn": ["loss of smell", "anosmia"]},
    "nausea": {"label": "🤢 Nausea", "syn": ["nausea", "queasy"]},
    "vomiting": {"label": "🤮 Vomiting", "syn": ["vomit", "vomiting"]},
    "diarrhea": {"label": "🚽 Diarrhea", "syn": ["diarrhea", "loose motion"]},
    "abdominal_pain": {"label": "🤰 Abdominal Pain", "syn": ["stomach pain", "abdominal pain", "tummy pain"]},
    "burning_urination": {"label": "🔥 Burning while Urinating", "syn": ["burning urination", "burning micturition"]},
    "frequent_urination": {"label": "🚻 Frequent Urination", "syn": ["frequent urination", "urinate often"]},
    "back_pain": {"label": "🦴 Back Pain", "syn": ["back pain", "lower back pain"]},
    "light_sensitivity": {"label": "💡 Light Sensitivity", "syn": ["photophobia", "light sensitivity"]},
    "eye_pain": {"label": "👁 Eye Pain", "syn": ["eye pain", "pain in eye"]},
    "heartburn": {"label": "🔥 Heartburn", "syn": ["heartburn", "acidity"]},
    "acidic_taste": {"label": "🍋 Acidic/Sour Taste", "syn": ["acidic taste", "sour taste"]},
}

PHRASE_TO_KEY = {phrase.lower(): k for k, meta in SYMPTOMS.items() for phrase in meta["syn"]}

# -------------------- CONDITIONS --------------------
CONDITIONS = [
    # Existing conditions
    {
        "name": "Common Cold",
        "core": {"runny_nose", "sneezing"},
        "common": {"sore_throat", "cough", "headache", "fatigue"},
        "exclude": {"high_fever", "shortness_of_breath", "chest_pain"},
        "advice": "Rest, warm fluids, saline gargles.",
        "specialist": "General Physician",
        "medicines": "Paracetamol for fever, saline nasal spray",
        "tests": "No tests usually needed unless symptoms persist",
    },
    {
        "name": "Influenza (Flu)",
        "core": {"fever", "body_ache"},
        "common": {"cough", "sore_throat", "fatigue", "headache"},
        "exclude": {"chest_pain"},
        "advice": "Hydration, rest; see a doctor if fever persists.",
        "specialist": "General Physician",
        "medicines": "Paracetamol for fever, cough syrup for relief",
        "tests": "Rapid influenza diagnostic test (RIDT) if needed",
    },
    {
        "name": "COVID-like Illness",
        "core": {"fever", "dry_cough", "loss_of_smell"},
        "common": {"fatigue", "sore_throat", "headache", "shortness_of_breath"},
        "exclude": set(),
        "advice": "Consider testing & isolation.",
        "specialist": "General Physician / Pulmonologist",
        "medicines": "Paracetamol for fever, hydration, rest",
        "tests": "RT-PCR COVID-19 test, oxygen saturation monitoring",
    },
    {
        "name": "Migraine",
        "core": {"headache", "light_sensitivity"},
        "common": {"nausea", "eye_pain", "fatigue"},
        "exclude": {"fever"},
        "advice": "Dark room rest; track triggers.",
        "specialist": "Neurologist",
        "medicines": "OTC pain relievers like ibuprofen",
        "tests": "No tests unless unusual symptoms; MRI if persistent",
    },
    {
        "name": "Acid Reflux (GERD)",
        "core": {"heartburn"},
        "common": {"acidic_taste", "abdominal_pain"},
        "exclude": {"chest_pain"},
        "advice": "Avoid spicy/oily foods; small meals.",
        "specialist": "Gastroenterologist",
        "medicines": "Antacids, proton pump inhibitors (PPI)",
        "tests": "Endoscopy if persistent; pH monitoring",
    },
    # New conditions
    {
        "name": "Urinary Tract Infection (UTI)",
        "core": {"burning_urination"},
        "common": {"frequent_urination", "lower_abdominal_pain", "fatigue"},
        "exclude": {"fever", "chest_pain"},
        "advice": "Hydrate well; seek antibiotics from a doctor.",
        "specialist": "Urologist / General Physician",
        "medicines": "Antibiotics prescribed by doctor, pain relief",
        "tests": "Urine analysis, culture & sensitivity",
    },
    {
        "name": "Gastroenteritis (Stomach Flu)",
        "core": {"diarrhea", "vomiting"},
        "common": {"abdominal_pain", "nausea", "fever"},
        "exclude": {"chest_pain", "shortness_of_breath"},
        "advice": "Hydration, bland diet, rest.",
        "specialist": "General Physician",
        "medicines": "Oral rehydration salts (ORS), anti-nausea medication",
        "tests": "Stool test if persistent",
    },
    {
        "name": "Allergic Rhinitis",
        "core": {"sneezing", "runny_nose"},
        "common": {"itchy_eyes", "cough", "fatigue"},
        "exclude": {"fever"},
        "advice": "Avoid allergens; antihistamines may help.",
        "specialist": "Allergist / ENT Specialist",
        "medicines": "Antihistamines, nasal sprays",
        "tests": "Allergy testing if needed",
    },
    {
        "name": "Tension Headache",
        "core": {"headache"},
        "common": {"neck_pain", "fatigue", "eye_pain"},
        "exclude": {"fever", "chest_pain"},
        "advice": "Rest, hydration, stress management.",
        "specialist": "Neurologist / General Physician",
        "medicines": "OTC pain relievers like acetaminophen",
        "tests": "No tests usually needed",
    },
    {
        "name": "Indigestion / Dyspepsia",
        "core": {"abdominal_pain", "acidic_taste"},
        "common": {"heartburn", "nausea"},
        "exclude": {"chest_pain"},
        "advice": "Avoid overeating, spicy food; eat smaller meals.",
        "specialist": "Gastroenterologist",
        "medicines": "Antacids, proton pump inhibitors (PPI)",
        "tests": "Endoscopy if persistent",
    }
]



RED_FLAGS = {"chest_pain", "shortness_of_breath"}

# -------------------- FUNCTIONS --------------------
def parse_free_text_to_symptoms(text: str):
    return {key for phrase, key in PHRASE_TO_KEY.items() if phrase in text.lower()}

def score_condition(selected):
    results = []
    for cond in CONDITIONS:
        core_hits = len(cond["core"] & selected)
        common_hits = len(cond["common"] & selected)
        exclude_hits = len(cond["exclude"] & selected)
        numerator = 2*core_hits + 1*common_hits - 1*exclude_hits
        denominator = max(1, 2*len(cond["core"]) + 1*len(cond["common"]))
        score = max(0, numerator) / denominator * 100
        results.append((cond["name"], round(score,1), cond["advice"], cond["specialist"], cond["medicines"], cond["tests"]))
    return sorted(results, key=lambda x: x[1], reverse=True)

# -------------------- UI --------------------
st.markdown("<h1 style='text-align:center;color:#2980B9'>🩺 AI Symptom Checker</h1>", unsafe_allow_html=True)
st.caption("Beginner-friendly, rule-based demo. Not medical advice.")

# -------------------- SIDEBAR --------------------
with st.sidebar:
    with st.expander("🧍 Patient Details", expanded=True):
        name = st.text_input("Patient Name", "")
        age = st.number_input("Age", min_value=0, max_value=120, value=25)
        gender = st.selectbox("Gender", ["Prefer not to say", "Female", "Male", "Other"])

    with st.expander("📋 Symptom Input", expanded=True):
        mode = st.radio("Input Mode:", ["Checklist", "Free text"], index=0)
        if mode=="Checklist":
            options = [SYMPTOMS[k]["label"] for k in SYMPTOMS]
            label_to_key = {v["label"]: k for k, v in SYMPTOMS.items()}
            chosen_labels = st.multiselect("Select symptoms:", options)
            selected = {label_to_key[lbl] for lbl in chosen_labels}
        else:
            text = st.text_area("Describe your symptoms")
            selected = parse_free_text_to_symptoms(text)

# -------------------- MAIN --------------------
col1, col2 = st.columns([1.2, 1.5])

with col1:
    if selected:
        st.markdown(f"<div class='card'><b>Detected Symptoms:</b> {', '.join(SYMPTOMS[s]['label'] for s in selected)}</div>", unsafe_allow_html=True)
    else:
        st.info("Select or type symptoms in the sidebar.")

    if RED_FLAGS & selected:
        st.error("🚨 Urgent symptoms detected! Seek medical care immediately.")

with col2:
    if st.button("🔍 Check Symptoms", use_container_width=True):
        if not selected:
            st.warning("Please select symptoms first.")
        else:
            results = score_condition(selected)
            top = [r for r in results if r[1]>0][:3]
            if not top:
                st.info("No strong matches. Consult a doctor.")
            else:
                for name_cond, score, advice, spec, meds, tests in top:
                    st.markdown(f"<div class='card'><h3>{name_cond} — {score}% match</h3></div>", unsafe_allow_html=True)
                    st.progress(min(100, int(score)))
                    st.write(f"💡 **Next steps:** {advice}")
                    st.write(f"👨‍⚕️ **Suggested specialist:** {spec}")
                    st.write(f"💊 **Possible Medicines (OTC):** {meds}")
                    st.write(f"🧪 **Recommended Tests:** {tests}")
                    st.markdown("---")
                
                best = top[0]
                email_body = f"Hello Doctor,%0D%0AName: {name}%0D%0AAge: {age}%0D%0AGender: {gender}%0D%0ASymptoms: {', '.join(SYMPTOMS[s]['label'] for s in selected)}%0D%0APossible match: {best[0]} ({best[1]}%)."
                st.markdown(f"[📧 Email a doctor](mailto:telemed@example.com?subject=Telemedicine%20Consultation&body={email_body})")


# -------------------- DOWNLOAD PDF --------------------
if selected and 'results' in locals():
    if st.button("📄 Download Report as PDF"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "🩺 AI Symptom Checker Report", ln=True, align="C")
        pdf.ln(5)

        pdf.set_font("Arial", '', 12)
        pdf.cell(0, 10, f"Patient Name: {name}", ln=True)
        pdf.cell(0, 10, f"Age: {age}", ln=True)
        pdf.cell(0, 10, f"Gender: {gender}", ln=True)
        pdf.ln(5)

        pdf.cell(0, 10, "Detected Symptoms:", ln=True)
        pdf.multi_cell(0, 10, ", ".join(SYMPTOMS[s]['label'] for s in selected))
        pdf.ln(5)

        pdf.cell(0, 10, "Top Possible Conditions:", ln=True)
        for idx, (name_cond, score, advice, spec, meds, tests) in enumerate(results[:3], 1):
            pdf.cell(0, 8, f"{idx}. {name_cond} — {score}% match", ln=True)
            pdf.multi_cell(0, 8, f"   Next steps: {advice}\n   Specialist: {spec}\n   Medicines: {meds}\n   Tests: {tests}")
            pdf.ln(2)

        # Save PDF to temp file
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        pdf.output(tmp_file.name)
        tmp_file.close()

        # Streamlit download button
        with open(tmp_file.name, "rb") as f:
            st.download_button(
                label="📥 Download PDF",
                data=f,
                file_name="Symptom_Checker_Report.pdf",
                mime="application/pdf"
            )


st.write("---")
st.caption("© Demo for hackathon — educational only.")
