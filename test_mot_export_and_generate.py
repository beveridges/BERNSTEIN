import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import sqlite3
from reports.generate_report import ReportGenerator
from reports.plotters.plot_joint_range import JointRangePlotter

from helpers.prueba_helpers import get_prueba_metadata, build_report_replacements
from reports.doc_report_writer import replace_placeholders


import io
import sys
import unicodedata
from io import BytesIO


# SETTINGS
PRUEBA_CONTADOR_ID = 24
DB_PATH = os.path.join(os.path.dirname(__file__), "sqlite", "bmcdatabase.db")
EXPORT_DIR = os.path.join(os.path.dirname(__file__), "test_exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

# TEMPLATE_PATH = os.path.join(
#     r"C:\Users\Scott\Dropbox\__PROJECTS__\BERNSTEIN\reports\templates", "informe_plantilla.docx")
# template_path = TEMPLATE_PATH

template_path = r"C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/reports/templates/informe_plantilla.docx"
assert os.path.exists(template_path), f"🚫 Template not found: {template_path}"


def get_paciente_id_from_prueba(prueba_contador_id, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT paciente_id FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None


def normalize_string(s):
    return unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('utf-8').lower().replace(" ", "").replace("/", "")


def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    rows = cursor.fetchall()
    conn.close()

    ejercicio_map = {
        "flexionextension": "flex",
        "abduccionaduccion": "abd",
        "rotacionintrotacionext": "rot"
    }

    mot_data = []
    for resultado_id, ejercicio, blob in rows:
        if blob:
            try:
                df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
                if "time" not in df.columns:
                    sampling_interval = 1 / 60.0
                    df.insert(
                        0, "time", [i * sampling_interval for i in range(len(df))])
                key = normalize_string(ejercicio)
                motion_type = ejercicio_map.get(key)
                if motion_type:
                    mot_data.append({
                        "resultado_id": resultado_id,
                        "ejercicio": motion_type,
                        "data": df
                    })
                else:
                    print(
                        f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
            except Exception as e:
                print(
                    f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
        else:
            print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")
    return mot_data


def plot_all_motions_per_shoulder(mot_data_list, output_target, shoulder_label):
    """
    Create one image for HI or HD with 3 subplots (flex, abd, rot).
    The image can be saved to disk or to a BytesIO buffer.
    """
    from reports.plotters.plot_joint_range import JointRangePlotter

    import matplotlib.pyplot as plt

    motion_map = {
        "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
        "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
    }

    config_keys = {
        "flex": "flexion_extension",
        "abd": "abduccion_aduccion",
        "rot": "rotacion_interna_externa"
    }

    plot_labels = {
        "flex": "Flexión/Extensión",
        "abd": "Abducción/Aducción",
        "rot": "Rotación Interna/Externa"
    }

    fig, axes = plt.subplots(3, 1, figsize=(8, 9))
    set_colors = {1: "red", 2: "darkred", 3: "salmon"}

    for idx, motion_type in enumerate(["flex", "abd", "rot"]):
        ax = axes[idx]
        plot_label = plot_labels[motion_type]
        column = motion_map[shoulder_label][motion_type]

        plotter = JointRangePlotter(config_keys[motion_type])
        ax.set_title(f"{shoulder_label} - {plot_label}")

        # Draw background zones
        for start, end, color, _ in plotter.config.get("zones", []):
            ax.axhspan(start, end, facecolor=color, alpha=0.2)

        # Plot each matching motion set
        for entry in mot_data_list:
            if entry["ejercicio"] != motion_type:
                continue
            df = entry["data"]
            set_number = entry.get("set", 1)  # default to 1 if not set
            if column in df.columns:
                df["time"] = df["time"] - df["time"].iloc[0]
                ax.plot(df["time"], df[column],
                        label=f"Set {set_number}",
                        color=set_colors.get(set_number, "black"))
            else:
                print(
                    f"⚠️ Missing column '{column}' in resultado_id={entry['resultado_id']}")

        ax.set_ylabel("Ángulo (°)")
        ax.grid(True)

    axes[-1].set_xlabel("Tiempo (s)")
    handles, labels = axes[0].get_legend_handles_labels()
    if handles:
        axes[0].legend(handles, labels, loc="upper right")

    plt.tight_layout()

    # Save to BytesIO or file path
    if hasattr(output_target, "write"):
        fig.savefig(output_target, format="png", dpi=300)
        output_target.seek(0)
    else:
        fig.savefig(output_target, dpi=300)
        print(f"✅ Saved plot to {output_target}")
    plt.close()


def generate_report_for_prueba(prueba_contador_id):
    paciente_id = get_paciente_id_from_prueba(prueba_contador_id)
    if not paciente_id:
        print(
            f"❌ No paciente found for prueba_contador_id={prueba_contador_id}")
        return

    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
    ReportGenerator.generate(paciente_id, output_path,
                             prueba_contador_id, db_choice="SQLite")
    print(f"📄 Report generated: {output_path}")


# ---- MAIN EXECUTION ----
if __name__ == "__main__":
    # 1. Extract .mot data
    mot_data = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)

    # 2. Generate joint range plots in memory
    buf_hi = BytesIO()
    buf_hd = BytesIO()
    plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
    plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")

    # 3. Prepare replacements and image_map
    meta = get_prueba_metadata(PRUEBA_CONTADOR_ID)
    replacements = build_report_replacements(meta)
    image_map = {
        "joint_range_hi": buf_hi,
        "joint_range_hd": buf_hd
    }

    # 4. Output path
    paciente_id = get_paciente_id_from_prueba(PRUEBA_CONTADOR_ID)
    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
    # template_path = os.path.join(
        # "templates", "informe_plantilla.docx")  # adjust path if needed

    # 5. Write report
    replace_placeholders(template_path, output_path, replacements, image_map)
    print(f"✅ Report with images saved: {output_path}")

    # print(f"📦 Reading .mot blobs for prueba_contador_id={PRUEBA_CONTADOR_ID}")
    # mot_data = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)

    # if not mot_data:
    #     print("❌ No motion data found. Aborting.")
    #     sys.exit()

    # print("🧪 MOT Data Summary:")
    # for entry in mot_data:
    #     print(
    #         f" - ID: {entry['resultado_id']} | Ejercicio: {entry['ejercicio']} | Columns: {list(entry['data'].columns)}")

    # print(f"📝 Generating report...")
    # from io import BytesIO
    # generate_report_for_prueba(PRUEBA_CONTADOR_ID)

    # buf_hi = BytesIO()
    # buf_hd = BytesIO()

    # plot_all_motions_per_shoulder(mot_data, buf_hi, "HI")
    # plot_all_motions_per_shoulder(mot_data, buf_hd, "HD")

    # print(f"📊 Creating HI and HD plots...")
    # plot_all_motions_per_shoulder(mot_data, os.path.join(
    #     EXPORT_DIR, "HI_AllMotions.png"), "HI")
    # plot_all_motions_per_shoulder(mot_data, os.path.join(
    #     EXPORT_DIR, "HD_AllMotions.png"), "HD")


# # from plot_joint_range import JointRangePlotter
# import numpy as np
# import matplotlib.cm as cm
# import pandas as pd
# import matplotlib.pyplot as plt
# import os
# import sqlite3
# from reports.generate_report import ReportGenerator
# from reports.plotters.plot_joint_range import JointRangePlotter
# import io
# import sys
# import unicodedata


# # ---- SETTINGS ----
# PRUEBA_CONTADOR_ID = 24  # Change to the test ID you want
# DB_PATH = os.path.join(os.path.dirname(__file__), "sqlite", "bmcdatabase.db")
# EXPORT_DIR = os.path.join(os.path.dirname(__file__), "test_exports")
# os.makedirs(EXPORT_DIR, exist_ok=True)

# # ---- FUNCTIONS ----


# def get_paciente_id_from_prueba(prueba_contador_id, db_path=DB_PATH):
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute(
#         "SELECT paciente_id FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
#     row = cursor.fetchone()
#     conn.close()
#     return row[0] if row else None


# def plot_all_motions_per_shoulder(mot_data_list, output_path, shoulder_label):
#     """
#     Create one image for HI or HD with 3 subplots (flex, abd, rot),
#     color-coded per set and showing legends.
#     """
#     import matplotlib.pyplot as plt
#     from reports.plotters.plot_joint_range import JointRangePlotter

#     motion_map = {
#         "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
#         "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
#     }

#     config_keys = {
#         "flex": "flexion_extension",
#         "abd": "abduccion_aduccion",
#         "rot": "rotacion_interna_externa"
#     }

#     plot_labels = {
#         "flex": "Flexión/Extensión",
#         "abd": "Abducción/Aducción",
#         "rot": "Rotación Interna/Externa"
#     }

#     # Define color shades for up to 3 sets
#     if shoulder_label == "HI":
#         color_shades = ["#ff4d4d", "#cc0000", "#800000"]  # Reds
#     else:
#         color_shades = ["#4da6ff", "#0073e6", "#003d66"]  # Blues

#     fig, axes = plt.subplots(3, 1, figsize=(8, 9))

#     for idx, motion_type in enumerate(["flex", "abd", "rot"]):
#         ax = axes[idx]
#         plot_label = plot_labels[motion_type]
#         column = motion_map[shoulder_label][motion_type]

#         plotter = JointRangePlotter(config_keys[motion_type])
#         ax.set_title(f"{shoulder_label} - {plot_label}")

#         # Background color zones
#         for start, end, color, _ in plotter.config.get("zones", []):
#             ax.axhspan(start, end, facecolor=color, alpha=0.2)

#         # Filter only entries matching this motion type
#         curves = [d for d in mot_data_list if d["ejercicio"] == motion_type]

#         for i, entry in enumerate(curves):
#             df = entry["data"]
#             if column in df.columns:
#                 color = color_shades[i % len(color_shades)]
#                 ax.plot(df["time"], df[column],
#                         color=color,
#                         label=f'Set {i + 1}')
#             else:
#                 print(
#                     f"⚠️ Column '{column}' missing in resultado_id={entry['resultado_id']}")

#         ax.set_ylabel("Ángulo (°)")
#         ax.grid(True)
#         ax.legend(loc='upper right', fontsize=9)

#     axes[-1].set_xlabel("Tiempo (s)")
#     plt.tight_layout()
#     plt.savefig(output_path, dpi=300)
#     plt.close()
#     print(f"✅ Saved {shoulder_label} plot to {output_path}")


# # def plot_all_motions_per_shoulder(mot_data_list, output_path, shoulder_label):
# #     """
# #     Create one image for HI or HD with 3 subplots (flex, abd, rot),
# #     where each set is a different shade of red (HI) or blue (HD).
# #     """
# #     motion_map = {
# #         "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
# #         "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
# #     }

# #     config_keys = {
# #         "flex": "flexion_extension",
# #         "abd": "abduccion_aduccion",
# #         "rot": "rotacion_interna_externa"
# #     }

# #     plot_labels = {
# #         "flex": "Flexión/Extensión",
# #         "abd": "Abducción/Aducción",
# #         "rot": "Rotación Interna/Externa"
# #     }

# #     # Define color shades (darker to lighter)
# #     base_cmap = cm.Reds if shoulder_label == "HI" else cm.Blues
# #     color_shades = [base_cmap(i) for i in np.linspace(0.3, 0.9, 3)]

# #     fig, axes = plt.subplots(3, 1, figsize=(8, 9))

# #     for idx, motion_type in enumerate(["flex", "abd", "rot"]):
# #         ax = axes[idx]
# #         plot_label = plot_labels[motion_type]
# #         column = motion_map[shoulder_label][motion_type]

# #         plotter = JointRangePlotter(config_keys[motion_type])
# #         ax.set_title(f"{shoulder_label} - {plot_label}")

# #         # Background color zones
# #         for start, end, color, _ in plotter.config.get("zones", []):
# #             ax.axhspan(start, end, facecolor=color, alpha=0.2)

# #         # Group curves by set number to assign consistent colors
# #         curves = [
# #             entry for entry in mot_data_list if entry["ejercicio"] == motion_type]

# #         # for i, entry in enumerate(curves):
# #         #     df = entry["data"]
# #         #     if column in df.columns:
# #         #         color = color_shades[i % len(color_shades)]
# #         #         ax.plot(df["time"], df[column], color=color,
# #         #                 label=f'Set {i+1} (ID {entry["resultado_id"]})')
# #         #     else:
# #         #         print(
# #         #             f"⚠️ Column '{column}' missing in resultado_id={entry['resultado_id']}")

# #         ax.set_ylabel("Ángulo (°)")
# #         ax.grid(True)

# #     axes[-1].set_xlabel("Tiempo (s)")
# #     plt.tight_layout()
# #     plt.show()
#     # fig.savefig(output_path, dpi=300)
#     # plt.close()
#     # print(f"✅ Saved {shoulder_label} plot to {output_path}")


# # def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
# #     """
# #     Extracts .mot motion capture files stored as BLOBs in the database for a given prueba_contador_id,
# #     decodes them in memory as pandas DataFrames, and tags each with its normalized exercise type.
# #     """
# #     def normalize_string(s):
# #         return unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('utf-8')\
# #             .lower().replace(" ", "").replace("/", "").replace("ó", "o")

# #     ejercicio_map = {
# #         "flexionextension": "flex",
# #         "abduccionaduccion": "abd",
# #         "rotacionintrotacionext": "rot"
# #     }

# #     import sqlite3
# #     conn = sqlite3.connect(db_path)
# #     cursor = conn.cursor()

# #     cursor.execute("""
# #         SELECT resultado_id, ejercicio, motion_file
# #         FROM PruebaResultados
# #         WHERE prueba_contador_id = ?
# #     """, (prueba_contador_id,))
# #     rows = cursor.fetchall()
# #     conn.close()

# #     mot_data = []

# #     for resultado_id, ejercicio, blob in rows:
# #         if blob:
# #             try:
# #                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
# #                 if "time" not in df.columns:
# #                     sampling_interval = 1 / 60.0  # 60 Hz sampling rate
# #                     df.insert(
# #                         0, "time", [i * sampling_interval for i in range(len(df))])

# #                 normalized_key = normalize_string(ejercicio)
# #                 motion_type = ejercicio_map.get(normalized_key)

# #                 if motion_type:
# #                     mot_data.append({
# #                         "resultado_id": resultado_id,
# #                         "ejercicio": motion_type,
# #                         "data": df
# #                     })
# #                 else:
# #                     print(
# #                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
# #             except Exception as e:
# #                 print(
# #                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
# #         else:
# #             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

# #     # Optional summary
# #     if mot_data:
# #         print("🧪 MOT Data Summary:")
# #         for item in mot_data:
# #             print(
# #                 f" - ID: {item['resultado_id']} | Ejercicio: {item['ejercicio']} | Columns: {list(item['data'].columns)}")
# #     else:
# #         print("❌ No valid .mot data extracted from database.")

# #     return mot_data

# # def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
# #     """
# #     Extracts and parses .mot files stored as BLOBs in the PruebaResultados table.
# #     Returns a list of dictionaries containing resultado_id, ejercicio (mapped), and parsed DataFrame.
# #     """
# #     conn = sqlite3.connect(db_path)
# #     cursor = conn.cursor()

# #     cursor.execute("""
# #         SELECT resultado_id, ejercicio, motion_file
# #         FROM PruebaResultados
# #         WHERE prueba_contador_id = ?
# #     """, (prueba_contador_id,))
# #     rows = cursor.fetchall()
# #     conn.close()

# #     mot_data = []

# #     ejercicio_map = {
# #         "flexion_extension": "flex",
# #         "abduccion_aduccion": "abd",
# #         "rotacionint_rotacionext": "rot"
# #     }

# #     def normalize_string(s):

# #         return unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('utf-8').lower().replace(" ", "").replace("/", "").replace("ó", "o")

# #     # ejercicio_map = {
# #     #     "Flexión_Extensión": "flex",
# #     #     "Abducción_Aducción": "abd",
# #     #     "RotaciónInt_RotaciónExt": "rot"
# #     # }

# #     for resultado_id, ejercicio, blob in rows:
# #         if blob:
# #             try:
# #                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)

# #                 if "time" not in df.columns:
# #                     sampling_interval = 1 / 60.0  # 60Hz sampling frequency
# #                     df.insert(
# #                         0, "time", [i * sampling_interval for i in range(len(df))])

# #                 motion_type = ejercicio_map.get(ejercicio.strip(), None)
# #                 if motion_type:
# #                     mot_data.append({
# #                         "resultado_id": resultado_id,
# #                         "ejercicio": motion_type,
# #                         "data": df
# #                     })
# #                 else:
# #                     print(
# #                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
# #             except Exception as e:
# #                 print(
# #                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
# #         else:
# #             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

# #     return mot_data


# # def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
# #     """
# #     Extracts and parses .mot files stored as BLOBs in the PruebaResultados table.
# #     Returns a list of dictionaries containing resultado_id, ejercicio (mapped), and parsed DataFrame.
# #     """
# #     conn = sqlite3.connect(db_path)
# #     cursor = conn.cursor()

# #     cursor.execute("""
# #         SELECT resultado_id, ejercicio, motion_file
# #         FROM PruebaResultados
# #         WHERE prueba_contador_id = ?
# #     """, (prueba_contador_id,))
# #     rows = cursor.fetchall()
# #     conn.close()

# #     mot_data = []

# #     ejercicio_map = {
# #         "Flexión_Extensión": "flex",
# #         "Abducción_Aducción": "abd",
# #         "RotaciónInt_RotaciónExt": "rot"
# #     }

# #     for resultado_id, ejercicio, blob in rows:
# #         if blob:
# #             try:
# #                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)

# #                 if "time" not in df.columns:
# #                     sampling_interval = 1 / 60.0  # 60Hz sampling frequency
# #                     df.insert(0, "time", [i * sampling_interval for i in range(len(df))])

# #                 motion_type = ejercicio_map.get(ejercicio.strip(), None)
# #                 if motion_type:
# #                     mot_data.append({
# #                         "resultado_id": resultado_id,
# #                         "ejercicio": motion_type,
# #                         "data": df
# #                     })
# #                 else:
# #                     print(f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
# #             except Exception as e:
# #                 print(f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
# #         else:
# #             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

# #     return mot_data
# # def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
# #     conn = sqlite3.connect(db_path)
# #     cursor = conn.cursor()

# #     cursor.execute("""
# #         SELECT resultado_id, ejercicio, motion_file
# #         FROM PruebaResultados
# #         WHERE prueba_contador_id = ?
# #     """, (prueba_contador_id,))
# #     rows = cursor.fetchall()
# #     conn.close()

# #     mot_data = []

# #     ejercicio_map = {
# #         "Flexión_Extensión": "flex",
# #         "Abducción_Aducción": "abd",
# #         "RotaciónInt_RotaciónExt": "rot"
# #     }

# #     for resultado_id, ejercicio, blob in rows:
# #         if blob:
# #             try:
# #                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
# #                 if "time" not in df.columns:
# #                     sampling_interval = 1 / 60.0
# #                     df.insert(
# #                         0, "time", [i * sampling_interval for i in range(len(df))])
# #                 mot_data.append({
# #                     "resultado_id": resultado_id,
# #                     "ejercicio": ejercicio_map.get(ejercicio, ejercicio),
# #                     "data": df
# #                 })
# #             except Exception as e:
# #                 print(
# #                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
# #         else:
# #             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")
# #     return mot_data

# # def extract_mot_files(prueba_contador_id, db_path=DB_PATH):
# #     conn = sqlite3.connect(db_path)
# #     cursor = conn.cursor()

# #     cursor.execute("""
# #         SELECT resultado_id, ejercicio, motion_file
# #         FROM PruebaResultados
# #         WHERE prueba_contador_id = ?
# #     """, (prueba_contador_id,))
# #     rows = cursor.fetchall()

# #     saved_files = []

# #     for resultado_id, ejercicio, blob in rows:
# #         if blob:
# #             safe_name = ejercicio.replace("/", "_").replace(" ", "")
# #             filename = f"{safe_name}_{resultado_id}.mot"
# #             filepath = os.path.join(EXPORT_DIR, filename)
# #             with open(filepath, "wb") as f:
# #                 f.write(blob)
# #             saved_files.append(filepath)
# #             print(f"✅ Extracted: {filepath}")
# #         else:
# #             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

# #     conn.close()
# #     return saved_files


# def generate_report_for_prueba(prueba_contador_id):
#     paciente_id = get_paciente_id_from_prueba(prueba_contador_id)
#     if not paciente_id:
#         print(
#             f"❌ No paciente found for prueba_contador_id={prueba_contador_id}")
#         return

#     # ✅ Print metadata before generating the report
#     print_paciente_metadata(paciente_id, prueba_contador_id)

#     output_path = os.path.join(
#         EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
#     # ReportGenerator.generate(paciente_id, output_path, db_choice="SQLite")
#     ReportGenerator.generate(paciente_id, output_path,
#                              prueba_contador_id, db_choice="SQLite")
#     print(f"📄 Report generated: {output_path}")


# def print_paciente_metadata(paciente_id, prueba_contador_id, db_choice="SQLite"):
#     from database.db import get_connection
#     conn = get_connection(db_choice)
#     cursor = conn.cursor()

#     # 📄 Fetch basic patient info
#     cursor.execute("""
#         SELECT paciente_id, nombre, apellido_1, apellido_2, cedula,
#                genero, consentimiento_informado
#         FROM Pacientes
#         WHERE paciente_id = ?
#     """, (paciente_id,))
#     paciente = cursor.fetchone()
#     if not paciente:
#         print("❌ Paciente not found.")
#         conn.close()
#         return

#     (pid, nombre, ap1, ap2, cedula, genero, consentimiento) = paciente

#     print("\n📄 === PACIENTE ===")
#     print(f"   ID: {pid}")
#     print(f"   Nombre: {nombre} {ap1} {ap2}")
#     print(f"   Cédula: {cedula}")
#     print(f"   Género: {genero}")
#     print(
#         f"   Consentimiento informado: {'Sí' if consentimiento == 1 else 'No'}")

#     # 🔎 Fetch responsable_id from Pruebas
#     cursor.execute("""
#         SELECT responsable_id FROM Pruebas WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     row = cursor.fetchone()
#     responsable_id = row[0] if row else None

#     # 🏥 Responsable (Entidad or Médico)
#     print("\n🏥 === RESPONSABLE ===")
#     if responsable_id:
#         cursor.execute("""
#             SELECT nombre, correo, numero_contrato, fecha_contrato,
#                    direccion, telefono, tipo, especialidad
#             FROM Responsables
#             WHERE responsable_id = ?
#         """, (responsable_id,))
#         responsable = cursor.fetchone()
#         if responsable:
#             print(f"   Nombre: {responsable[0]}")
#             print(f"   Correo: {responsable[1]}")
#             print(f"   Contrato #: {responsable[2]}")
#             print(f"   Fecha contrato: {responsable[3]}")
#             print(f"   Dirección: {responsable[4]}")
#             print(f"   Teléfono: {responsable[5]}")
#             print(f"   Tipo: {responsable[6]}")
#             print(f"   Especialidad: {responsable[7]}")
#         else:
#             print("   ❌ Responsable not found.")
#     else:
#         print("   ⚠️ No responsable assigned for this prueba.")

#     conn.close()


# def categorize_mot_files_by_shoulder(mot_files):
#     mapping = {"1": "flex", "2": "abd", "3": "rot"}
#     categorized = {
#         "HI": {"flex": [], "abd": [], "rot": []},
#         "HD": {"flex": [], "abd": [], "rot": []}
#     }

#     for filepath in mot_files:
#         filename = os.path.basename(filepath)
#         parts = filename.split("_")

#         if len(parts) >= 6:
#             side = parts[2]  # HI / HD / HA
#             exercise_code = parts[5].split(".")[0]
#             motion_type = mapping.get(exercise_code)

#             if motion_type:
#                 if side == "HI":
#                     categorized["HI"][motion_type].append(filepath)
#                 elif side == "HD":
#                     categorized["HD"][motion_type].append(filepath)
#                 elif side == "HA":
#                     # Apply to both sides
#                     categorized["HI"][motion_type].append(filepath)
#                     categorized["HD"][motion_type].append(filepath)

#     return categorized  # <== DON'T FORGET THIS LINE!


# # def categorize_mot_files_by_shoulder(mot_files):
# #     mapping = {"1": "flex", "2": "abd", "3": "rot"}
# #     categorized = {"HI": {"flex": [], "abd": [], "rot": []},
# #                    "HD": {"flex": [], "abd": [], "rot": []}}

# #     for filepath in mot_files:
# #         filename = os.path.basename(filepath)
# #         parts = filename.split("_")

# #         # Must be at least: [MN, SB, HI, date, set, exercise]
# #         if len(parts) >= 6:
# #             side = parts[2]
# #             exercise_code = parts[5].split(".")[0]
# #             motion_type = mapping.get(exercise_code)

# #             # if motion_type and side in ["HI", "HD"]:
# #             #     categorized[side][motion_type].append(filepath)

# #         if motion_type:
# #             if side == "HI":
# #                 categorized["HI"][motion_type].append(filepath)
# #             elif side == "HD":
# #                 categorized["HD"][motion_type].append(filepath)
# #             elif side == "HA":
# #                 # Split into both sides
# #                 categorized["HI"][motion_type].append(filepath)
# #                 categorized["HD"][motion_type].append(filepath)
# #     return categorized


# def plot_all_motions_per_shoulder(mot_data_list, output_path, shoulder_label):
#     """
#     Create one image for HI or HD with 3 subplots (flex, abd, rot).
#     """
#     motion_map = {
#         "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
#         "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
#     }

#     config_keys = {
#         "flex": "flexion_extension",
#         "abd": "abduccion_aduccion",
#         "rot": "rotacion_interna_externa"
#     }

#     plot_labels = {
#         "flex": "Flexión/Extensión",
#         "abd": "Abducción/Aducción",
#         "rot": "Rotación Interna/Externa"
#     }

#     fig, axes = plt.subplots(3, 1, figsize=(8, 9))

#     for idx, motion_type in enumerate(["flex", "abd", "rot"]):
#         ax = axes[idx]
#         plot_label = plot_labels[motion_type]
#         column = motion_map[shoulder_label][motion_type]

#         plotter = JointRangePlotter(config_keys[motion_type])
#         ax.set_title(f"{shoulder_label} - {plot_label}")

#         # Background color zones
#         for start, end, color, _ in plotter.config.get("zones", []):
#             ax.axhspan(start, end, facecolor=color, alpha=0.2)

#         # Plot relevant in-memory data
#         for entry in mot_data_list:
#             if entry["ejercicio"] != motion_type:
#                 continue
#             df = entry["data"]
#             if column in df.columns:
#                 ax.plot(df["time"], df[column],
#                         label=f'ID {entry["resultado_id"]}')
#             else:
#                 print(
#                     f"⚠️ Column '{column}' missing in resultado_id={entry['resultado_id']}")

#         ax.set_ylabel("Ángulo (°)")
#         ax.grid(True)

#     axes[-1].set_xlabel("Tiempo (s)")
#     plt.tight_layout()
#     plt.show()
#     # fig.savefig(output_path, dpi=300)
#     # plt.close()
#     # print(f"✅ Saved {shoulder_label} plot to {output_path}")


# # ---- RUN ----
# if __name__ == "__main__":
#     print(f"📦 Reading .mot blobs for prueba_contador_id={PRUEBA_CONTADOR_ID}")

#     # Step 1: Extract in-memory .mot files
#     mot_data = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)

#     print("🧪 MOT Data Summary:")
#     for entry in mot_data:
#         print(
#             f" - ID: {entry['resultado_id']} | Ejercicio: {entry['ejercicio']} | Columns: {entry['data'].columns.tolist()}")

#     if not mot_data:
#         print("❌ No motion data found. Aborting.")
#         sys.exit()

#     # Step 2: Generate the report (unchanged)
#     print(f"📝 Generating report...")
#     generate_report_for_prueba(PRUEBA_CONTADOR_ID)

#     # Step 3: Generate HI and HD plots using same data (for SB case or test)
#     print(f"📊 Creating HI and HD plots from in-memory data...")
#     plot_all_motions_per_shoulder(
#         mot_data,
#         os.path.join(EXPORT_DIR, "HI_AllMotions.png"),
#         "HI"
#     )
#     plot_all_motions_per_shoulder(
#         mot_data,
#         os.path.join(EXPORT_DIR, "HD_AllMotions.png"),
#         "HD"
#     )

#     # print(
#     #     f"📦 Extracting .mot files for prueba_contador_id={PRUEBA_CONTADOR_ID}")
#     # extract_mot_files(PRUEBA_CONTADOR_ID)

#     # print(f"📝 Generating report...")
#     # generate_report_for_prueba(PRUEBA_CONTADOR_ID)

#     # mot_data = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)

#     # Split into HI / HD — assuming symmetry type is known
#     # For now, assume all are HA and plot to both HI and HD
#     # plot_all_motions_per_shoulder(mot_data, os.path.join(
#     #     EXPORT_DIR, "HI_AllMotions.png"), "HI")
#     # plot_all_motions_per_shoulder(mot_data, os.path.join(
#     #     EXPORT_DIR, "HD_AllMotions.png"), "HD")

#     # mot_files = extract_mot_files(PRUEBA_CONTADOR_ID)
#     # grouped = categorize_mot_files_by_shoulder(mot_files)

#     # plot_all_motions_per_shoulder(grouped["HI"], os.path.join(
#     #     EXPORT_DIR, "HI_AllMotions.png"), "HI")
#     # plot_all_motions_per_shoulder(grouped["HD"], os.path.join(
#     #     EXPORT_DIR, "HD_AllMotions.png"), "HD")

#     # mot_files = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)

#     # if not mot_files:
#     #     print("❌ No .mot files were extracted. Aborting plotting.")
#     # else:
#     #     grouped = categorize_mot_files_by_shoulder(mot_files)
#     #     if grouped:
#     #         if "HI" in grouped:
#     #             plot_all_motions_per_shoulder(grouped["HI"], os.path.join(
#     #                 EXPORT_DIR, "HI_AllMotions.png"), "HI")
#     #         if "HD" in grouped:
#     #             plot_all_motions_per_shoulder(grouped["HD"], os.path.join(
#     #                 EXPORT_DIR, "HD_AllMotions.png"), "HD")
#     #     else:
#     #         print("❌ Failed to categorize .mot files. Check file names or structure.")
