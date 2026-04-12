from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


BASE_PATH = Path(r"c:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_fixed.docx")
OUTPUT_PATH = Path(r"c:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_final_placeholders.docx")


def set_run_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def replace_paragraph_text(paragraph, text, *, italic=False):
    paragraph.clear()
    run = paragraph.add_run(text)
    set_run_font(run, size=12, italic=italic)


def find_paragraph(document, exact_text):
    for paragraph in document.paragraphs:
        if paragraph.text.strip() == exact_text:
            return paragraph
    raise ValueError(f"Paragraph not found: {exact_text}")


def insert_paragraph_after(paragraph, text="", style=None):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    paragraph._p.addnext(new_para._p)
    if style is not None:
        new_para.style = style
    if text:
        new_para.add_run(text)
    return new_para


def add_placeholder_after(paragraph, placeholder_text):
    new_para = insert_paragraph_after(paragraph)
    if paragraph.style is not None:
        new_para.style = paragraph.style
    new_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    new_para.paragraph_format.space_before = Pt(6)
    new_para.paragraph_format.space_after = Pt(6)
    new_para.paragraph_format.left_indent = Inches(0.6)
    new_para.paragraph_format.right_indent = Inches(0.6)

    p_pr = new_para._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "8")
        border.set(qn("w:space"), "8")
        border.set(qn("w:color"), "808080")
        p_bdr.append(border)
    p_pr.append(p_bdr)

    run = new_para.add_run(placeholder_text)
    set_run_font(run, size=12, bold=True)
    return new_para


def build_abstract(document):
    abstract_paragraphs = [
        "This industrial internship was carried out at Code Unnati Edunet Foundation, Anand from 22-12-2025 to 11-04-2026 with the objective of learning applied software engineering practices and developing practical Artificial Intelligence systems. The internship began with structured training in Python programming, data structures, problem solving, and professional skills, and later progressed into guided project development. The major implementation work focused on two systems: CogniFlow-AI, an NLP and media analysis platform, and a Real-Time Object Detection and Tracking System based on YOLOv8 and DeepSORT.",
        "CogniFlow-AI was studied as a modular platform integrating conversational AI, PDF indexing, retrieval-augmented generation, OCR, script and video emotion analysis, recommendation logic, and report generation using FastAPI, React, FAISS, EasyOCR, Faster-Whisper, transformers, and SQLite. The second project was developed as a surveillance dashboard using Streamlit, OpenCV, SQLite, and JSON alert logging for object detection, multi-object tracking, people counting, intrusion detection, heatmap generation, and event monitoring.",
        "Overall, the internship strengthened my understanding of modular design, AI pipeline integration, computer vision processing, debugging, documentation, and software engineering practices. It demonstrated how concepts from Natural Language Processing, Machine Learning, and software development can be transformed into practical systems with measurable outputs and future scope for enhancement.",
    ]

    heading = find_paragraph(document, "ABSTRACT")
    paras = document.paragraphs
    idx = next(i for i, paragraph in enumerate(paras) if paragraph._element is heading._element)
    existing = []
    pos = idx + 1
    while pos < len(paras):
        text = paras[pos].text.strip()
        if not text or text.isupper() or text.startswith("LIST OF FIGURES"):
            break
        existing.append(paras[pos])
        pos += 1

    if existing:
        replace_paragraph_text(existing[0], abstract_paragraphs[0], italic=True)
        for extra in existing[1:]:
            extra._element.getparent().remove(extra._element)
        cursor = existing[0]
    else:
        cursor = heading

    for text in abstract_paragraphs[1:]:
        cursor = insert_paragraph_after(cursor)
        replace_paragraph_text(cursor, text, italic=True)


def update_acknowledgement(document):
    para1 = find_paragraph(
        document,
        "I express my sincere gratitude to Code Unnati Edunet Foundation, Anand for providing me with an opportunity to undergo industrial internship in the domain of Artificial Intelligence, Natural Language Processing and Computer Vision. The internship gave me exposure to disciplined project execution, repository-based development, debugging practice, and applied engineering documentation.",
    )
    para2 = find_paragraph(
        document,
        "I am especially thankful to my industry mentor, Mr. Hiren Modha, for continuous guidance throughout the internship. His technical support during problem analysis, module understanding, integration planning, and performance review helped me convert classroom concepts into practical software systems. I also thank the training and coordination team for creating an environment where foundational learning and implementation work progressed in a structured manner.",
    )
    para3 = find_paragraph(
        document,
        "I convey my heartfelt thanks to the faculty members of Madhuben and Bhanubhai Patel Institute of Technology, the Department of Computer Engineering, and CVM University for their academic support and encouragement. The internship helped me strengthen my knowledge of Python, software architecture, data processing pipelines, testing discipline, and real-time AI applications.",
    )

    replace_paragraph_text(
        para1,
        "I express my sincere gratitude to Code Unnati Edunet Foundation, Anand for providing me with an opportunity to undergo industrial internship in the domain of Artificial Intelligence, Natural Language Processing and Computer Vision. The internship gave me exposure to disciplined project execution, repository-based development, debugging practice, and applied engineering documentation.",
    )
    replace_paragraph_text(
        para2,
        "I am especially thankful to my industry mentor, Mr. Hiren Modha, for continuous guidance throughout the internship. His technical support during problem analysis, module understanding, integration planning, and performance review helped me convert classroom concepts into practical software systems. I also express my sincere gratitude to my Internal Guide, Dr. Kishori Shekokar, for her valuable guidance, encouragement, and academic support throughout the internship work.",
    )
    replace_paragraph_text(
        para3,
        "I would also like to convey my respectful thanks to the Head of the Department, Dr. Gopi Bhatt, and to the faculty members of Madhuben and Bhanubhai Patel Institute of Technology, the Department of Computer Engineering, and CVM University for their academic support and encouragement. The internship helped me strengthen my knowledge of Python, software architecture, data processing pipelines, testing discipline, and real-time AI applications.",
    )


def update_certificate_table(document):
    table = document.tables[0]
    table.cell(1, 0).text = "______________________________\nDr. Kishori Shekokar\nInternal Guide"
    table.cell(1, 1).text = "______________________________\nDr. Gopi Bhatt\nHead of the Department"
    table.cell(2, 0).text = ""
    table.cell(2, 1).text = ""

    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    set_run_font(run, size=11, bold=False)


def update_figure_captions_and_placeholders(document):
    fig1_box = find_paragraph(
        document,
        "Frontend / Dashboard\n        |\nFastAPI Request Layer\n        |\nChat | PDF RAG | OCR | Script | Video | Recommendation\n        |\nSQLite + FAISS + Uploaded Files\n        |\nStructured JSON Responses and PDF Reports",
    )
    fig1_caption = find_paragraph(document, "Fig. 5.1   Layered Architecture of CogniFlow-AI")
    fig2_box = find_paragraph(
        document,
        "Image / Video / Webcam Feed\n        |\nYOLOv8 Detection\n        |\nDeepSORT Tracking\n        |\nFrame Analytics + Zone Logic + Count Logic\n        |\nAlert Manager + SQLite Logger + Heatmap\n        |\nAnnotated Streamlit Dashboard Output",
    )
    fig2_caption = find_paragraph(document, "Fig. 5.2   Real-Time Object Detection and Tracking Pipeline")
    fig3_box = find_paragraph(
        document,
        "Sidebar Controls\n        |\nSource Selection + Use Case Configuration\n        |\nLive Feed with Bounding Boxes and Track IDs\n        |\nAlert Panel + Analytics Panel + Recent Detection Log",
    )
    fig3_caption = find_paragraph(document, "Fig. 5.3   Streamlit Surveillance Dashboard Workflow")

    replace_paragraph_text(fig1_box, "[PLACEHOLDER: Insert CogniFlow-AI website/dashboard screenshot here]")
    fig1_box.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_placeholder_after(fig1_box, "Website Figure Placeholder")
    replace_paragraph_text(fig1_caption, "Fig. 5.1   CogniFlow-AI Website Interface")
    fig1_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    replace_paragraph_text(fig2_box, "[PLACEHOLDER: Insert CogniFlow-AI architecture or workflow figure here]")
    fig2_box.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_placeholder_after(fig2_box, "Architecture Figure Placeholder")
    replace_paragraph_text(fig2_caption, "Fig. 5.2   CogniFlow-AI System Architecture / Workflow")
    fig2_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    replace_paragraph_text(fig3_box, "[PLACEHOLDER: Insert Real-Time Object Detection Streamlit dashboard screenshot here]")
    fig3_box.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_placeholder_after(fig3_box, "Dashboard Figure Placeholder")
    replace_paragraph_text(fig3_caption, "Fig. 5.3   Streamlit Surveillance Dashboard Interface")
    fig3_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER


def update_list_of_figures(document):
    figure_heading = find_paragraph(document, "LIST OF FIGURES")
    paragraphs = document.paragraphs
    start_idx = next(i for i, paragraph in enumerate(paragraphs) if paragraph._element is figure_heading._element)
    replacements = [
        "Fig. 5.1   CogniFlow-AI Website Interface",
        "Fig. 5.2   CogniFlow-AI System Architecture / Workflow",
        "Fig. 5.3   Streamlit Surveillance Dashboard Interface",
    ]
    replacement_idx = 0
    for paragraph in paragraphs[start_idx + 1:]:
        text = paragraph.text.strip()
        if text.startswith("LIST OF TABLES"):
            break
        if not text:
            continue
        if replacement_idx >= len(replacements):
            break
        suffix = ""
        if "    " in text:
            suffix = text[text.rfind("    "):]
        replace_paragraph_text(paragraph, f"{replacements[replacement_idx]}{suffix}")
        replacement_idx += 1


def main():
    document = Document(str(BASE_PATH))
    update_certificate_table(document)
    update_acknowledgement(document)
    build_abstract(document)
    update_figure_captions_and_placeholders(document)
    update_list_of_figures(document)
    document.save(str(OUTPUT_PATH))
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
