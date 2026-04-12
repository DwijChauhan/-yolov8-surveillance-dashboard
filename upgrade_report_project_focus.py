from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.enum.text import WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


BASE_PATH = Path(r"c:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_final_placeholders.docx")
OUTPUT_PATH = Path(r"c:\Users\patel\Downloads\PATEL_ANSH_KULDIPKUMAR_Industrial_Internship_Report_CVMU_Final_Technical.docx")


def set_run_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def clear_paragraph(paragraph):
    paragraph.clear()


def replace_paragraph_text(paragraph, text, *, italic=False, bold=False, align=None):
    clear_paragraph(paragraph)
    run = paragraph.add_run(text)
    set_run_font(run, size=12, italic=italic, bold=bold)
    if align is not None:
        paragraph.alignment = align


def find_paragraph(document, exact_text, occurrence=1):
    count = 0
    for paragraph in document.paragraphs:
        if paragraph.text.strip() == exact_text:
            count += 1
            if count == occurrence:
                return paragraph
    raise ValueError(f"Paragraph not found: {exact_text} (occurrence {occurrence})")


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


def delete_paragraph(paragraph):
    paragraph._element.getparent().remove(paragraph._element)


def find_paragraph_index(document, exact_text, occurrence=1):
    count = 0
    for index, paragraph in enumerate(document.paragraphs):
        if paragraph.text.strip() == exact_text:
            count += 1
            if count == occurrence:
                return index
    raise ValueError(f"Paragraph index not found: {exact_text} (occurrence {occurrence})")


def delete_between(document, start_para, end_para):
    paragraphs = list(document.paragraphs)
    start_idx = next(i for i, p in enumerate(paragraphs) if p._element is start_para._element)
    end_idx = next(i for i, p in enumerate(paragraphs) if p._element is end_para._element)
    for paragraph in paragraphs[start_idx + 1:end_idx]:
        delete_paragraph(paragraph)


def style_placeholder_box(paragraph, text):
    clear_paragraph(paragraph)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.left_indent = Inches(0.45)
    paragraph.paragraph_format.right_indent = Inches(0.45)

    p_pr = paragraph._p.get_or_add_pPr()
    existing = p_pr.find(qn("w:pBdr"))
    if existing is not None:
        p_pr.remove(existing)
    p_bdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "10")
        border.set(qn("w:space"), "8")
        border.set(qn("w:color"), "808080")
        p_bdr.append(border)
    p_pr.append(p_bdr)

    run = paragraph.add_run(text)
    set_run_font(run, size=12, bold=True)


def make_caption(paragraph, text):
    replace_paragraph_text(paragraph, text, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER)


def insert_figure_after(paragraph, placeholder_text, caption_text):
    placeholder = insert_paragraph_after(paragraph)
    style_placeholder_box(placeholder, placeholder_text)
    caption = insert_paragraph_after(placeholder)
    make_caption(caption, caption_text)
    return caption


def insert_equation_block_after(paragraph, title, equations, note):
    title_para = insert_paragraph_after(paragraph)
    replace_paragraph_text(title_para, title, bold=True)
    current = title_para
    for equation in equations:
        eq_para = insert_paragraph_after(current)
        replace_paragraph_text(eq_para, equation)
        eq_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        current = eq_para
    note_para = insert_paragraph_after(current)
    replace_paragraph_text(note_para, note)
    return note_para


def write_index_entries(heading, entries):
    current = heading
    for text, page in entries:
        paragraph = insert_paragraph_after(current)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.tab_stops.add_tab_stop(
            Inches(6.2),
            WD_TAB_ALIGNMENT.RIGHT,
            WD_TAB_LEADER.DOTS,
        )
        run = paragraph.add_run(f"{text}\t{page}")
        set_run_font(run, size=12)
        current = paragraph


def rebuild_front_matter(document):
    lof_heading = find_paragraph(document, "LIST OF FIGURES")
    lot_heading = find_paragraph(document, "LIST OF TABLES")
    abbr_heading = find_paragraph(document, "LIST OF ABBREVIATIONS")
    toc_heading = find_paragraph(document, "TABLE OF CONTENTS")
    chapter1_heading = find_paragraph(document, "CHAPTER 1 OVERVIEW OF THE COMPANY", occurrence=1)

    delete_between(document, lof_heading, lot_heading)
    delete_between(document, lot_heading, abbr_heading)
    delete_between(document, abbr_heading, toc_heading)
    delete_between(document, toc_heading, chapter1_heading)

    figure_entries = [
        ("Fig. 5.1   CogniFlow-AI Layered Architecture Diagram", 22),
        ("Fig. 5.2   YOLOv8 Surveillance Pipeline Diagram", 22),
        ("Fig. 5.3   ER Diagram - CogniFlow-AI", 23),
        ("Fig. 5.4   ER Diagram - Surveillance System", 23),
        ("Fig. 5.5   CogniFlow-AI Dashboard Wireframe", 24),
        ("Fig. 5.6   Surveillance Dashboard Wireframe", 24),
        ("Fig. 6.1   CogniFlow-AI PDF Query and Response Workflow", 27),
        ("Fig. 6.2   CogniFlow-AI Emotion Analysis and Report Output", 28),
        ("Fig. 6.3   YOLOv8 and DeepSORT Live Tracking Output", 29),
        ("Fig. 6.4   Alert Analytics and Surveillance Dashboard Output", 30),
        ("Fig. B.1   CogniFlow-AI Home Page Screenshot", 38),
        ("Fig. B.2   CogniFlow-AI PDF or RAG Module Screenshot", 38),
        ("Fig. B.3   CogniFlow-AI Script or Video Analysis Screenshot", 39),
        ("Fig. B.4   Real-Time Surveillance Dashboard Screenshot", 39),
        ("Fig. B.5   Alert Panel, Charts and Heatmap Screenshot", 40),
    ]
    table_entries = [
        ("Table 2.1   Technology Stack Used During Internship", 15),
        ("Table 3.1   Phase-Wise Internship Activity Summary", 17),
        ("Table 4.1   Feasibility Analysis of Proposed Systems", 20),
        ("Table 5.1   Major Design Modules and Responsibilities", 25),
        ("Table 6.1   CogniFlow-AI Implementation Modules and Functions", 28),
        ("Table 6.2   Surveillance System Implementation Modules and Functions", 30),
        ("Table 7.1   Functional and Integration Test Cases", 32),
        ("Table A.1   Weekly Internship Activity Consolidation", 37),
    ]
    toc_entries = [
        ("INDUSTRIAL INTERNSHIP REPORT", 1),
        ("COLLEGE CERTIFICATE", 2),
        ("COMPANY CERTIFICATE", 3),
        ("DECLARATION", 4),
        ("ACKNOWLEDGEMENT", 5),
        ("ABSTRACT", 6),
        ("LIST OF FIGURES", 8),
        ("LIST OF TABLES", 9),
        ("LIST OF ABBREVIATIONS", 10),
        ("TABLE OF CONTENTS", 11),
        ("CHAPTER 1 OVERVIEW OF THE COMPANY", 13),
        ("1.1 INTERNSHIP AND TECHNICAL CONTEXT", 13),
        ("1.2 SCOPE OF WORK", 13),
        ("1.3 ORGANIZATION STRUCTURE", 14),
        ("1.4 WORK ENVIRONMENT", 14),
        ("CHAPTER 2 OVERVIEW OF DEPARTMENTS / WORK PROCESS", 15),
        ("2.1 DESCRIPTION OF WORK DONE IN INTERNSHIP", 15),
        ("2.2 TECHNOLOGIES USED", 15),
        ("2.3 WORKFLOW / PROCESS EXPLANATION", 16),
        ("2.4 ENGINEERING PRACTICES FOLLOWED", 16),
        ("CHAPTER 3 INTRODUCTION TO INTERNSHIP / PROJECT", 17),
        ("3.1 INTERNSHIP SUMMARY", 17),
        ("3.2 PURPOSE", 17),
        ("3.3 OBJECTIVE", 18),
        ("3.4 SCOPE", 18),
        ("3.5 TECHNOLOGIES USED", 19),
        ("3.6 PLANNING AND DEVELOPMENT APPROACH", 19),
        ("CHAPTER 4 SYSTEM ANALYSIS", 20),
        ("4.1 CURRENT SYSTEM (MANUAL / TRADITIONAL)", 20),
        ("4.2 PROBLEMS IN EXISTING SYSTEM", 20),
        ("4.3 NEED FOR NEW SYSTEM", 21),
        ("4.4 FEASIBILITY ANALYSIS", 21),
        ("4.5 PROPOSED SYSTEM EXPLANATION", 21),
        ("4.6 FEATURES OF SYSTEM", 22),
        ("CHAPTER 5 SYSTEM DESIGN", 22),
        ("5.1 ARCHITECTURE DESIGN", 22),
        ("5.2 DATA FLOW / PIPELINE", 23),
        ("5.3 UI DESIGN", 24),
        ("5.4 MODULE BREAKDOWN", 25),
        ("CHAPTER 6 IMPLEMENTATION", 26),
        ("6.1 PROJECT 1: COGNIFLOW-AI", 26),
        ("6.2 NLP PIPELINE AND LLM INTEGRATION", 27),
        ("6.3 OUTPUT RESULTS OF PROJECT 1", 28),
        ("6.4 PROJECT 2: OBJECT DETECTION SYSTEM", 29),
        ("6.5 RESULTS AND OUTPUTS OF PROJECT 2", 30),
        ("CHAPTER 7 TESTING", 31),
        ("7.1 TESTING APPROACH", 31),
        ("7.2 EXPECTED VS ACTUAL OUTPUT", 32),
        ("7.3 PERFORMANCE EVALUATION", 32),
        ("7.4 TESTING LIMITATIONS", 33),
        ("CHAPTER 8 CONCLUSION AND DISCUSSION", 34),
        ("8.1 OVERALL INTERNSHIP EXPERIENCE", 34),
        ("8.2 SKILLS DEVELOPED", 34),
        ("8.3 PROBLEMS FACED AND SOLUTIONS", 35),
        ("8.4 FUTURE IMPROVEMENTS", 35),
        ("REFERENCES", 36),
        ("APPENDIX", 37),
        ("APPENDIX A WEEKLY INTERNSHIP ACTIVITY SUMMARY", 37),
        ("APPENDIX B WEBSITE AND DASHBOARD SCREENSHOTS", 38),
    ]
    abbreviation_entries = [
        ("AI", "Artificial Intelligence"),
        ("API", "Application Programming Interface"),
        ("CNN", "Convolutional Neural Network"),
        ("CV", "Computer Vision"),
        ("FAISS", "Facebook AI Similarity Search"),
        ("FPS", "Frames Per Second"),
        ("IoU", "Intersection over Union"),
        ("JSONL", "JavaScript Object Notation Lines"),
        ("LLM", "Large Language Model"),
        ("NLP", "Natural Language Processing"),
        ("OCR", "Optical Character Recognition"),
        ("RAG", "Retrieval-Augmented Generation"),
        ("RMS", "Root Mean Square"),
        ("SQL", "Structured Query Language"),
        ("UI", "User Interface"),
    ]

    write_index_entries(lof_heading, figure_entries)
    write_index_entries(lot_heading, table_entries)
    current = abbr_heading
    for short_form, full_form in abbreviation_entries:
        paragraph = insert_paragraph_after(current)
        run = paragraph.add_run(f"{short_form} - {full_form}")
        set_run_font(run, size=12)
        current = paragraph
    write_index_entries(toc_heading, toc_entries)


def update_chapter1(document):
    replace_paragraph_text(
        find_paragraph(document, "1.1 HISTORY OF ORGANIZATION"),
        "1.1 INTERNSHIP AND TECHNICAL CONTEXT",
        bold=True,
    )

    replacements = {
        "Code Unnati Edunet Foundation, Anand provided the internship platform through a skill development and project mentoring environment rather than a conventional manufacturing setup. During the internship period, the organization functioned as an industry-academia bridge in which students were first trained in core programming and analytical topics and then guided into implementation-oriented work using modern AI repositories and real datasets. The training flow visible in the daily diary moved from Python and data structures to professional readiness and finally to hands-on development in Artificial Intelligence and Computer Vision.": "Code Unnati Edunet Foundation, Anand served as the host organization for this internship. For the purpose of this report, its relevance lies primarily in its role as an industry-academia platform that exposes students to practical software engineering, Artificial Intelligence workflows, and guided implementation-oriented learning.",
        "From the perspective of this internship, the history of the organization can be understood through its role in structured technical enablement. The mentor-led sessions emphasized employability, analytical thinking, modular coding, and project ownership. This made the organization suitable for an industrial internship because students were not limited to theory; they were expected to inspect repositories, understand module interactions, execute software, interpret outputs, and prepare engineering documentation.": "Instead of a conventional company-history narrative, the more relevant context for this report is the technical internship environment created by the organization. The internship was designed around progressive capability building: first programming fundamentals, then repository study, and finally project-specific implementation analysis involving NLP and Computer Vision systems.",
        "The scope of work during the internship covered three layers. The first layer was foundation building through Python, control flow, functions, data structures, algorithmic thinking, and advanced problem-solving. The second layer was applied AI workflow development through the CogniFlow-AI repository, where work included dependency setup, architecture study, vector retrieval, OCR integration, prompt understanding, script and video analysis, and output interpretation. The third layer involved real-time surveillance application development using YOLOv8, DeepSORT, Streamlit, alert handling, logging, and analytics visualization.": "The scope of work covered foundation training in Python and problem solving, followed by project-specific work on two applied AI systems. The first system was CogniFlow-AI, where the work centered on RAG, OCR, script analysis, video analysis, recommendation logic, and backend-frontend integration. The second system was a surveillance application based on YOLOv8 and DeepSORT, where the work focused on detection, tracking, alerting, logging, analytics, and dashboard behavior.",
        "The internship therefore combined technical study, guided development, repository exploration, and evaluation. The work was software intensive and revolved around data pipelines, model usage, user interfaces, result validation, and documentation instead of plant operations or hardware production lines.": "Accordingly, the internship was strongly software-oriented and centered on real codebases, data pipelines, user interfaces, validation workflows, and technical reporting rather than on generalized organizational study.",
        "For the purpose of this internship, the operational structure may be understood as a layered mentoring model. At the top level, the organization provided the internship framework and training agenda. The next level consisted of industry mentors and trainers who defined weekly learning goals, technical demonstrations, and project expectations. Student interns formed the execution layer, where each participant studied modules, implemented tasks, tested outputs, and prepared deliverables. This structure supported quick feedback and steady movement from conceptual learning to project implementation.": "The operational structure observed during the internship followed a guided technical model. The organization defined the training framework, the mentor supervised technical progress, and the intern carried out study, execution, testing, and documentation tasks against actual project repositories.",
        "My direct reporting and technical review were carried out under the guidance of Mr. Hiren Modha. Regular mentor interaction made it possible to clarify module behavior, refine understanding of models and pipelines, and translate daily diary activities into tangible engineering progress.": "My direct reporting and technical review were carried out under the guidance of Mr. Hiren Modha. Regular interaction helped convert daily learning activities into measurable project understanding and documented implementation outcomes.",
        "The work environment was disciplined, academic in structure, and industry oriented in execution. Sessions included scheduled attendance, guided tasks, practical exercises, and iterative revision. Early weeks involved classroom style problem solving, whereas later weeks involved repository analysis, environment setup, testing of AI modules, and debugging of live project behavior. The environment encouraged self-learning but also required periodic review and validation.": "The work environment was structured, disciplined, and project-oriented. Early stages emphasized programming fundamentals and problem solving, while later stages shifted to environment setup, repository analysis, module tracing, output validation, and report preparation.",
        "A notable feature of the environment was the combination of technical mentoring with professional development. Resume writing, communication skills, presentation practice, and employability activities were conducted alongside algorithmic and AI tasks. This created a realistic internship setting where technical performance and workplace readiness developed together.": "A notable feature of the environment was the combination of technical mentoring with professional development. This helped create an internship setting where software engineering practice, communication, and documentation developed together."
    }

    for old, new in replacements.items():
        replace_paragraph_text(find_paragraph(document, old), new)

    technical_para = insert_paragraph_after(find_paragraph(document, "1.4 WORK ENVIRONMENT"))
    replace_paragraph_text(
        technical_para,
        "The host organization is therefore presented in this report mainly through its technical function: it enabled guided exposure to modern AI workflows, project debugging, module interaction analysis, and engineering-style reporting. This approach is more useful for understanding the internship outcome than a broad historical profile of the organization.",
    )


def update_chapter5_and_6(document):
    arch_para = find_paragraph(document, "CogniFlow-AI follows a layered architecture in which the user interface, API orchestration, AI processing modules, and storage components remain separate but coordinated. This design improves maintainability because each mode of operation can evolve without rewriting the entire system. The surveillance application follows a real-time pipeline architecture where each incoming frame passes sequentially through detection, tracking, analytics, alerting, annotation, and logging stages.")
    replace_paragraph_text(
        arch_para,
        "The system design phase focused on making both projects understandable as engineering systems rather than as isolated source files. For CogniFlow-AI, the design can be viewed as a layered architecture consisting of the React user interface, FastAPI orchestration layer, specialized AI service modules, and persistence components such as SQLite and FAISS. For the surveillance project, the design is best understood as a streaming architecture in which each incoming frame moves through detection, tracking, analytics, alert logic, visualization, and logging.",
    )

    fig1_placeholder = find_paragraph(document, "[PLACEHOLDER: Insert CogniFlow-AI website/dashboard screenshot here]")
    fig1_extra = find_paragraph(document, "Website Figure Placeholder")
    fig1_caption = find_paragraph(document, "Fig. 5.1   CogniFlow-AI Website Interface")
    style_placeholder_box(fig1_placeholder, "[PLACEHOLDER: Insert CogniFlow-AI layered architecture diagram showing Presentation (React + TypeScript), API Gateway (FastAPI), Processing Modules (RAG, Embeddings, OCR, Video Pipelines, Emotion Analyzer), and Storage (SQLite, FAISS) with Upload -> Chunk -> Embed -> Index -> Retrieve -> Ground -> LLM flow]")
    delete_paragraph(fig1_extra)
    make_caption(fig1_caption, "Fig. 5.1   CogniFlow-AI Layered Architecture Diagram")

    fig2_placeholder = find_paragraph(document, "[PLACEHOLDER: Insert CogniFlow-AI architecture or workflow figure here]")
    fig2_extra = find_paragraph(document, "Architecture Figure Placeholder")
    fig2_caption = find_paragraph(document, "Fig. 5.2   CogniFlow-AI System Architecture / Workflow")
    style_placeholder_box(fig2_placeholder, "[PLACEHOLDER: Insert YOLOv8 surveillance pipeline diagram: Input Source -> Detection (YOLOv8) -> NMS & Confidence Filter -> Tracking (DeepSORT: Kalman + Assignment) -> Analytics (people count, intrusion, helmet check) -> Alert Manager (JSONL, SMTP-ready) -> Dashboard (Streamlit)]")
    delete_paragraph(fig2_extra)
    make_caption(fig2_caption, "Fig. 5.2   YOLOv8 Surveillance Pipeline Diagram")

    fig3_caption = insert_figure_after(
        fig2_caption,
        "[PLACEHOLDER: Insert ER diagram for CogniFlow-AI with USERS, UPLOADED_DOCUMENTS, CHAT_SESSIONS, CHAT_MESSAGES, and VIDEO_ANALYSIS_RESULTS showing PK/FK relationships and cardinalities]",
        "Fig. 5.3   ER Diagram - CogniFlow-AI",
    )
    fig4_caption = insert_figure_after(
        fig3_caption,
        "[PLACEHOLDER: Insert ER diagram for Surveillance System with DETECTIONS, TRACK_STATE, ALERT_EVENTS, and HEATMAP_STATE showing PK/FK relationships and cardinalities]",
        "Fig. 5.4   ER Diagram - Surveillance System",
    )
    numerics1 = insert_paragraph_after(fig4_caption)
    replace_paragraph_text(
        numerics1,
        "Numerical Illustration 1: If a 12-page PDF is divided into 36 chunks and the retriever is configured with top_k = 3, only the 3 most relevant chunks are supplied to the LLM. This reduces the effective context load from 36 chunks to 3 chunks while preserving focused evidence for answer generation.",
    )
    equations1 = insert_equation_block_after(
        numerics1,
        "Mathematical Expression for Retrieval Reduction",
        [
            "Chunk_Reduction_Ratio = Retrieved_Chunks / Total_Chunks",
            "Chunk_Reduction_Ratio = 3 / 36 = 0.0833",
            "Context_Reduction_Percentage = (1 - 0.0833) x 100 = 91.67%",
        ],
        "The equations show that retrieval narrows the reasoning context to 8.33% of the indexed chunks and reduces unnecessary prompt volume by 91.67%.",
    )

    filtering_equations = insert_equation_block_after(
        equations1,
        "Mathematical Expression for Detection Filtering",
        [
            "Keep(box_i) = 1 if confidence_i >= tau_conf else 0",
            "IoU(box_i, box_j) = Area(box_i intersect box_j) / Area(box_i union box_j)",
            "Suppression(box_j) = 1 if IoU(box_i, box_j) > tau_nms and confidence_i > confidence_j",
        ],
        "These expressions summarize confidence-based filtering and non-maximum suppression before tracked objects are passed to DeepSORT.",
    )

    dataflow_para1 = find_paragraph(document, "In CogniFlow-AI, the data flow depends on the input mode. For PDF based querying, uploaded documents are stored temporarily, text is extracted page wise, split into chunks, embedded, and inserted into a FAISS index with metadata. When a query arrives, the retriever selects top relevant chunks and the LLM composes an answer using that context. For image mode, OCR extracts text which is either indexed or passed directly for reasoning. For script and video modes, the pipelines transform the media into text or emotion features and then package the outputs into a unified response object.")
    replace_paragraph_text(
        dataflow_para1,
        "In CogniFlow-AI, the data flow varies by input mode but follows a common pattern of acquisition, preprocessing, feature generation, reasoning, and response packaging. PDF mode uses extraction, chunking, embedding, indexing, retrieval, and answer generation. OCR mode converts visual content into text before either indexing or direct reasoning. Script and video modes perform transcription or emotion analysis and then return structured summaries, mood indicators, and downloadable reports.",
    )
    dataflow_para2 = find_paragraph(document, "In the surveillance project, each frame is passed to the YOLOv8 model with a configurable confidence threshold. Detection boxes are converted into structured rows and then sent to the DeepSORT tracker. The tracker returns stable tracking IDs, path trails, and line crossing counters. The analytics builder evaluates current detections against the active use case and updates alert state. The logger stores detections in SQLite and the dashboard refreshes charts, recent events, and heatmap previews.")
    replace_paragraph_text(
        dataflow_para2,
        "In the surveillance project, each frame is processed by YOLOv8 for object detection and then passed to DeepSORT for identity continuity across frames. Analytics are calculated from current detections and tracked objects, after which the alert manager checks people-count thresholds, intrusion conditions, or helmet violations. Finally, the system writes detections to SQLite, stores alerts in JSONL, and refreshes the dashboard with charts, counters, and heatmaps.",
    )

    ui_para1 = find_paragraph(document, "CogniFlow-AI uses a multi-page UI design implemented in React with TypeScript. The App.tsx component routes the user to dashboard, video, script, PDF, image, chat, and recommendations pages. A shared layout, loader, and API service layer create a uniform experience across all workflows. The design decision is important because the backend exposes many different modes, and a page-oriented UI prevents crowding while keeping the platform cohesive.")
    replace_paragraph_text(
        ui_para1,
        "CogniFlow-AI uses a multi-page React interface in which chat, PDF, image, script, video, and recommendation workflows are separated into dedicated screens. This page-oriented structure reduces cognitive load and allows each workflow to expose its own controls and outputs. Actual screenshots of the website interface are better placed in the appendix so that the main chapter remains focused on design intent rather than only visual appearance.",
    )
    ui_para2 = find_paragraph(document, "The surveillance system uses a Streamlit UI designed around live monitoring. The sidebar configures model selection, confidence threshold, use case, cooldown, frame skipping, zone shape, source type, and optional helmet model. The main screen is divided into live feed, alerts panel, and analytics panel. This design is appropriate for real-time supervision because control, monitoring, and historical view are visible together.")
    replace_paragraph_text(
        ui_para2,
        "The surveillance system uses a Streamlit layout centered on operational monitoring. The sidebar collects runtime parameters such as source type, threshold, frame skipping, use case, and model options, while the main area presents annotated video, active alerts, recent detections, analytics charts, and a heatmap preview. This arrangement is suitable for real-time decision support because configuration and observation remain visible in one dashboard.",
    )

    fig5_placeholder = find_paragraph(document, "[PLACEHOLDER: Insert Real-Time Object Detection Streamlit dashboard screenshot here]")
    fig5_extra = find_paragraph(document, "Dashboard Figure Placeholder")
    fig5_caption = find_paragraph(document, "Fig. 5.3   Streamlit Surveillance Dashboard Interface")
    style_placeholder_box(fig5_placeholder, "[PLACEHOLDER: Insert wireframe or high-fidelity mockup of CogniFlow-AI dashboard page with left navigation, upload controls, results panel, transcript/response area, and analytics widgets]")
    delete_paragraph(fig5_extra)
    make_caption(fig5_caption, "Fig. 5.5   CogniFlow-AI Dashboard Wireframe")

    fig6_caption = insert_figure_after(
        fig5_caption,
        "[PLACEHOLDER: Insert wireframe or high-fidelity mockup of surveillance dashboard with live feed, track IDs, alert panel, charts, recent events, and heatmap widget]",
        "Fig. 5.6   Surveillance Dashboard Wireframe",
    )

    module_heading = find_paragraph(document, "5.4 MODULE BREAKDOWN")
    module_intro = insert_paragraph_after(module_heading)
    replace_paragraph_text(
        module_intro,
        "Beyond module division, the design also includes an underlying storage relationship. CogniFlow-AI maintains users, uploaded documents, generated reports, chat history, and media-analysis outputs, while the surveillance project stores detections, track states, alerts, and heatmap accumulations for later analytics. The design therefore becomes easier to understand when architecture, pipeline flow, persistent entities, and dashboard layout are all represented together.",
    )
    table_caption = find_paragraph(document, "Table 5.1   Major Design Modules and Responsibilities")
    if table_caption._element.getprevious() is not module_intro._element:
        table_caption._p.getparent().remove(table_caption._p)
        module_intro._p.addnext(table_caption._p)

    results_para1 = find_paragraph(document, "The observable outputs of CogniFlow-AI are structured and mode specific. Chat returns direct model responses. RAG querying returns answers with source citations. Image mode returns indexed status, extracted text reasoning, or solution notes. Script and video analysis return dominant mood, intensity level, confidence, emotional arc, top emotions, dominance gap, transcript preview, and movie recommendations. Report endpoints return downloadable PDF files. Because the system preserves a consistent response structure, it is suitable for dashboard presentation and further extension.")
    replace_paragraph_text(
        results_para1,
        "The observable outputs of CogniFlow-AI are structured and mode specific. Chat returns direct responses, RAG querying returns context-grounded answers, image mode returns OCR-derived reasoning, and script/video analysis returns mood, confidence, emotional arc, intensity, and recommendations. The report-generation endpoints extend the workflow further by converting analytical results into downloadable PDF outputs suitable for record keeping and presentation.",
    )
    nlp_para2 = find_paragraph(document, "The script emotion subsystem uses the j-hartmann/emotion-english-distilroberta-base model to classify text emotion and to generate top emotions and dominance gap. The transcriber uses a translation-first strategy so that non-English speech can still be analyzed by the English emotion model. This is a technically meaningful design choice because it improves downstream emotion compatibility without redesigning the entire classification module.")
    nlp_numeric = insert_paragraph_after(nlp_para2)
    replace_paragraph_text(
        nlp_numeric,
        "Numerical Illustration 2: If a queryable PDF yields 36 chunks and the retriever selects the top 3 chunks, the retrieval stage narrows the context to 8.33% of the indexed content before the LLM prepares the final answer. This demonstrates how retrieval reduces unnecessary prompt context while preserving task relevance.",
    )
    nlp_equations = insert_equation_block_after(
        nlp_numeric,
        "Mathematical Expression for Embedding Retrieval",
        [
            "Similarity(Query, Chunk_i) = cosine(E_query, E_chunk_i)",
            "Selected_Context = arg top-k max Similarity(Query, Chunk_i)",
            "Answer = LLM(Query + Selected_Context)",
        ],
        "These expressions summarize how the embedding and retrieval layer selects the most relevant chunks before answer generation.",
    )
    emotion_equations = insert_equation_block_after(
        nlp_equations,
        "Mathematical Expression for Emotion Scoring",
        [
            "P(emotion_k | text) = exp(z_k) / Sigma_j exp(z_j)",
            "Dominant_Emotion = arg max_k P(emotion_k | text)",
            "Mood_Score = alpha x Text_Emotion_Score + (1 - alpha) x Audio_Intensity_Score",
        ],
        "The first two expressions describe transformer-based class probability selection, while the third expresses a weighted fusion of transcript emotion and audio intensity for final mood interpretation.",
    )

    obj_para2 = find_paragraph(document, "YOLOv8 detection produces bounding boxes, class IDs, class names, and confidence values. These are converted into structured detection rows by the analytics layer. DeepSORT receives the object boxes and returns stable tracking IDs, trails, and line crossing information. This makes the system more useful than frame wise detection because the same object can be followed across time. The tracker also maintains entry and exit counts by observing when trajectories intersect a configurable counting line.")
    obj_numeric = insert_paragraph_after(obj_para2)
    replace_paragraph_text(
        obj_numeric,
        "Numerical Illustration 3: Let People_Threshold = 10 and Current_Detected_Count = 14. Then Violation_Count = max(0, 14 - 10) = 4. Because the detected count exceeds the configured threshold, the alert manager records an over-limit event and the dashboard shows a people-count violation.",
    )
    obj_equations = insert_equation_block_after(
        obj_numeric,
        "Mathematical Expression for Detection and Alert Logic",
        [
            "IoU = Area(B_pred intersect B_gt) / Area(B_pred union B_gt)",
            "Violation_Count = max(0, Current_Count - Threshold)",
            "Alert_State = 1 if Violation_Count > 0 else 0",
        ],
        "These expressions represent how overlap quality is interpreted in detection tasks and how the alert layer converts count overflow into a binary warning state.",
    )
    tracking_equations = insert_equation_block_after(
        obj_equations,
        "Mathematical Expression for Tracking and Association",
        [
            "x_t = A x_(t-1) + w_t",
            "z_t = H x_t + v_t",
            "Assignment_Cost = min Sigma_i Sigma_j c_ij x_ij",
        ],
        "These equations summarize the prediction-update idea behind Kalman-based tracking and the cost-minimization step used for matching detections with existing tracks.",
    )
    intrusion_equations = insert_equation_block_after(
        tracking_equations,
        "Mathematical Expression for Intrusion and Heatmap Analytics",
        [
            "Intrusion_Flag = 1 if centroid(track_i) belongs to Restricted_Zone else 0",
            "Heatmap(x, y, t) = Heatmap(x, y, t-1) + I[(x, y) visited at t]",
        ],
        "These expressions describe how zone-based intrusion logic and cumulative movement-density visualization can be represented mathematically.",
    )

    results_para2 = find_paragraph(document, "Repository evidence confirms that the surveillance system is producing real alert outputs. The available alert log contains sixteen people counting alert samples generated on 27-03-2026, with observed people counts ranging from 11 to 17 for a configured threshold of 10. The average people count in these samples is 14.31 and the average violation count is 4.31. This indicates that the alerting and analytics layers are functioning together rather than remaining only as theoretical code.")
    replace_paragraph_text(
        results_para2,
        "Repository evidence confirms that the surveillance system produces real alert outputs. The available alert log contains sixteen people-count samples generated on 27-03-2026, with observed counts ranging from 11 to 17 for a configured threshold of 10. The average observed count is 14.31 and the average violation count is 4.31, which demonstrates that the alerting, analytics, and logging layers are interacting as intended rather than existing only as static code modules.",
    )
    fig61 = insert_figure_after(
        find_paragraph(document, "6.3 OUTPUT RESULTS OF PROJECT 1"),
        "[PLACEHOLDER: Insert screenshot showing CogniFlow-AI PDF upload, retrieval query, and generated answer output]",
        "Fig. 6.1   CogniFlow-AI PDF Query and Response Workflow",
    )
    fig62 = insert_figure_after(
        fig61,
        "[PLACEHOLDER: Insert screenshot showing CogniFlow-AI script or video emotion analysis output with report generation result]",
        "Fig. 6.2   CogniFlow-AI Emotion Analysis and Report Output",
    )
    fig63 = insert_figure_after(
        find_paragraph(document, "6.5 RESULTS AND OUTPUTS OF PROJECT 2"),
        "[PLACEHOLDER: Insert screenshot showing YOLOv8 detections with DeepSORT tracking IDs on live feed]",
        "Fig. 6.3   YOLOv8 and DeepSORT Live Tracking Output",
    )
    insert_figure_after(
        fig63,
        "[PLACEHOLDER: Insert screenshot showing alert panel, detection charts, recent events, and heatmap preview from surveillance dashboard]",
        "Fig. 6.4   Alert Analytics and Surveillance Dashboard Output",
    )

    testing_perf_para2 = find_paragraph(document, "The surveillance project includes practical runtime controls to maintain usability. The configuration file recommends yolov8n.pt for lower latency, supports frame skipping, shows FPS, and allows heatmap overlay to be toggled. These controls demonstrate performance awareness in the implementation. While larger models can improve detection quality, the available design explicitly balances speed and usability for live monitoring scenarios.")
    perf_numeric = insert_paragraph_after(testing_perf_para2)
    replace_paragraph_text(
        perf_numeric,
        "Numerical Illustration 4: With a threshold of 10 persons, the sampled alerts span from 11 to 17 persons. This means the overload range is from 1 to 7 persons. Using the observed average violation count of 4.31, the sampled alert condition is on average 43.1% above the configured threshold, which is a meaningful indication that the people-count rule is actively detecting overload situations.",
    )
    insert_equation_block_after(
        perf_numeric,
        "Mathematical Expression for Performance Indicators",
        [
            "Precision = TP / (TP + FP)",
            "Recall = TP / (TP + FN)",
            "F1_Score = 2 x Precision x Recall / (Precision + Recall)",
        ],
        "These measures are standard for evaluating detection quality and can be applied in future benchmarking of the surveillance system.",
    )


def add_appendix_b(document):
    appendix_summary = find_paragraph(document, "The appendix summary has been prepared from the daily diary documents provided for this internship report. Where the diary contained partial or overlapping entries, the summary has been consolidated to reflect the actual progression of learning and project work.")
    heading = insert_paragraph_after(appendix_summary)
    heading.paragraph_format.page_break_before = True
    replace_paragraph_text(heading, "APPENDIX B WEBSITE AND DASHBOARD SCREENSHOTS", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)

    intro = insert_paragraph_after(heading)
    replace_paragraph_text(
        intro,
        "This appendix is reserved for actual screenshots of the developed interfaces. The placeholders below indicate the recommended positions for inserting website and dashboard images captured during execution of the projects.",
    )

    figb1 = insert_figure_after(
        intro,
        "[PLACEHOLDER: Insert CogniFlow-AI home page or landing dashboard screenshot here]",
        "Fig. B.1   CogniFlow-AI Home Page Screenshot",
    )
    figb2 = insert_figure_after(
        figb1,
        "[PLACEHOLDER: Insert CogniFlow-AI PDF or RAG workflow screen showing document upload, query box, and response area]",
        "Fig. B.2   CogniFlow-AI PDF or RAG Module Screenshot",
    )
    figb3 = insert_figure_after(
        figb2,
        "[PLACEHOLDER: Insert CogniFlow-AI script or video analysis screen showing detected mood, confidence, and recommendations]",
        "Fig. B.3   CogniFlow-AI Script or Video Analysis Screenshot",
    )
    figb4 = insert_figure_after(
        figb3,
        "[PLACEHOLDER: Insert Real-Time Object Detection and Tracking dashboard screenshot here]",
        "Fig. B.4   Real-Time Surveillance Dashboard Screenshot",
    )
    insert_figure_after(
        figb4,
        "[PLACEHOLDER: Insert surveillance alert panel, analytics charts, and heatmap screenshot here]",
        "Fig. B.5   Alert Panel, Charts and Heatmap Screenshot",
    )


def main():
    document = Document(str(BASE_PATH))
    update_chapter1(document)
    update_chapter5_and_6(document)
    add_appendix_b(document)
    rebuild_front_matter(document)
    document.save(str(OUTPUT_PATH))
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
