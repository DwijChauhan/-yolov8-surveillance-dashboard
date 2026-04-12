import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


DOC_PATH = Path(r"c:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_project_focused.docx")
MAP_PATH = Path(r"c:\Users\patel\Downloads\YOLOv8-DeepSORT-Streamlit-main\YOLOv8-DeepSORT-Streamlit-main\project_page_map.json")


def set_run_font(run, size=12):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    run.font.size = Pt(size)


def find_paragraph(document, exact_text):
    for paragraph in document.paragraphs:
        if paragraph.text.strip() == exact_text:
            return paragraph
    raise ValueError(f"Paragraph not found: {exact_text}")


def insert_paragraph_after(paragraph):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = paragraph._parent.add_paragraph()
    new_para._p.getparent().remove(new_para._p)
    paragraph._p.addnext(new_para._p)
    return new_para


def delete_between(document, start_para, end_para):
    paragraphs = list(document.paragraphs)
    start_idx = next(i for i, p in enumerate(paragraphs) if p._element is start_para._element)
    end_idx = next(i for i, p in enumerate(paragraphs) if p._element is end_para._element)
    for paragraph in paragraphs[start_idx + 1:end_idx]:
        paragraph._element.getparent().remove(paragraph._element)


def write_entries_after(heading, entries):
    current = heading
    for entry in entries:
        paragraph = insert_paragraph_after(current)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = paragraph.add_run(f"{entry['text']}\t{entry['page']}")
        set_run_font(run, size=12)
        current = paragraph


def main():
    page_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    document = Document(str(DOC_PATH))

    lof_heading = find_paragraph(document, "LIST OF FIGURES")
    lot_heading = find_paragraph(document, "LIST OF TABLES")
    abbr_heading = find_paragraph(document, "LIST OF ABBREVIATIONS")
    toc_heading = find_paragraph(document, "TABLE OF CONTENTS")
    chapter1_heading = find_paragraph(document, "CHAPTER 1 OVERVIEW OF THE COMPANY")

    delete_between(document, lof_heading, lot_heading)
    delete_between(document, lot_heading, abbr_heading)
    delete_between(document, toc_heading, chapter1_heading)

    write_entries_after(lof_heading, page_map["figures"])
    write_entries_after(lot_heading, page_map["tables"])
    write_entries_after(toc_heading, page_map["toc"])

    document.save(str(DOC_PATH))
    print(DOC_PATH)


if __name__ == "__main__":
    main()
