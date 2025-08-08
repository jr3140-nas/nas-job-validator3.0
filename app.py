import streamlit as st
from PyPDF2 import PdfReader
import tempfile
import os
import math

# ----------------------------
# Checklist Logic Definitions
# ----------------------------

def evaluate_packet(text: str):
    checklist = [
        ("4.1 Work Request Conversion", any(term in text for term in ["Follow-Up", "Work Request"]),
         "No indication this is a follow-up or whether it stemmed from PdM/PM activity."),

        ("4.2 Perform Job Scope", any(term in text.lower() for term in ["planner notes", "site visit"]),
         "No planner notes, no indication of site visit, no use of historical WOs."),

        ("4.3 Plan for 3 Job Stages", all(stage in text for stage in ["Before Task", "Replace", "After Task"]),
         "Only one labor line provided. No clear Before/After task segmentation."),

        ("4.4 Technician Instructions", any(verb in text.lower() for verb in ["remove", "install", "drain", "verify", "test"]),
         "Minimal or missing task instructions. No steps, sequencing, or technical detail."),

        ("4.5 Add Labor Estimate", any(term in text.lower() for term in ["crew size", "duration"]),
         "No crew size or labor duration listed."),

        ("4.6 Add Parts/Tools/Materials", any(term in text.lower() for term in ["tool", "part", "material"]),
         "Tools, materials, or parts not listed beyond basic part info."),

        ("4.7 Safety Planning", any(term in text.lower() for term in ["loto", "ppe", "hazard", "permit"]),
         "Mentions safety vaguely. Missing details on LOTO, PPE, hazards, or permits."),

        ("4.8 Job Packet Print Completeness", len(text) > 500,
         "Packet appears incomplete or too brief. Structure is there but content lacking.")
    ]

    score = sum(1 for _, passed, _ in checklist if passed)
    percentage = round((score / len(checklist)) * 100, 1)
    return checklist, score, percentage

# ------------------
# Streamlit UI Setup
# ------------------

st.set_page_config(page_title="Job Packet Validator", layout="wide")
st.title("📋 Corrective Job Packet Quality Validator")

uploaded_files = st.file_uploader("Upload one or more job packet PDFs", type="pdf", accept_multiple_files=True)

if uploaded_files:
    for uploaded_file in uploaded_files:
        st.markdown("---")
        st.subheader(f"📄 Review for: `{uploaded_file.name}`")

        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(uploaded_file.read())
            tmp_path = tmp_file.name

        try:
            reader = PdfReader(tmp_path)
            full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            checklist, score, percentage = evaluate_packet(full_text)

            st.metric("Checklist Score", f"{score} / 8")
            st.metric("Score %", f"{percentage}%")

            if score >= 6:
                st.success("✅ Job packet is well planned.")
            elif score >= 4:
                st.warning("⚠️ Partial plan — improvements recommended.")
            else:
                st.error("❌ Poor plan — major gaps in planning.")

            st.markdown("### 📊 Detailed Checklist Results")
            table_data = "| Checklist Section | Pass/Fail | Findings |\n|--------------------|-----------|----------|"

            for section, passed, note in checklist:
                status = "✅ PASS" if passed else ("⚠️ PARTIAL" if "no" not in note.lower() else "❌ FAIL")
                table_data += f"\n| {section} | {status} | {note} |"

            st.markdown(table_data)

            st.markdown("### 🛠️ Recommendations to Improve Planning Quality")
            recommendations = {
                "4.2": "Add planner observations, photos from job site, and job history.",
                "4.3": "Separate work into Pre-Task (e.g., isolating power), Main Task (removal/installation), Post-Task (test run, cleanup).",
                "4.4": "List technician steps (e.g., \"Disconnect power\", \"Unbolt mount\", \"Install new unit\", \"Run test\").",
                "4.5": "Estimate time and crew needed (e.g., 2 people for 1 hour).",
                "4.6": "Add necessary tools (e.g., lifting gear, wrenches, meters) and materials (wire, anchors, etc.).",
                "4.7": "Include area hazards, mention LOTO steps, and PPE required.",
                "4.8": "Ensure all critical job info is captured in PDF output."
            }
            rec_table = "| Checklist Item | Suggested Action |\n|----------------|------------------|"
            for code, suggestion in recommendations.items():
                rec_table += f"\n| {code} | {suggestion} |"
            st.markdown(rec_table)

        except Exception as e:
            st.error(f"Failed to process {uploaded_file.name}: {e}")
        finally:
            os.unlink(tmp_path)

    st.markdown("---")
