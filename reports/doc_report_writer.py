# report/doc_report_writer.py
from docx import Document
from docx.shared import Inches
from datetime import datetime
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pandas as pd
from io import StringIO

from .plotters.plot_radar import generate_radar_plot
from .plotters.plot_angle_velocity import generate_angle_velocity_plot
from .plotters.plot_joint_range import JointRangePlotter


def add_page_x_of_y(paragraph, current_datetime):
    run = paragraph.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')

    instrText1 = OxmlElement('w:instrText')
    instrText1.text = 'PAGE'

    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')

    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')

    run._r.append(fldChar1)
    run._r.append(instrText1)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

    paragraph.add_run(" of ")

    run2 = paragraph.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')

    instrText2 = OxmlElement('w:instrText')
    instrText2.text = 'NUMPAGES'

    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')

    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')

    run2._r.append(fldChar1)
    run2._r.append(instrText2)
    run2._r.append(fldChar2)
    run2._r.append(fldChar3)

    paragraph.add_run(f" — Generado el {current_datetime}")


def replace_placeholders(template_file, output_file, replacements):
    doc = Document(template_file)
    replacements = {key: str(value) for key, value in replacements.items()}

    print("🔍 Available replacements:", list(replacements.keys()))

    # === Update text inside all table cells ===
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for placeholder, value in replacements.items():
                        tag = f"{{{{{placeholder}}}}}"
                        if tag in paragraph.text:
                            paragraph.text = paragraph.text.replace(tag, value)

    # === Update text inside the header ===
    for section in doc.sections:
        header = section.first_page_header
        for table in header.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        for placeholder, value in replacements.items():
                            tag = f"{{{{{placeholder}}}}}"
                            if tag in paragraph.text:
                                paragraph.text = paragraph.text.replace(
                                    tag, value)

    # === Add plot images ===
    # doc.add_page_break()
    # doc.add_heading("Joint Range Plot", level=1)
    # doc.add_paragraph("This joint range plot represents sample metrics.")
    # df = pd.read_csv(StringIO(replacements['motion_file']), skiprows=6, sep='\t')
    # values = df.iloc[:, 1]
    # plotter = JointRangePlotter("flexion_extension")
    # joint_range_plot = plotter.generate_plot(values)
    # doc.add_picture(joint_range_plot, width=Inches(5))

    # doc.add_heading("Radar Plot", level=1)
    # radar_plot = generate_radar_plot([60, 50, 40, 30, 45, 55], [50, 45, 35, 25, 40, 50])
    # doc.add_picture(radar_plot, width=Inches(5))

    # doc.add_heading("Angle velocity Plot", level=1)
    # angle_velocity_plot = generate_angle_velocity_plot()
    # doc.add_picture(angle_velocity_plot, width=Inches(5))

    # === Footer with page numbers ===
    current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for section in doc.sections:
        footer = section.footer
        paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph(
        )
        add_page_x_of_y(paragraph, current_datetime)

    doc.save(output_file)
