"""
generate_resume.py — Helper script to generate the sample resume.docx.

Run this once to create input/resume.docx for demo purposes.
Requires: python-docx
"""

from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def generate_sample_resume(output_path: str = "input/resume.docx") -> None:
    """Generate a realistic sample resume .docx file."""
    doc = Document()

    # ── Title: Name ─────────────────────────────────────────────────────
    title = doc.add_heading("Riya Bhatt", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ── Contact Info ────────────────────────────────────────────────────
    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.add_run("riya.bhatt@email.com | +91-9876543210 | Bangalore, India").font.size = Pt(10)

    # ── Summary ─────────────────────────────────────────────────────────
    doc.add_heading("Summary", level=1)
    doc.add_paragraph(
        "Results-driven Senior Software Engineer with 6+ years of experience "
        "in building scalable data pipelines, machine learning systems, and "
        "cloud-native applications. Passionate about clean architecture and "
        "data engineering best practices."
    )

    # ── Skills ──────────────────────────────────────────────────────────
    doc.add_heading("Skills", level=1)
    doc.add_paragraph(
        "Python, Java, ML, Deep Learning, NLP, TensorFlow, PyTorch, "
        "Pandas, NumPy, SQL, PostgreSQL, MongoDB, Docker, Kubernetes, "
        "AWS, GCP, Git, CI/CD, REST APIs, FastAPI, Flask, Apache Spark, "
        "Kafka, Airflow, Data Engineering, ETL"
    )

    # ── Experience ──────────────────────────────────────────────────────
    doc.add_heading("Experience", level=1)

    doc.add_paragraph(
        "Senior Software Engineer at Microsoft | Jan 2021 – Present"
    )
    doc.add_paragraph(
        "• Led the design and implementation of a real-time data pipeline "
        "processing 10M+ events/day using Apache Kafka and Spark."
    )
    doc.add_paragraph(
        "• Built ML-powered recommendation engine improving user engagement by 25%."
    )

    doc.add_paragraph(
        "Software Engineer at Infosys | Jun 2018 – Dec 2020"
    )
    doc.add_paragraph(
        "• Developed RESTful microservices using Python and Flask, "
        "serving 500K+ requests/day."
    )
    doc.add_paragraph(
        "• Automated ETL workflows using Apache Airflow, reducing "
        "processing time by 40%."
    )

    # ── Education ───────────────────────────────────────────────────────
    doc.add_heading("Education", level=1)

    doc.add_paragraph(
        "B.Tech in Computer Science | IIT Delhi | 2014 – 2018"
    )
    doc.add_paragraph(
        "CGPA: 8.9/10 | Dean's List"
    )

    # ── Save ────────────────────────────────────────────────────────────
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    print(f"[OK] Sample resume generated: {path}")


if __name__ == "__main__":
    generate_sample_resume()
