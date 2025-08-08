# from helpers.mot_loader import load_mot_file_to_df  # 🔁 adjust to your actual path
import re
from database.db import get_connection
import tempfile
import io
import os
import matplotlib.pyplot as plt
import pandas as pd
import sqlite3
import unicodedata

# -- CUSTOM ---------------------

from helpers.prueba_helpers import get_prueba_metadata, build_report_replacements, generate_statistical_placeholders
from reports.doc_report_writer import replace_placeholders

from reports.plotters.joint_range_plotter import JointRangePlotter
from reports.plotters.tiempo_de_permanencia_plotter import TiempoPermanenciaPlotter
from reports.plotters.radar_plotter import RadarPlotter
from reports.plotters.angle_velocity_plotter import AngleVelocityPlotter
from reports.plotters.angle_acceleration_plotter import AngleAccelerationPlotter

from utilities.path_utils import base_path

# SETTINGS
PRUEBA_CONTADOR_ID = 69
DB_PATH = base_path("sqlite", "bmcdatabase.db")
EXPORT_DIR = base_path("test_exports")
template_path = base_path("reports", "templates", "informe_plantilla.docx")

if not os.path.exists(template_path):
    raise FileNotFoundError(f"🚫 Template not found: {template_path}")

if not os.path.exists(EXPORT_DIR):
    os.makedirs(EXPORT_DIR)


# def load_mot_file_to_df(file_path):
#     return pd.read_csv(file_path, sep="\t", comment="#", skip_blank_lines=True)


def debug_print_file_header(file_path, num_lines=10):
    print(f"\n🔍 Debugging file: {file_path}")
    with open(file_path, 'r') as f:
        for i, line in enumerate(f):
            print(f"{i+1:02d}: {line.strip()}")
            if i >= num_lines - 1:
                break


def load_mot_file_to_df(file_path):
    # Dynamically find the line number that contains column headers
    with open(file_path, 'r') as f:
        lines = f.readlines()

    header_row = None
    for i, line in enumerate(lines):
        if line.strip().startswith("time"):  # assumes all mot files have 'time' as first column
            header_row = i
            break

    if header_row is None:
        raise ValueError(f"❌ Could not find header line in: {file_path}")

    try:
        # Skip all lines *before* header_row; use header_row as actual column names
        return pd.read_csv(file_path, sep="\t", skiprows=header_row, header=0, engine="python")
    except Exception as e:
        print(f"❌ Error reading {file_path}: {e}")
        raise


# def load_mot_file_to_df(file_path):
#     # Dynamically skip lines starting with '#' to find where the header begins
#     debug_print_file_header(file_path)

#     with open(file_path, 'r') as f:
#         lines = f.readlines()
#     skiprows = 0
#     for line in lines:
#         if line.startswith("#") or line.strip() == "":
#             skiprows += 1
#         else:
#             break

#     try:
#         return pd.read_csv(file_path, sep="\t", skiprows=skiprows, engine="python")
#     except Exception as e:
#         print(f"❌ Error reading {file_path}: {e}")
#         raise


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


motion_map = {"1": "flex", "2": "abd", "3": "rot"}


def extract_mot_files_from_db(prueba_contador_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file, file_path
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))

    rows = cursor.fetchall()
    mot_data = []

    for row in rows:
        resultado_id, _, blob, original_path = row

        # Extract filename from file_path
        original_filename = os.path.basename(original_path)

        # Extract set_number and motion_digit using regex
        match = re.search(r"_([0-9]+)_([0-9]+)\.mot$", original_filename)
        if not match:
            print(f"⚠️ Could not parse set/motion from: {original_filename}")
            continue

        set_number = int(match.group(1))
        motion_digit = match.group(2)
        motion_type = motion_map.get(motion_digit)

        if not motion_type:
            print(
                f"⚠️ Unknown motion_digit '{motion_digit}' in file: {original_filename}")
            continue

        # Save .mot file temporarily
        temp_filename = f"{resultado_id}_{motion_type}.mot"
        temp_path = os.path.join(tempfile.gettempdir(), temp_filename)

        with open(temp_path, "wb") as f:
            f.write(blob)

        try:
            df = load_mot_file_to_df(temp_path)
        except Exception as e:
            print(
                f"❌ Error reading resultado_id={resultado_id} ({original_filename}): {e}")
            continue

        mot_data.append({
            "resultado_id": resultado_id,
            "motion_type": motion_type,
            "ejercicio": motion_type,
            "set_number": set_number,
            "set": set_number,
            "file_path": temp_path,
            "filename": original_filename,
            "data": df
        })

    cursor.close()
    conn.close()
    return mot_data


# def extract_mot_files_from_db(prueba_contador_id):
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     rows = cursor.fetchall()
#     mot_data = []

#     motion_map = {"1": "flex", "2": "abd", "3": "rot"}

#     for row in rows:
#         resultado_id, _, blob = row

#         resultado_str = str(resultado_id).zfill(2)
#         set_number = int(resultado_str[-2])  # second-to-last digit
#         set_number = set_number = ((resultado_id - 1) // 3) + 1
#         motion_digit = resultado_str[-1]
#         motion_type = motion_map.get(motion_digit)

#         if not motion_type:
#             print(
#                 f"⚠️ Skipping resultado_id {resultado_id}: unknown motion_digit '{motion_digit}'")
#             continue

#         filename = f"{resultado_id}_{motion_type}.mot"
#         temp_dir = tempfile.gettempdir()
#         file_path = os.path.join(temp_dir, filename)

#         with open(file_path, "wb") as f:
#             f.write(blob)

#         try:
#             df = load_mot_file_to_df(file_path)
#         except Exception as e:
#             print(
#                 f"❌ Skipping resultado_id={resultado_id} due to read error: {e}")
#             continue

#         mot_data.append({
#             "resultado_id": resultado_id,
#             "motion_type": motion_type,
#             "ejercicio": motion_type,  # legacy
#             "set_number": set_number,
#             "set": set_number,
#             "file_path": file_path,
#             "filename": filename,
#             "data": df
#         })

#     cursor.close()
#     conn.close()
#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id):
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     rows = cursor.fetchall()
#     mot_data = []

#     motion_map = {"1": "flex", "2": "abd", "3": "rot"}

#     for row in rows:
#         resultado_id, _, blob = row

#         resultado_str = str(resultado_id).zfill(2)
#         set_number = int(resultado_str[-2])  # second-to-last digit
#         motion_digit = resultado_str[-1]
#         motion_type = motion_map.get(motion_digit)

#         if not motion_type:
#             print(
#                 f"⚠️ Skipping resultado_id {resultado_id}: unknown motion_digit '{motion_digit}'")
#             continue

#         filename = f"{resultado_id}_{motion_type}.mot"
#         temp_dir = tempfile.gettempdir()
#         file_path = os.path.join(temp_dir, filename)

#         with open(file_path, "wb") as f:
#             f.write(blob)

#         # ✅ Load .mot content into DataFrame
#         df = load_mot_file_to_df(file_path)

#         mot_data.append({
#             "resultado_id": resultado_id,
#             "motion_type": motion_type,
#             "ejercicio": motion_type,  # legacy compatibility
#             "set_number": set_number,
#             "set": set_number,         # legacy compatibility
#             "file_path": file_path,
#             "filename": filename,
#             "data": df                 # ✅ required by all plotters
#         })

#     cursor.close()
#     conn.close()
#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id):
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     rows = cursor.fetchall()
#     mot_data = []

#     motion_map = {"1": "flex", "2": "abd", "3": "rot"}

#     for row in rows:
#         resultado_id, _, blob = row

#         resultado_str = str(resultado_id).zfill(2)
#         set_number = int(resultado_str[-2])  # second-to-last digit
#         motion_digit = resultado_str[-1]
#         motion_type = motion_map.get(motion_digit)

#         if not motion_type:
#             print(
#                 f"⚠️ Skipping resultado_id {resultado_id}: unknown motion_digit '{motion_digit}'")
#             continue

#         filename = f"{resultado_id}_{motion_type}.mot"
#         temp_dir = tempfile.gettempdir()
#         file_path = os.path.join(temp_dir, filename)

#         with open(file_path, "wb") as f:
#             f.write(blob)

#         mot_data.append({
#             "resultado_id": resultado_id,
#             "motion_type": motion_type,
#             "ejercicio": motion_type,  # ✅ legacy compatibility
#             "set_number": set_number,
#             "set": set_number,         # ✅ legacy compatibility
#             "file_path": file_path,
#             "filename": filename
#         })

#     cursor.close()
#     conn.close()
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
#                     df.insert(0, "time", [i / 60.0 for i in range(len(df))])

#                 key = normalize_string(ejercicio)
#                 motion_type = ejercicio_map.get(key)
#                 set_number = ((resultado_id - 1) // 3) + 1

#                 if motion_type:
#                     mot_data.append({
#                         "resultado_id": resultado_id,
#                         "ejercicio": motion_type,
#                         "set": set_number,
#                         "data": df,
#                         "filename": f"{resultado_id}_{ejercicio}.mot"
#                     })
#                     print(
#                         f"✅ Loaded resultado_id={resultado_id}, {motion_type}, set={set_number}")
#                 else:
#                     print(
#                         f"⚠️ Unknown ejercicio '{ejercicio}' for resultado_id={resultado_id}")

#             except Exception as e:
#                 print(f"❌ Error loading resultado_id={resultado_id}: {e}")
#         else:
#             print(f"⚠️ Empty BLOB for resultado_id={resultado_id}")

#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id):
#     pass
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_blob, file_path
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     rows = cursor.fetchall()
#     mot_data = []

#     motion_map = {"1": "flex", "2": "abd", "3": "rot"}

#     for row in rows:
#         resultado_id, ejercicio, blob, original_path = row

#         # Parse set number and motion type from resultado_id
#         resultado_str = str(resultado_id).zfill(2)
#         set_number = int(resultado_str[-2])  # second-to-last digit
#         motion_digit = resultado_str[-1]     # last digit
#         motion_type = motion_map.get(motion_digit)

#         if not motion_type:
#             print(
#                 f"⚠️ Skipping resultado_id {resultado_id}: unknown motion_digit '{motion_digit}'")
#             continue

#         # Save .mot file to a temp location
#         filename = f"{resultado_id}_{motion_type}.mot"
#         temp_dir = tempfile.gettempdir()
#         file_path = os.path.join(temp_dir, filename)

#         with open(file_path, "wb") as f:
#             f.write(blob)

#         mot_data.append({
#             "resultado_id": resultado_id,
#             "motion_type": motion_type,
#             "set_number": set_number,
#             "file_path": file_path,
#             "filename": filename
#         })

#     cursor.close()
#     conn.close()
#     return mot_data


# def extract_mot_files_from_db(prueba_contador_id):
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#         SELECT resultado_id, ejercicio, motion_file
#         FROM PruebaResultados
#         WHERE prueba_contador_id = ?
#     """, (prueba_contador_id,))

#     rows = cursor.fetchall()
#     mot_data = []

#     motion_map = {"1": "flex", "2": "abd", "3": "rot"}

#     for row in rows:
#         resultado_id, ejercicio, blob = row  # now using motion_file

#         # Parse set number and motion type from resultado_id
#         resultado_str = str(resultado_id).zfill(2)
#         set_number = int(resultado_str[-2])  # second-to-last digit
#         motion_digit = resultado_str[-1]     # last digit
#         motion_type = motion_map.get(motion_digit)

#         if not motion_type:
#             print(
#                 f"⚠️ Skipping resultado_id {resultado_id}: unknown motion_digit '{motion_digit}'")
#             continue

#         # Save .mot file to a temp location
#         filename = f"{resultado_id}_{motion_type}.mot"
#         temp_dir = tempfile.gettempdir()
#         file_path = os.path.join(temp_dir, filename)

#         with open(file_path, "wb") as f:
#             f.write(blob)

#         mot_data.append({
#             "resultado_id": resultado_id,
#             "motion_type": motion_type,
#             "set_number": set_number,
#             "file_path": file_path,
#             "filename": filename
#         })

#     cursor.close()
#     conn.close()
#     return mot_data

# === MAIN EXECUTION ===
if __name__ == "__main__":
    # Step 1: Load motion data
    mot_data = extract_mot_files_from_db(PRUEBA_CONTADOR_ID)
    if not mot_data:
        raise RuntimeError("No .mot data found for this prueba_contador_id")

    # Step 2: Determine patient ID and output location
    paciente_id = get_paciente_id_from_prueba(PRUEBA_CONTADOR_ID)
    output_path = os.path.join(
        EXPORT_DIR, f"reporte_paciente_{paciente_id}.docx")

    # Step 3: Load metadata
    meta = get_prueba_metadata(PRUEBA_CONTADOR_ID)
    replacements = build_report_replacements(meta)
    stats = generate_statistical_placeholders(mot_data, hombro='ambos')
    print(f'STATS: {stats}')
    replacements.update(stats)

    for key in sorted(replacements.keys()):
        if "flex" in key:
            print(f"🟢 FLEX KEY: {key} → {replacements[key]}")

    replacements["tipo_de_informe"] = "INFORME RESUMIDO"

    for m in mot_data:
        print("🧠 motion_type =", m["motion_type"])
        print("📊 columns =", m["data"].columns.tolist())

    print(replacements.keys())

    # Step 4: Generate all plots
    image_map = {}

    debug = False

    plotter = JointRangePlotter(mot_data, hombro="ambos", debug=debug)
    image_map.update(plotter.plot())

    plotter = TiempoPermanenciaPlotter(mot_data, hombro="ambos", debug=debug)
    image_map.update(plotter.plot())
    print(f"IMAGE MAP COUNT AFGTER TIEMPO:  {len(image_map)}   ")

    plotter = RadarPlotter(mot_data, hombro="ambos", debug=debug)
    image_map.update(plotter.plot())

    from collections import Counter
    print(Counter((entry['set'], entry['ejercicio']) for entry in mot_data))

    plotter = AngleVelocityPlotter(mot_data, hombro="ambos", debug=debug)
    image_map.update(plotter.plot())

    plotter = AngleAccelerationPlotter(mot_data, hombro="ambos", debug=debug)
    image_map.update(plotter.plot())

    print(f"IMAGE MAP COUNT:  {len(image_map)}   ")
    print("\n🖼️ Displaying generated plots for sanity check...\n")

    # for key, buf in image_map.items():
    #     if buf and hasattr(buf, "seek"):
    #         buf.seek(0)
    #         img = plt.imread(buf)
    #         plt.figure()
    #         plt.title(key)
    #         plt.imshow(img)
    #         plt.axis("off")
    #         plt.show()
    #     else:
    #         print(f"❌ {key} buffer is empty or invalid.")

    # Step 5: Final check
    print("🧪 Verifying image buffers:")
    for k, v in image_map.items():
        print(f"  {k}: {'✅ OK' if hasattr(v, 'seek') else '❌ INVALID'}")

    # Step 6: Generate Word report
    replace_placeholders(template_path, output_path, replacements, image_map)
    print(f"✅ Report saved: {output_path}")
