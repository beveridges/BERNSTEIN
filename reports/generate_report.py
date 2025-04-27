# reports/generate_report.py

from reports.doc_report_writer import replace_placeholders
import os
import sys
from database.data_loader import get_column_names_and_data
# from .doc_report_writer import replace_placeholders

# try:
#     from report.doc_report_writer import replace_placeholders
# except ModuleNotFoundError:
#     BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
#     if BASE_DIR not in sys.path:
#         sys.path.insert(0, BASE_DIR)

# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# if BASE_DIR not in sys.path:
#     sys.path.insert(0, BASE_DIR)
# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# if BASE_DIR not in sys.path:
#     sys.path.insert(0, BASE_DIR)
#     print("📦 sys.path:", sys.path)
#     print("📄 importing reports.doc_report_writer")


# # Set base path relative to the project root
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE_PATH = os.path.join(
    BASE_DIR, "reports", "templates", "informe_plantilla.docx")


class ReportGenerator:
    @staticmethod
    def generate(paciente_id, output_path, db_choice="SQLite"):
        """
        Generate a Word report for a patient.

        Args:
            paciente_id (int): ID of the patient to report on.
            output_path (str): Path where the report will be saved.
            db_choice (str): Either "MySQL" or "SQLite", as selected from UI.
        """

        # Fetch patient data using the specified DB backend
        columns, data = get_column_names_and_data(paciente_id, db_choice)

        if not data:
            raise ValueError(
                f"❌ No data found for patient ID {paciente_id} using {db_choice}.")

        # Prepare placeholders
        replacements = {
            key: str(value) if value is not None and str(
                value).strip() != "" else "n/a"
            for key, value in data[0].items()
        }

        # Generate Word report
        replace_placeholders(TEMPLATE_PATH, output_path, replacements)
        print(f"✅ Report for patient {paciente_id} saved to: {output_path}")


# # # reports/generate_report.py

# # import os
# # from database.data_loader import get_column_names_and_data
# # from reports.doc_report_writer import replace_placeholders
# # from database.data_loader import load_patient_data

# # BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# # TEMPLATE_PATH = os.path.join(
# #     BASE_DIR, "reports", "templates", "informe_plantilla.docx")


# # class ReportGenerator:
# #     @staticmethod
# #     def generate(paciente_id, output_path, db_choice="SQLite"):
# #         from database.data_loader import get_column_names_and_data

# #         columns, data = get_column_names_and_data(paciente_id, db_choice)

# #         if not data:
# #             raise ValueError("❌ No data found for that patient ID.")

# #         replacements = {
# #             key: str(value) if value is not None and str(
# #                 value).strip() != "" else "n/a"
# #             for key, value in data[0].items()
# #         }

# #         from reports.doc_report_writer import replace_placeholders
# #         replace_placeholders(TEMPLATE_PATH, output_path, replacements)
# #         print(f"✅ Report saved to: {output_path}")


# # # class ReportGenerator:
# #     # @staticmethod
# #     # def generate(paciente_id, output_path):
# #         # columns, data = get_column_names_and_data(paciente_id)

# #         # if not data:
# #         # raise ValueError("❌ No data found for that patient ID.")

# #         # replacements = {
# #         # key: str(value) if value is not None and str(value).strip() != "" else "n/a"
# #         # for key, value in data[0].items()
# #         # }

# #         # replace_placeholders(TEMPLATE_PATH, output_path, replacements)
# #         # print(f"✅ Report saved to: {output_path}")


# # # import sys
# # # import os

# # # # ✅ Add BERNSTEIN root to the path — same as `ik_dialog.py` assumes
# # # BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# # # if BASE_DIR not in sys.path:
# #     # sys.path.insert(0, BASE_DIR)

# # # from database.data_loader import get_column_names_and_data
# # # from report.doc_report_writer import replace_placeholders

# # # # from database.data_loader import get_column_names_and_data
# # # # from report.doc_report_writer import replace_placeholders

# # # # TEMPLATE_PATH = "./templates/informe_plantilla.docx"   # Or wherever your template is located
# # # # OUTPUT_PATH = "output/output.docx"

# # # TEMPLATE_PATH = os.path.join(BASE_DIR, "reports", "templates", "informe_plantilla.docx")
# # # OUTPUT_DIR = os.path.join(BASE_DIR, "output")
# # # os.makedirs(OUTPUT_DIR, exist_ok=True)
# # # OUTPUT_PATH = os.path.join(OUTPUT_DIR, "reports", "output.docx")


# # # def main():
# #     # import sys
# #     # if len(sys.argv) < 2:
# #         # print("❌ Usage: python main.py <paciente_id>")
# #         # return

# #     # user_id = int(sys.argv[1])
# #     # columns, data = get_column_names_and_data(user_id)

# #     # if data:
# #         # # ✅ Define replacements FIRST
# #         # replacements = {
# #         # key: str(value) if value is not None and str(value).strip() != "" else "n/a"
# #         # for key, value in data[0].items()
# #         # }

# #         # # ✅ THEN call the function
# #         # replace_placeholders(TEMPLATE_PATH, OUTPUT_PATH, replacements)
# #         # print("✅ Document created: output/output.docx")
# #     # else:
# #         # print("❌ No data found for that ID.")

# # # if __name__ == "__main__":
# #     # main()
