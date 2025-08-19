from docx import Document
from docx.shared import Inches, Pt
from datetime import datetime
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH


def _force_table_font_size(doc, pt=10):
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(pt)

    # Also apply to header tables (first-page header is where you replace tags)
    for section in doc.sections:
        header = section.first_page_header
        for table in header.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(pt)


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

    # paragraph.add_run(f" — Generado el {current_datetime}")
    if "Generado el" not in paragraph.text:
        paragraph.add_run(f" — Generado el {current_datetime}")


def replace_placeholders(template_file, output_file, replacements, image_map=None):
    doc = Document(template_file)
    replacements = {str(k): str(v) for k, v in replacements.items()}
    image_map = image_map or {}

    print("🔍 Replacements:", list(replacements.keys()))
    print("🖼️ Images:", list(image_map.keys()))

    def replace_in_paragraphs(paragraphs):
        for idx, paragraph in enumerate(paragraphs):
            para_text = paragraph.text
            if not para_text:
                continue

            # === IMAGE PLACEHOLDERS ===
            image_inserted = False
            for img_tag, image in image_map.items():
                placeholder = f"{{{{{img_tag}}}}}"
                if placeholder in para_text:
                    if hasattr(image, 'getvalue') and image.getvalue():
                        paragraph.clear()
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        run = paragraph.add_run()
                        run.add_picture(image, width=Inches(6.79))
                        print(f"✅ Inserted image for: {img_tag}")
                        image_inserted = True
                    else:
                        print(f"⛔ Skipped image for: {img_tag} (empty buffer)")
                        paragraph.clear()
                        if idx > 0:
                            prev_para = paragraphs[idx - 1]
                            if any(header in prev_para.text.lower() for header in ["hombro", "hi", "hd", "rango", "plot"]):
                                print(
                                    f"🧹 Removing header above missing image: '{prev_para.text.strip()}'")
                                prev_para.clear()
                    break  # Don't keep checking other image tags for this paragraph

            if image_inserted:
                continue  # skip text replacement in image paragraphs

            # === TEXT PLACEHOLDERS ===
            replaced_text = para_text
            for key, val in replacements.items():
                tag = f"{{{{{key}}}}}"
                if tag in replaced_text:
                    replaced_text = replaced_text.replace(tag, val)
            paragraph.text = replaced_text

    # === BODY (text and images) ===
    replace_in_paragraphs(doc.paragraphs)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                replace_in_paragraphs(cell.paragraphs)

    # === HEADERS (text only) ===
    for section in doc.sections:
        header = section.first_page_header
        for table in header.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        for key, val in replacements.items():
                            tag = f"{{{{{key}}}}}"
                            if tag in paragraph.text:
                                paragraph.text = paragraph.text.replace(
                                    tag, val)

    # === FOOTER ===
    current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for section in doc.sections:
        footer = section.footer
        paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph(
        )
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_page_x_of_y(paragraph, current_datetime)

        if section.different_first_page_header_footer:
            fp_footer = section.first_page_footer
            paragraph = fp_footer.paragraphs[0] if fp_footer.paragraphs else fp_footer.add_paragraph(
            )
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_page_x_of_y(paragraph, current_datetime)

    _force_table_font_size(doc, pt=10)

    doc.save(output_file)
    print(f"✅ Report saved: {output_file}")


# from docx import Document
# from docx.shared import Inches
# from datetime import datetime
# # from io import BytesIO
# from docx.oxml import OxmlElement
# from docx.oxml.ns import qn
# from docx.enum.text import WD_ALIGN_PARAGRAPH


# def add_page_x_of_y(paragraph, current_datetime):
#     run = paragraph.add_run()
#     fldChar1 = OxmlElement('w:fldChar')
#     fldChar1.set(qn('w:fldCharType'), 'begin')

#     instrText1 = OxmlElement('w:instrText')
#     instrText1.text = 'PAGE'

#     fldChar2 = OxmlElement('w:fldChar')
#     fldChar2.set(qn('w:fldCharType'), 'separate')

#     fldChar3 = OxmlElement('w:fldChar')
#     fldChar3.set(qn('w:fldCharType'), 'end')

#     run._r.append(fldChar1)
#     run._r.append(instrText1)
#     run._r.append(fldChar2)
#     run._r.append(fldChar3)

#     paragraph.add_run(" of ")

#     run2 = paragraph.add_run()
#     fldChar1 = OxmlElement('w:fldChar')
#     fldChar1.set(qn('w:fldCharType'), 'begin')

#     instrText2 = OxmlElement('w:instrText')
#     instrText2.text = 'NUMPAGES'

#     fldChar2 = OxmlElement('w:fldChar')
#     fldChar2.set(qn('w:fldCharType'), 'separate')

#     fldChar3 = OxmlElement('w:fldChar')
#     fldChar3.set(qn('w:fldCharType'), 'end')

#     run2._r.append(fldChar1)
#     run2._r.append(instrText2)
#     run2._r.append(fldChar2)
#     run2._r.append(fldChar3)

#     paragraph.add_run(f" — Generado el {current_datetime}")


# def replace_placeholders(template_file, output_file, replacements, image_map=None):
#     doc = Document(template_file)
#     replacements = {str(k): str(v) for k, v in replacements.items()}
#     image_map = image_map or {}

#     print("🔍 Replacements:", list(replacements.keys()))
#     print("🖼️ Images:", list(image_map.keys()))

#     def replace_in_paragraphs(paragraphs):
#         for idx, paragraph in enumerate(paragraphs):
#             para_text = paragraph.text
#             if not para_text:
#                 continue

#             # === IMAGE PLACEHOLDERS ===
#             for img_tag, image in image_map.items():
#                 placeholder = f"{{{{{img_tag}}}}}"
#                 if placeholder in para_text:
#                     if hasattr(image, 'getvalue') and image.getvalue():
#                         paragraph.clear()
#                         paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#                         run = paragraph.add_run()
#                         run.add_picture(image, width=Inches(6.79))
#                         print(f"✅ Inserted image for: {img_tag}")
#                     else:
#                         print(f"⛔ Skipped image for: {img_tag} (empty buffer)")
#                         paragraph.clear()
#                         # Also remove heading above if applicable
#                         if idx > 0:
#                             prev_para = paragraphs[idx - 1]
#                             if any(header in prev_para.text.lower() for header in ["hombro", "hi", "hd", "rango", "plot"]):
#                                 print(
#                                     f"🧹 Removing header above missing image: '{prev_para.text.strip()}'")
#                                 prev_para.clear()
#                     return  # only one image per paragraph

#         # === TEXT PLACEHOLDERS ===
#         replaced_text = para_text
#         for key, val in replacements.items():
#             tag = f"{{{{{key}}}}}"
#             if tag in replaced_text:
#                 replaced_text = replaced_text.replace(tag, val)
#         paragraph.text = replaced_text


# # def replace_in_paragraphs(paragraphs):
#     #     for paragraph in paragraphs:
#     #         if not paragraph.text:
#     #             continue

#     #         text = paragraph.text

#     #         # === IMAGE PLACEHOLDERS ===
#     #         for img_tag, image in image_map.items():
#     #             placeholder = f"{{{{{img_tag}}}}}"
#     #             if placeholder in text:
#     #                 # Check if image is valid (non-empty buffer)
#     #                 if hasattr(image, 'getvalue') and image.getvalue():
#     #                     paragraph.clear()
#     #                     paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#     #                     run = paragraph.add_run()
#     #                     run.add_picture(image, width=Inches(6.79))
#     #                     print(f"✅ Inserted image for: {img_tag}")
#     #                 else:
#     #                     # Remove the placeholder completely if no image
#     #                     paragraph.clear()
#     #                     print(f"⛔ Skipped image for: {img_tag}")
#     #                 return  # Only one image per paragraph

#     #         # === TEXT PLACEHOLDERS ===
#     #         for key, val in replacements.items():
#     #             tag = f"{{{{{key}}}}}"
#     #             if tag in text:
#     #                 text = text.replace(tag, val)
#     #         paragraph.text = text

#     # def replace_in_paragraphs(paragraphs):
#     #     for paragraph in paragraphs:
#     #         if not paragraph.text:
#     #             continue

#     #         text = paragraph.text

#     #         # Insert images if placeholder is found
#     #         for img_tag, image in image_map.items():
#     #             placeholder = f"{{{{{img_tag}}}}}"
#     #             if placeholder in text:
#     #                 paragraph.clear()
#     #                 paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#     #                 run = paragraph.add_run()
#     #                 # run.add_picture(image, width=Inches(5))
#     #                 run.add_picture(image, width=Inches(6.79))
#     #                 print(f"✅ Inserted image for: {img_tag}")
#     #                 return  # only one image per paragraph

#     #         # Replace text fields
#     #         for key, val in replacements.items():
#     #             tag = f"{{{{{key}}}}}"
#     #             if tag in text:
#     #                 text = text.replace(tag, val)
#     #         paragraph.text = text

#     # === BODY (text and images) ===
#     # for paragraph in doc.paragraphs:
#     #     replace_in_paragraphs([paragraph])

#     replace_in_paragraphs(doc.paragraphs)

#     for table in doc.tables:
#         for row in table.rows:
#             for cell in row.cells:
#                 replace_in_paragraphs(cell.paragraphs)

#     # === HEADERS (text only, no images) ===
#     for section in doc.sections:
#         header = section.first_page_header
#         for table in header.tables:
#             for row in table.rows:
#                 for cell in row.cells:
#                     for paragraph in cell.paragraphs:
#                         for key, val in replacements.items():
#                             tag = f"{{{{{key}}}}}"
#                             if tag in paragraph.text:
#                                 paragraph.text = paragraph.text.replace(
#                                     tag, val)

#     # === FOOTER (ensure shown on all pages, preserve headers) ===
#     current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     for section in doc.sections:
#         # Add to main footer
#         footer = section.footer
#         paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph(
#         )
#         paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#         add_page_x_of_y(paragraph, current_datetime)

#         # Also add to first-page footer if different_first_page is enabled
#         if section.different_first_page_header_footer:
#             fp_footer = section.first_page_footer
#             paragraph = fp_footer.paragraphs[0] if fp_footer.paragraphs else fp_footer.add_paragraph(
#             )
#             paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#             add_page_x_of_y(paragraph, current_datetime)

#     # # === FOOTER (apply to all pages) ===
#     # current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     # for section in doc.sections:
#     #     # ✅ Show same footer on all pages
#     #     section.different_first_page_header_footer = False
#     #     footer = section.footer
#     #     paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph(
#     #     )
#     #     paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
#     #     add_page_x_of_y(paragraph, current_datetime)

#     # # === FOOTER ===
#     # current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     # for section in doc.sections:
#     #     footer = section.footer
#     #     paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph(
#     #     )
#     #     add_page_x_of_y(paragraph, current_datetime)

#     doc.save(output_file)
#     print(f"✅ Report saved: {output_file}")
