import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import sqlite3
from reports.generate_report import ReportGenerator
from reports.plotters.plot_joint_range import JointRangePlotter

from helpers.prueba_helpers import get_prueba_metadata, build_report_replacements
from reports.doc_report_writer import replace_placeholders
from reports.plotters.plot_tiempo_de_perm import plot_tiempo_de_permanencia_grid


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
    for idx, (resultado_id, ejercicio, blob) in enumerate(rows):
        if blob:
            try:
                df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
                if "time" not in df.columns:
                    sampling_interval = 1 / 60.0
                    df.insert(
                        0, "time", [i * sampling_interval for i in range(len(df))])

                key = normalize_string(ejercicio)
                motion_type = ejercicio_map.get(key)

                # ✅ Compute set number (groups of 3: flex/abd/rot)
                set_number = ((resultado_id - 1) // 3) + 1

                if motion_type:
                    mot_data.append({
                        "resultado_id": resultado_id,
                        "ejercicio": motion_type,
                        "set": set_number,
                        "data": df,
                        "filename": f"{resultado_id}_{ejercicio}.mot"
                    })
                    print(
                        f"✅ Extracted resultado_id={resultado_id}, ejercicio={motion_type}, set={set_number}")
                else:
                    print(
                        f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")

            except Exception as e:
                print(
                    f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
        else:
            print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

    return mot_data


# def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     rows = cursor.fetchall()
#     conn.close()

#     ejercicio_map = {
#         "flexionextension": "flex",
#         "abduccionaduccion": "abd",
#         "rotacionintrotacionext": "rot"
#     }

#     mot_data = []
#     for resultado_id, ejercicio, blob in rows:
#         if blob:
#             try:
#                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
#                 if "time" not in df.columns:
#                     sampling_interval = 1 / 60.0
#                     df.insert(
#                         0, "time", [i * sampling_interval for i in range(len(df))])

#                 key = normalize_string(ejercicio)
#                 motion_type = ejercicio_map.get(key)
#                 if not motion_type:
#                     print(
#                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
#                     continue

#                 # Extract set number from second-to-last digit of resultado_id
#                 resultado_str = str(resultado_id)
#                 try:
#                     # Customize this logic if needed
#                     set_number = int(resultado_str[-2])
#                 except Exception:
#                     set_number = 1

#                 mot_data.append({
#                     "resultado_id": resultado_id,
#                     "ejercicio": motion_type,
#                     "data": df,
#                     "filename": f"{resultado_id}_{ejercicio}.mot",
#                     "set": set_number  # ✅ CRITICAL FIX
#                 })

#                 print(
#                     f"✅ Extracted resultado_id={resultado_id}, ejercicio={motion_type}, set={set_number}")

#             except Exception as e:
#                 print(
#                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
#         else:
#             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     rows = cursor.fetchall()
#     conn.close()

#     ejercicio_map = {
#         "flexionextension": "flex",
#         "abduccionaduccion": "abd",
#         "rotacionintrotacionext": "rot"
#     }

#     mot_data = []
#     for resultado_id, ejercicio, blob in rows:
#         if blob:
#             try:
#                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
#                 if "time" not in df.columns:
#                     sampling_interval = 1 / 60.0
#                     df.insert(
#                         0, "time", [i * sampling_interval for i in range(len(df))])

#                 key = normalize_string(ejercicio)
#                 motion_type = ejercicio_map.get(key)
#                 if not motion_type:
#                     print(
#                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
#                     continue

#                 # Simulate filename for consistency
#                 filename = f"{resultado_id}_{ejercicio}.mot"

#                 # Try to extract set number from second-last digit of resultado_id
#                 resultado_str = str(resultado_id)
#                 set_number = int(
#                     resultado_str[-2]) if len(resultado_str) >= 2 else 1

#                 mot_data.append({
#                     "resultado_id": resultado_id,
#                     "ejercicio": motion_type,
#                     "data": df,
#                     "filename": filename,
#                     "set": set_number
#                 })

#             except Exception as e:
#                 print(
#                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
#         else:
#             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")
#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id, db_path=DB_PATH):
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))
#     rows = cursor.fetchall()
#     conn.close()

#     ejercicio_map = {
#         "flexionextension": "flex",
#         "abduccionaduccion": "abd",
#         "rotacionintrotacionext": "rot"
#     }

#     mot_data = []
#     for resultado_id, ejercicio, blob in rows:
#         if blob:
#             try:
#                 df = pd.read_csv(io.BytesIO(blob), sep="\t", skiprows=6)
#                 if "time" not in df.columns:
#                     sampling_interval = 1 / 60.0
#                     df.insert(
#                         0, "time", [i * sampling_interval for i in range(len(df))])
#                 key = normalize_string(ejercicio)
#                 motion_type = ejercicio_map.get(key)
#                 if motion_type:
#                     mot_data.append({
#                         "resultado_id": resultado_id,
#                         "ejercicio": motion_type,
#                         "data": df,
#                         "filename": f"{resultado_id}_{ejercicio}.mot"
#                     })
#                 else:
#                     print(
#                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")
#             except Exception as e:
#                 print(
#                     f"❌ Failed to parse BLOB resultado_id={resultado_id}: {e}")
#         else:
#             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")
#     return mot_data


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

    color_palettes = {
        "HI": {1: "#ff9999", 2: "#cc0000", 3: "#990000"},  # 3 reds
        "HD": {1: "#99ccff", 2: "#3366cc", 3: "#003366"}   # 3 blues
    }
    set_colors = color_palettes.get(shoulder_label.upper(), {
                                    1: "gray", 2: "gray", 3: "gray"})

    arrow_labels = {
        "flex": [("(+) Flexión", "up"), ("(–) Extensión", "down")],
        "abd":  [("(+) Abducción", "up"), ("(–) Aducción", "down")],
        "rot":  [("(+) Rotación Externa", "up"), ("(–) Rotación Interna", "down")]
    }

    # Set figure size to match Word image space (≈ 17.25cm x 21.63cm)
    fig, axes = plt.subplots(3, 1, figsize=(6.57, 8.26))

    for idx, motion_type in enumerate(["flex", "abd", "rot"]):
        ax = axes[idx]
        plot_label = plot_labels[motion_type]
        column = motion_map[shoulder_label][motion_type]

        plotter = JointRangePlotter(config_keys[motion_type])
        zones = plotter.config.get("zones", [])
        ax.set_title(f"{shoulder_label} - {plot_label}")

        # Draw background zones and determine Y-axis limits
        y_min = float('inf')
        y_max = float('-inf')
        for start, end, color, _ in zones:
            ax.axhspan(start, end, facecolor=color, alpha=0.2)
            y_min = min(y_min, start)
            y_max = max(y_max, end)
        ax.set_ylim(y_min, y_max)

        # Collect all matching entries for this motion type
        motion_entries = [
            entry for entry in mot_data_list if entry["ejercicio"] == motion_type]

        for set_index, entry in enumerate(motion_entries):
            df = entry["data"]
            if column in df.columns:
                df["time"] = df["time"] - df["time"].iloc[0]
                ax.plot(df["time"], df[column],
                        label=f"Set {set_index + 1}",
                        color=set_colors.get(set_index + 1, "black"))
            else:
                print(
                    f"⚠️ Missing column '{column}' in resultado_id={entry.get('resultado_id')}")

        ax.set_ylabel("Ángulo (°)")

        # Ensure axis limits are ready
        ax.set_ylim(y_min, y_max)
        ax.set_xlim(auto=True)

        # Calculate centered arrow positions
        y_mid = (y_min + y_max) / 2
        y_range = y_max - y_min
        xlim = ax.get_xlim()
        x_center = (xlim[0] + xlim[1]) / 2
        x_arrow = x_center
        x_text = x_center + (xlim[1] - xlim[0]) * \
            0.015  # small right offset for label

        # Add centered vertical arrows and labels
        for label_text, direction in arrow_labels[motion_type]:
            if direction == "up":
                y_pos = y_mid + y_range * 0.05
                dy = y_range * 0.25  # ⬆️ longer arrow
            else:
                y_pos = y_mid - y_range * 0.05
                dy = -y_range * 0.25

            # Draw arrow
            ax.annotate(
                "", xy=(x_arrow, y_pos + dy), xytext=(x_arrow, y_pos),
                arrowprops=dict(arrowstyle="->", color="gray", lw=1.8)
            )

            # Add label to the side
            ax.text(x_text, y_pos + dy / 2, label_text,
                    va="center", ha="left", fontsize=9, color="gray")

        ax.grid(True)

        handles, labels = ax.get_legend_handles_labels()
        if handles:
            ax.legend(handles, labels, loc="upper right")

    axes[-1].set_xlabel("Tiempo (s)")
    handles, labels = axes[0].get_legend_handles_labels()
    if handles:
        axes[0].legend(handles, labels, loc="upper right")

    plt.tight_layout()

    if hasattr(output_target, "write"):
        fig.savefig(output_target, format="png", dpi=300, bbox_inches='tight')
        output_target.seek(0)
    else:
        fig.savefig(output_target, dpi=300, bbox_inches='tight')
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

    # ⏱ Generate Tiempo de Permanencia plot from raw .mot motion data
    print("📊 Creating Tiempo de Permanencia plot...")
    for entry in mot_data:
        print(
            f"📌 resultado_id={entry['resultado_id']} set={entry.get('set')} ejercicio={entry['ejercicio']}")

    buf_perm = plot_tiempo_de_permanencia_grid(mot_data, show_debug=True)
    image_map["tiempo_permanencia"] = buf_perm
    print("✅ Tiempo de Permanencia plot added to image map.")

    # 4. Output path
    paciente_id = get_paciente_id_from_prueba(PRUEBA_CONTADOR_ID)
    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")
    # template_path = os.path.join(
    # "templates", "informe_plantilla.docx")  # adjust path if needed

    print("🧪 Checking image_map buffers:")
    for k, v in image_map.items():
        print(f"  {k}: {'✅ OK' if hasattr(v, 'seek') else '❌ INVALID'}")

    # 5. Write report
    replace_placeholders(template_path, output_path, replacements, image_map)
    print(f"✅ Report with images saved: {output_path}")
