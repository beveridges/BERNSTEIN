# helpers/prueba_helpers
# ✅ needed for DEFAULT_FRECUENCIA_MUESTREO
# ✅ needed for DEFAULT_FRECUENCIA_MUESTREO


import numpy as np
from collections import defaultdict
from database.db import get_connection
import sqlite3
import os
import re
from datetime import datetime
import pandas as pd
import io
import unicodedata


import matplotlib.pyplot as plt

from reports.plotters.plot_joint_range import JointRangePlotter

from config.constants import DEFAULT_FRECUENCIA_MUESTREO


# def get_folder_path(paciente_id, prueba_contador_id=None, paciente_prueba_numero=None):
#     from database.db import get_connection
#     conn = get_connection()
#     cursor = conn.cursor()

#     try:
#         if prueba_contador_id is not None:
#             cursor.execute(
#                 "SELECT folder_path FROM Pacientes WHERE paciente_id = ? AND prueba_contador_id = ?",
#                 (paciente_id, prueba_contador_id)
#             )
#         elif paciente_prueba_numero is not None:
#             cursor.execute(
#                 "SELECT folder_path FROM Pacientes WHERE paciente_id = ? AND paciente_prueba_numero = ?",
#                 (paciente_id, paciente_prueba_numero)
#             )
#         else:
#             return None

#         row = cursor.fetchone()
#         return row[0] if row else None
#     finally:
#         cursor.close()
#         conn.close()


def delete_all_mots_by_prueba_id(prueba_contador_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM PruebaResultados WHERE prueba_contador_id = ?", (prueba_contador_id,))
        conn.commit()
        print(
            f"🗑️ All results for prueba_contador_id {prueba_contador_id} deleted")
    finally:
        cursor.close()
        conn.close()


def delete_mot_by_resultado_id_and_file(prueba_contador_id, resultado_id, file_path):
    delete_mot_by_resultado_id(prueba_contador_id, resultado_id)
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception as e:
            print(f"⚠️ Error deleting file {file_path}: {e}")


def get_folder_path(paciente_id=None, prueba_contador_id=None, paciente_prueba_numero=None):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        if prueba_contador_id is not None:
            # First get paciente_id from Pruebas
            cursor.execute(
                "SELECT paciente_id FROM Pruebas WHERE prueba_contador_id = ?",
                (prueba_contador_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            paciente_id = row[0]

        if paciente_id is not None:
            cursor.execute(
                "SELECT folder_path FROM Pacientes WHERE paciente_id = ?",
                (paciente_id,)
            )
            row = cursor.fetchone()
            if row:
                return row[0]
    finally:
        cursor.close()
        connection.close()
    return None


# def create_session_folder(patient_folder_path, cedula, paciente_prueba_numero, prueba_contador_id):

def create_session_folder(patient_folder_path, paciente_prueba_numero, prueba_contador_id):
    session_folder = os.path.join(
        patient_folder_path,
        f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
    )
    os.makedirs(session_folder, exist_ok=True)
    return session_folder


DEFAULT_FRECUENCIA_MUESTREO = 60  # Hz


def parse_motion_file(blob):
    return DEFAULT_FRECUENCIA_MUESTREO


def generate_statistical_placeholders(mot_data, hombro="ambos", debug=False):
    import numpy as np
    from collections import defaultdict
    replacements = {}

    valid_h = {"hi": "_l", "hd": "_r", "ambos": ("_l", "_r")}

    if hombro not in valid_h:
        raise ValueError(f"hombro must be one of {list(valid_h.keys())}")

    suffixes = (valid_h[hombro] if isinstance(valid_h[hombro], tuple)
                else (valid_h[hombro],))

    # Simplified motion groups for placeholder logic only
    motions = {
        "flex": "flex",       # covers both flex/ext
        "abd": "abd",         # covers abd/adu
        "rot": "rot"          # covers rot_ext/int
    }

    sets = [1, 2, 3]

    for suffix in suffixes:
        for motion_key in motions:
            # Get all mot_data entries with this motion_key (e.g., 'flex')
            entries = [m for m in mot_data if motion_key in m["motion_type"]]

            if not entries:
                if debug:
                    print(
                        f"⚠️ No entries found for motion: {motion_key}, suffix: {suffix}")
                continue

            set_values_max = []
            set_values_min = []
            set_values_range = []
            durations = []
            frequencies = []

            for i, entry in enumerate(entries):
                df = entry["data"]
                # Find the column matching suffix
                matching_cols = [c for c in df.columns if c.endswith(suffix)]
                if not matching_cols:
                    if debug:
                        print(
                            f"⛔ No column ends with '{suffix}' in {entry['motion_type']}")
                    continue

                col = matching_cols[0]
                time = df["time"]
                values = df[col].dropna()

                max_val = values.max()
                min_val = values.min()
                rango = max_val - min_val
                dur = time.max() - time.min()
                freq = 1 / dur if dur > 0 else 0

                set_num = i + 1
                replacements[f"{motion_key}_max_p{set_num}_{suffix[-1]}"] = round(
                    max_val, 2)
                replacements[f"{motion_key}_min_p{set_num}_{suffix[-1]}"] = round(
                    min_val, 2)
                replacements[f"rango_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
                    rango, 2)
                replacements[f"freq_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
                    freq, 2)
                replacements[f"tiem_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
                    dur, 2)

                set_values_max.append(max_val)
                set_values_min.append(min_val)
                set_values_range.append(rango)
                durations.append(dur)
                frequencies.append(freq)

                if debug:
                    print(
                        f"🟢 Added stats for {motion_key} set {set_num} ({col}):")
                    print(
                        f"    Max: {max_val:.2f}, Min: {min_val:.2f}, Range: {rango:.2f}, Time: {dur:.2f}, Freq: {freq:.2f}")

            # Averages
            if set_values_max:
                replacements[f"{motion_key}_max_promedio_{suffix[-1]}"] = round(
                    np.mean(set_values_max), 2)
                replacements[f"{motion_key}_min_promedio_{suffix[-1]}"] = round(
                    np.mean(set_values_min), 2)
                replacements[f"rango_{motion_key}_promedio_{suffix[-1]}"] = round(
                    np.mean(set_values_range), 2)
                replacements[f"freq_{motion_key}_promedio_{suffix[-1]}"] = round(
                    np.mean(frequencies), 2)
                replacements[f"tiem_{motion_key}_promedio_{suffix[-1]}"] = round(
                    np.mean(durations), 2)

    if debug:
        print("📦 Final replacements:")
        for k, v in replacements.items():
            print(f"  {k}: {v}")

    return replacements


# def generate_statistical_placeholders(mot_data, hombro="ambos", debug=False):
#     import numpy as np
#     from collections import defaultdict
#     replacements = {}

#     # Validate hombro
#     # valid_h = {"hi": "_l", "hd": "_d", "ambos": ("_l", "_d")}
#     valid_h = {"hi": "_l", "hd": "_r", "ambos": ("_l", "_r")}

#     if hombro not in valid_h:
#         raise ValueError(f"hombro must be one of {list(valid_h.keys())}")

#     suffixes = (valid_h[hombro] if isinstance(valid_h[hombro], tuple)
#                 else (valid_h[hombro],))

#     # Motion types to handle (mapping base name -> suffix in placeholder)
#     motions = {
#         "flex": "flex", "ext": "ext",
#         "abd": "abd", "adu": "adu",
#         "rot_ext": "rot_ext", "rot_int": "rot_int"
#     }

#     # Sets
#     sets = [1, 2, 3]

#     # for suffix in suffixes:
#     #     filtered = [m for m in mot_data if m["motion_type"].endswith(suffix)]

#     for suffix in suffixes:
#         for motion_key in motions:
#             filtered = [m for m in mot_data if motion_key in m["motion_type"]]

#         # Group by motion type and set
#         grouped = defaultdict(list)
#         for m in filtered:
#             for motion_key in motions:
#                 if motion_key in m["motion_type"]:
#                     grouped[motion_key].append(m)

#         for motion_key, entries in grouped.items():
#             set_values_max = []
#             set_values_min = []
#             set_values_range = []
#             durations = []
#             frequencies = []

#             for i, entry in enumerate(entries):
#                 df = entry["data"]
#                 col = [c for c in df.columns if c.endswith(suffix)][0]
#                 time = df["time"]
#                 values = df[col].dropna()

#                 max_val = values.max()
#                 min_val = values.min()
#                 rango = max_val - min_val
#                 dur = time.max() - time.min()
#                 freq = 1 / dur if dur > 0 else 0

#                 # Set placeholders
#                 set_num = i + 1
#                 replacements[f"{motion_key}_max_p{set_num}_{suffix[-1]}"] = round(
#                     max_val, 2)
#                 replacements[f"{motion_key}_min_p{set_num}_{suffix[-1]}"] = round(
#                     min_val, 2)
#                 replacements[f"rango_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
#                     rango, 2)
#                 replacements[f"freq_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
#                     freq, 2)
#                 replacements[f"tiem_{motion_key}_p{set_num}_{suffix[-1]}"] = round(
#                     dur, 2)

#                 set_values_max.append(max_val)
#                 set_values_min.append(min_val)
#                 set_values_range.append(rango)
#                 durations.append(dur)
#                 frequencies.append(freq)

#             # Averages
#             replacements[f"{motion_key}_max_promedio_{suffix[-1]}"] = round(
#                 np.mean(set_values_max), 2)
#             replacements[f"{motion_key}_min_promedio_{suffix[-1]}"] = round(
#                 np.mean(set_values_min), 2)
#             replacements[f"rango_{motion_key}_promedio_{suffix[-1]}"] = round(
#                 np.mean(set_values_range), 2)
#             replacements[f"freq_{motion_key}_promedio_{suffix[-1]}"] = round(
#                 np.mean(frequencies), 2)
#             replacements[f"tiem_{motion_key}_promedio_{suffix[-1]}"] = round(
#                 np.mean(durations), 2)

#     if debug:
#         for k, v in replacements.items():
#             print(f"{k} = {v}")

#     return replacements


# def generate_statistical_placeholders(mot_data, hombro='ambos', debug=False):
#     side_suffix = {
#         'hi': '_l',
#         'hd': '_r',
#         'ambos': ('_l', '_r')
#     }[hombro]

#     movimientos = {
#         'flex': lambda col: col.startswith('arm_flex'),
#         'abd': lambda col: col.startswith('arm_abd'),
#         'rot': lambda col: col.startswith('arm_rot')
#     }

#     suffix_map = {
#         'flex': ('flex', 'ext'),
#         'abd': ('abd', 'adu'),
#         'rot': ('rot_ext', 'rot_int'),
#     }

#     placeholder_data = defaultdict(list)

#     for i, mot in enumerate(mot_data):
#         df = mot['data']
#         filename = mot['filename']
#         set_number = i + 1

#         for movimiento, match_fn in movimientos.items():
#             for side in (['_l', '_r'] if hombro == 'ambos' else [side_suffix]):
#                 cols = [col for col in df.columns if match_fn(
#                     col) and col.endswith(side)]
#                 for col in cols:
#                     data = df[col].dropna().values
#                     if len(data) == 0:
#                         continue

#                     positive_values = data[data > 0]
#                     negative_values = data[data < 0]

#                     max_val = np.max(positive_values) if len(
#                         positive_values) > 0 else 0
#                     min_val = np.min(negative_values) if len(
#                         negative_values) > 0 else 0
#                     rango = max_val - min_val

#                     placeholder_prefix = movimiento
#                     side_key = 'l' if side.endswith('_l') else 'd'
#                     set_suffix = f"_p{set_number}_{side_key}"

#                     placeholder_data[f"{placeholder_prefix}_max{set_suffix}"].append(
#                         max_val)
#                     placeholder_data[f"{placeholder_prefix}_min{set_suffix}"].append(
#                         min_val)
#                     placeholder_data[f"rango_{placeholder_prefix}{set_suffix}"].append(
#                         rango)

#                     peaks = ((np.diff(np.sign(np.diff(data))) < 0)).sum()
#                     frecuencia = peaks / \
#                         (len(data) / DEFAULT_FRECUENCIA_MUESTREO)
#                     placeholder_data[f"freq_{placeholder_prefix}{set_suffix}"].append(
#                         frecuencia)

#                     tiempo = len(data) / DEFAULT_FRECUENCIA_MUESTREO
#                     placeholder_data[f"tiem_{placeholder_prefix}{set_suffix}"].append(
#                         tiempo)

#     final_placeholders = {}
#     for key, values in placeholder_data.items():
#         if len(values) == 0:
#             continue
#         final_placeholders[key] = round(np.mean(values), 2) if len(
#             values) > 1 else round(values[0], 2)

#         # promedio placeholder
#         if "_p" in key:
#             base_key = key.rsplit("_p", 1)[0]
#             side_key = key[-1]
#             promedio_key = f"{base_key}_promedio_{side_key}"
#             same_base_keys = [k for k in placeholder_data if k.startswith(
#                 base_key) and k.endswith(f"_{side_key}")]
#             all_vals = []
#             for k in same_base_keys:
#                 all_vals.extend(placeholder_data[k])
#             if all_vals:
#                 final_placeholders[promedio_key] = round(np.mean(all_vals), 2)

#     return final_placeholders


# def generate_statistical_placeholders(mot_data, hombro="ambos", debug=False):
#     """
#     # Generate a dictionary of placeholder -> value for statistical fields in the Word report.
#     # Supports hombro = 'hi', 'hd', or 'ambos'.
#     # """

    # # Sampling frequency for all .mot files
    # frecuencia_hz = parse_motion_file(None)  # 60 Hz by default

    # # Mapping of motion names to movement direction keys
    # motion_keys = {
    #     "flex": "flex",
    #     "ext": "ext",
    #     "abd": "abd",
    #     "add": "adu",  # 'adu' = aducción
    #     "rot_ext": "rot_ext",
    #     "rot_int": "rot_int",
    # }

    # # Determine shoulder suffix
    # if hombro == "hi":
    #     suffix = "_l"
    # elif hombro == "hd":
    #     suffix = "_d"
    # else:
    #     suffix = ""

    # # Data containers
    # # {motion_type: {set_number: [series]}}
    # grouped = defaultdict(lambda: defaultdict(list))

    # # Group data by motion type and set
    # for item in mot_data:
    #     motion = item["motion_type"].lower()
    #     set_num = item["set"]
    #     df = item["data"]

    #     if debug:
    #         print(
    #             f"🧪 Adding motion={motion}, set={set_num}, len(df)={len(df)}")

    #     grouped[motion][set_num].append(df)

    # # Now calculate placeholders
    # results = {}

    # for motion, sets in grouped.items():
    #     pos_key = motion_keys.get(motion)
    #     if not pos_key:
    #         continue

    #     all_max = []
    #     all_min = []
    #     all_freq = []
    #     all_dur = []

    #     for set_num, dfs in sets.items():
    #         for df in dfs:
    #             if pos_key not in df.columns:
    #                 continue

    #             vec = df[pos_key].dropna()
    #             if vec.empty:
    #                 continue

    #             # Stats
    #             max_val = vec.max()
    #             min_val = vec.min()
    #             range_val = max_val - min_val
    #             duration_sec = len(vec) / frecuencia_hz

    #             # Try to count zero crossings (basic frequency estimation)
    #             mean = vec.mean()
    #             zero_crossings = np.where(np.diff(np.signbit(vec - mean)))[0]
    #             freq_val = len(zero_crossings) / \
    #                 (2 * duration_sec) if duration_sec else 0

    #             # Placeholder keys
    #             set_suffix = f"_p{set_num}{suffix}"

    #             # Populate placeholders
    #             results[f"{pos_key}_max{set_suffix}"] = round(max_val, 2)
    #             results[f"{pos_key}_min{set_suffix}"] = round(min_val, 2)
    #             results[f"rango_{pos_key}{set_suffix}"] = round(range_val, 2)
    #             results[f"freq_{pos_key}{set_suffix}"] = round(freq_val, 2)
    #             results[f"tiem_{pos_key}{set_suffix}"] = round(duration_sec, 2)

    #             # Collect for global stats
    #             all_max.append(max_val)
    #             all_min.append(min_val)
    #             all_freq.append(freq_val)
    #             all_dur.append(duration_sec)

    #     # Global stats (across all sets)
    #     if all_max:
    #         results[f"{pos_key}_max_promedio{suffix}"] = round(
    #             np.mean(all_max), 2)
    #     if all_min:
    #         results[f"{pos_key}_min_promedio{suffix}"] = round(
    #             np.mean(all_min), 2)
    #     if all_freq:
    #         results[f"freq_{pos_key}_promedio{suffix}"] = round(
    #             np.mean(all_freq), 2)
    #     if all_dur:
    #         results[f"tiem_{pos_key}__promedio{suffix}"] = round(
    #             np.mean(all_dur), 2)

    # if debug:
    #     print("🧪 STAT PLACEHOLDERS:")
    #     for k, v in results.items():
    #         print(f"  {k}: {v}")

    # return results


# def generate_statistical_placeholders(mot_data, hombro="ambos", debug=False):
#     """
#     Generate a dictionary of placeholder -> value for statistical fields in the Word report.
#     Supports hombro = 'hi', 'hd', or 'ambos'.
#     """

#     # Sampling frequency for all .mot files
#     frecuencia_hz = parse_motion_file(None)  # 60 Hz by default

#     # Mapping of motion names to movement direction keys
#     motion_keys = {
#         "flex": "flex",
#         "ext": "ext",
#         "abd": "abd",
#         "add": "adu",  # 'adu' = aducción
#         "rot_ext": "rot_ext",
#         "rot_int": "rot_int",
#     }

#     # Determine shoulder suffix
#     if hombro == "hi":
#         suffix = "_l"
#     elif hombro == "hd":
#         suffix = "_d"
#     else:
#         suffix = ""

#     # Data containers
#     # {motion_type: {set_number: [series]}}
#     grouped = defaultdict(lambda: defaultdict(list))

#     # Group data by motion type and set
#     for item in mot_data:
#         motion = item["motion_type"].lower()
#         set_num = item["set"]
#         df = item["data"]

#         if debug:
#             print(
#                 f"🧪 Adding motion={motion}, set={set_num}, len(df)={len(df)}")

#         grouped[motion][set_num].append(df)

#     # Now calculate placeholders
#     results = {}

#     for motion, sets in grouped.items():
#         pos_key = motion_keys.get(motion)
#         if not pos_key:
#             continue

#         all_max = []
#         all_min = []
#         all_freq = []
#         all_dur = []

#         for set_num, dfs in sets.items():
#             for df in dfs:
#                 if pos_key not in df.columns:
#                     continue

#                 vec = df[pos_key].dropna()
#                 if vec.empty:
#                     continue

#                 # Stats
#                 max_val = vec.max()
#                 min_val = vec.min()
#                 range_val = max_val - min_val
#                 duration_sec = len(vec) / frecuencia_hz

#                 # Try to count zero crossings (basic frequency estimation)
#                 mean = vec.mean()
#                 zero_crossings = np.where(np.diff(np.signbit(vec - mean)))[0]
#                 freq_val = len(zero_crossings) / \
#                     (2 * duration_sec) if duration_sec else 0

#                 # Placeholder keys
#                 set_suffix = f"_p{set_num}{suffix}"

#                 # Populate placeholders
#                 results[f"{pos_key}_max{set_suffix}"] = round(max_val, 2)
#                 results[f"{pos_key}_min{set_suffix}"] = round(min_val, 2)
#                 results[f"rango_{pos_key}{set_suffix}"] = round(range_val, 2)
#                 results[f"freq_{pos_key}{set_suffix}"] = round(freq_val, 2)
#                 results[f"tiem_{pos_key}{set_suffix}"] = round(duration_sec, 2)

#                 # Collect for global stats
#                 all_max.append(max_val)
#                 all_min.append(min_val)
#                 all_freq.append(freq_val)
#                 all_dur.append(duration_sec)

#         # Global stats (across all sets)
#         if all_max:
#             results[f"{pos_key}_max_promedio{suffix}"] = round(
#                 np.mean(all_max), 2)
#         if all_min:
#             results[f"{pos_key}_min_promedio{suffix}"] = round(
#                 np.mean(all_min), 2)
#         if all_freq:
#             results[f"freq_{pos_key}_promedio{suffix}"] = round(
#                 np.mean(all_freq), 2)
#         if all_dur:
#             results[f"tiem_{pos_key}__promedio{suffix}"] = round(
#                 np.mean(all_dur), 2)

#     if debug:
#         print("🧪 STAT PLACEHOLDERS:")
#         for k, v in results.items():
#             print(f"  {k}: {v}")

#     return results


# def generate_statistical_placeholders(mot_data: list, hombro: str) -> dict:

#     print("🧪 STAT PLACEHOLDERS:")
#     replacements = {}
#     grouped = defaultdict(list)

#     # Group by: motion_type + set_number + shoulder
#     for entry in mot_data:
#         df = entry["data"]
#         motion = entry["motion_type"]  # flex, abd, rot
#         set_number = entry["set_number"]
#         filename = entry["filename"].lower()

#         # Determine shoulder based on filename suffix (_l or _d)
#         if "_l" in filename:
#             shoulder = "l"
#         elif "_d" in filename:
#             shoulder = "d"
#         else:
#             print(f"⚠️ Unknown shoulder for file: {filename}")
#             continue

#         # Detect correct column (ignore 'time')
#         data_col = [c for c in df.columns if c != "time"]
#         if not data_col:
#             print(f"⚠️ No data column found in file: {filename}")
#             continue

#         col = data_col[0]
#         series = df[col].dropna()
#         time_series = df["time"].dropna()

#         if series.empty or time_series.empty:
#             continue

#         key = f"{motion}_p{set_number}_{shoulder}"
#         grouped[key].append({
#             "series": series,
#             "time": time_series,
#         })

#         # Compute stats for this set
#         max_val = series.max()
#         min_val = series.min()
#         range_val = max_val - min_val
#         duration = time_series.max() - time_series.min()

#         # Estimate frequency using zero-crossings (rough)
#         centered = series - series.mean()
#         zero_crossings = ((centered.shift(1) * centered) < 0).sum()
#         freq = zero_crossings / (2 * duration) if duration > 0 else 0

#         # Insert replacements
#         replacements[f"{motion}_max_p{set_number}_{shoulder}"] = round(
#             max_val, 2)
#         replacements[f"rango_{motion}_p{set_number}_{shoulder}"] = round(
#             range_val, 2)
#         replacements[f"freq_{motion}_p{set_number}_{shoulder}"] = round(
#             freq, 2)
#         replacements[f"tiem_{motion}_p{set_number}_{shoulder}"] = round(
#             duration, 2)

#     # Compute promedios across sets
#     for base_key in grouped:
#         motion, set_str, shoulder = base_key.split("_")
#         values_max = []
#         values_range = []
#         values_freq = []
#         values_dur = []

#         for item in grouped[base_key]:
#             series = item["series"]
#             time_series = item["time"]
#             duration = time_series.max() - time_series.min()
#             centered = series - series.mean()
#             zero_crossings = ((centered.shift(1) * centered) < 0).sum()
#             freq = zero_crossings / (2 * duration) if duration > 0 else 0

#             values_max.append(series.max())
#             values_range.append(series.max() - series.min())
#             values_freq.append(freq)
#             values_dur.append(duration)

#         motion_name = motion
#         replacements[f"{motion_name}_max_promedio_{shoulder}"] = round(
#             np.mean(values_max), 2)
#         replacements[f"rango_{motion_name}_promedio_{shoulder}"] = round(
#             np.mean(values_range), 2)
#         replacements[f"freq_{motion_name}_promedio_{shoulder}"] = round(
#             np.mean(values_freq), 2)
#         replacements[f"tiem_{motion_name}_promedio_{shoulder}"] = round(
#             np.mean(values_dur), 2)

#     return replacements


# def generate_statistical_placeholders(mot_data):
#     replacements = {}
#     grouped = defaultdict(list)

#     for entry in mot_data:
#         df = entry["data"]
#         motion = entry["motion_type"]  # 'flex', 'abd', 'rot'
#         set_number = entry["set_number"]
#         filename = entry["filename"].lower()

#         # Infer shoulder from set number (odd=left, even=right) — adjust if needed
#         shoulder = 'l' if set_number % 2 == 1 else 'd'

#         col = [c for c in df.columns if c != "time"]
#         if not col:
#             continue
#         col = col[0]
#         series = df[col].dropna()
#         time_series = df["time"].dropna()
#         if series.empty or time_series.empty:
#             continue

#         key = f"{motion}_p{set_number}_{shoulder}"
#         grouped[key].append((series, time_series))

#         max_val = series.max()
#         min_val = series.min()
#         duration = time_series.max() - time_series.min()
#         zero_crossings = (
#             (series - series.mean()).diff().fillna(0).apply(lambda x: x).astype(bool).sum())
#         freq = zero_crossings / duration if duration > 0 else 0

#         replacements[f"{motion}_max_p{set_number}_{shoulder}"] = round(
#             max_val, 2)
#         replacements[f"rango_{motion}_p{set_number}_{shoulder}"] = round(
#             max_val - min_val, 2)
#         replacements[f"freq_{motion}_p{set_number}_{shoulder}"] = round(
#             freq, 2)
#         replacements[f"tiem_{motion}_p{set_number}_{shoulder}"] = round(
#             duration, 2)

#     for key, items in grouped.items():
#         motion, _, shoulder = key.split('_')
#         maxs, ranges, freqs, durs = [], [], [], []
#         for series, time_series in items:
#             maxs.append(series.max())
#             ranges.append(series.max() - series.min())
#             dur = time_series.max() - time_series.min()
#             freqs.append(
#                 ((series - series.mean()).diff().fillna(0).astype(bool).sum()) / dur if dur > 0 else 0)
#             durs.append(dur)
#         replacements[f"{motion}_max_promedio_{shoulder}"] = round(
#             np.mean(maxs), 2)
#         replacements[f"rango_{motion}_promedio_{shoulder}"] = round(
#             np.mean(ranges), 2)
#         replacements[f"freq_{motion}_promedio_{shoulder}"] = round(
#             np.mean(freqs), 2)
#         replacements[f"tiem_{motion}_promedio_{shoulder}"] = round(
#             np.mean(durs), 2)

#     return replacements

# def create_session_folder(patient_folder_path, paciente_id, cedula, fecha_de_nacimiento, paciente_prueba_numero, prueba_contador_id):
#     """
#     Creates and returns a session folder path for a given patient and test.

#     Returns a relative path from ./pacientes/{paciente_id}_{cedula}_{fecha}/sesion_{n}_pcid{prueba_id}
#     """
#     # Normalize date string for folder naming
#     safe_fecha = fecha_de_nacimiento.replace("/", "-")

#     # Construct path components
#     base_path = os.path.join(".", "pacientes")
#     patient_folder = f"{paciente_id}_{cedula}_{safe_fecha}"
#     session_folder = f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"

#     # Full relative path
#     full_path = os.path.join(base_path, patient_folder, session_folder)

#     # Create the directory if it doesn't exist
#     os.makedirs(full_path, exist_ok=True)

#     return full_path


def get_session_folder_path(prueba_contador_id):
    """
    Returns the stored session folder path for a given test (prueba_contador_id),
    as saved in the Pruebas table.
    """
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT folder_path FROM Pruebas WHERE prueba_contador_id = ?",
        (prueba_contador_id,)
    )
    row = cursor.fetchone()
    if row and row[0]:
        return row[0]
    else:
        return None  # or raise an exception if preferred

# def create_session_folder(self, paciente_id, prueba_contador_id):
#     import os
#     from datetime import datetime
#     from database.db import get_connection

#     # ✅ Use the timestamped patient folder created during patient save
#     base_folder = getattr(self, "patient_folder_path", None)

#     if not base_folder:
#         # Fallback only if not passed
#         try:
#             conn = get_connection()
#             cursor = conn.cursor()
#             cursor.execute(
#                 "SELECT cedula, fecha_de_nacimiento FROM Pacientes WHERE paciente_id = ?",
#                 (paciente_id,)
#             )
#             row = cursor.fetchone()
#             cursor.close()
#             conn.close()

#             if not row:
#                 raise ValueError("No se encontró el paciente.")

#             cedula, fecha_nacimiento = row
#             fecha_nacimiento_clean = fecha_nacimiento.replace("/", "-")
#             timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
#             base_folder = os.path.join(
#                 "pacientes",
#                 f"{paciente_id}_{cedula}_{fecha_nacimiento_clean}_{timestamp}"
#             )

#             os.makedirs(base_folder, exist_ok=True)

#         except Exception as e:
#             print(f"⚠️ Error creando carpeta base: {e}")
#             return None

#     # ✅ Always create session folder inside the base (timestamped) folder
#     paciente_prueba_numero = getattr(self, "paciente_prueba_numero", "X")
#     session_folder = os.path.join(
#         base_folder,
#         f"sesion_{paciente_prueba_numero}_pcid{prueba_contador_id}"
#     )

#     try:
#         os.makedirs(session_folder, exist_ok=True)
#     except Exception as e:
#         print(f"⚠️ Error creando carpeta de sesión: {e}")
#         return None

#     return session_folder

# def update_prueba(data):

#     conn = get_connection()
#     try:
#         cursor = conn.cursor()

#         query = """
#             UPDATE Pruebas
#             SET
#                 paciente_id = ?,
#                 paciente_prueba_numero = ?,
#                 fecha_realizacion = ?,
#                 tipo = ?,
#                 simetria = ?,
#                 hombro_afectado = ?,
#                 archivo_medido = ?,
#                 responsable_tipo = ?,
#                 responsable_id = ?
#             WHERE prueba_contador_id = ?
#         """

#         values = (
#             data["paciente_id"],
#             data["paciente_prueba_numero"],
#             data["fecha_realizacion"],
#             data["tipo"],
#             data["simetria"],
#             data["hombro_afectado"],
#             data["archivo_medido"],
#             data["responsable_tipo"],
#             data["responsable_id"],
#             data["prueba_contador_id"]
#         )

#         cursor.execute(query, values)
#         conn.commit()
#         print(f"✅ Updated Prueba: ID {data['prueba_contador_id']}")

#     except Exception as e:
#         print(f"❌ Failed to update Prueba: {e}")

#     finally:
#         cursor.close()
#         conn.close()


def get_all_entidad_contratante():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Entidades")
        results = cursor.fetchall()
        return [dict(row) for row in results]
    finally:
        cursor.close()
        conn.close()


def get_next_resultado_id(cursor, prueba_contador_id):
    cursor.execute("""
        SELECT MAX(resultado_id)
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
    """, (prueba_contador_id,))
    result = cursor.fetchone()
    return (result[0] or 0) + 1


def extract_fecha_grabacion(filename: str) -> str:
    """Extracts 'fecha_grabacion' in ISO format from filename like 'MN_SB_HA_270625_171820_1_1.mot'"""
    try:
        base = os.path.basename(filename)
        parts = base.split('_')
        date_part = parts[3]
        time_part = parts[4]
        dt = datetime.strptime(date_part + time_part, "%d%m%y%H%M%S")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        print(f"⚠️ Failed to extract date from filename: {filename} ({e})")
        return None


# Maps file suffixes to ejercicio values
SUFFIX_TO_EJERCICIO = {
    "_1": "flexionextension",
    "_2": "abduccionaduccion",
    "_3": "rotacionintrotacionext",
}


def insert_mot_results(prueba_contador_id, tipo_movimiento, uploaded_files):
    conn = get_connection()
    inserted_ids = []

    try:
        cursor = conn.cursor()

        for _, ejercicio_filename, binary_blob, file_path in uploaded_files:
            resultado_id = get_next_resultado_id(cursor, prueba_contador_id)

            # ✅ Extract fecha_grabacion from filename
            fecha_grabacion = extract_fecha_grabacion(file_path)

            filename_no_ext = os.path.splitext(os.path.basename(file_path))[0]
            suffix_parts = filename_no_ext.split('_')
            suffix = f"_{suffix_parts[-1]}" if suffix_parts[-1] in {
                "1", "2", "3"} else None

            if suffix and suffix in SUFFIX_TO_EJERCICIO:
                ejercicio = SUFFIX_TO_EJERCICIO[suffix]
            cursor.execute(
                """
                INSERT INTO PruebaResultados (
                    resultado_id, prueba_contador_id, ejercicio,
                    tipo_movimiento, frecuencia_muestreo,
                    motion_file, file_path, fecha_grabacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resultado_id,
                    prueba_contador_id,
                    ejercicio,
                    tipo_movimiento,
                    DEFAULT_FRECUENCIA_MUESTREO,
                    binary_blob,
                    file_path,
                    fecha_grabacion
                )
            )

            inserted_ids.append(resultado_id)

        conn.commit()
        return inserted_ids

    finally:
        cursor.close()
        conn.close()


def delete_all_mot_for_prueba(prueba_contador_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM PruebaResultados WHERE prueba_contador_id = ?
            """,
            (prueba_contador_id,)
        )
        conn.commit()
        print(f"✅ Deleted all .mot files for prueba {prueba_contador_id}")
    finally:
        cursor.close()
        conn.close()


# def delete_mot_by_resultado_id(prueba_contador_id, resultado_id):
#     conn = get_connection()
#     cursor = conn.cursor()

#     # First fetch the file path before deleting
#     cursor.execute(
#         "SELECT file_path FROM PruebaResultados WHERE resultado_id = ? AND prueba_contador_id = ?",
#         (resultado_id, prueba_contador_id)
#     )
#     row = cursor.fetchone()
#     # file_path = row[0] if row else None
#     filename = os.path.basename(row[0]) if row else None
#     file_path = os.path.join(get_folder_path(
#         prueba_contador_id), filename) if filename else None

#     print(file_path)

#     print(f"🗑️ File to delete (DB + disk): {file_path}")
#     # Delete the DB row
#     cursor.execute(
#         "DELETE FROM PruebaResultados WHERE resultado_id = ? AND prueba_contador_id = ?",
#         (resultado_id, prueba_contador_id)
#     )
#     conn.commit()
#     cursor.close()
#     conn.close()

#     # Try to delete the file from disk
#     if file_path and os.path.isfile(file_path):
#         try:
#             os.remove(file_path)
#             print(f"🗑️ Deleted file: {file_path}")
#         except Exception as e:
#             print(f"⚠️ Error deleting file {file_path}: {e}")


def get_session_folder_from_db(prueba_contador_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT folder_path FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row[0] if row else None


def delete_mot_by_resultado_id(prueba_contador_id, resultado_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Step 1: Get filename from DB
    cursor.execute(
        "SELECT file_path FROM PruebaResultados WHERE resultado_id = ? AND prueba_contador_id = ?",
        (resultado_id, prueba_contador_id)
    )
    row = cursor.fetchone()
    filename = os.path.basename(row[0]) if row and row[0] else None

    folder_path = get_folder_path(prueba_contador_id)

    # 💥 Defensive check
    if not filename:
        print(f"⚠️ No filename found for resultado_id {resultado_id}")
        file_path = None
    elif not folder_path:
        print(
            f"⚠️ get_folder_path returned None for prueba_contador_id {prueba_contador_id}")
        file_path = None
    else:
        file_path = os.path.join(folder_path, filename)

    print(f"🗑️ File to delete (DB + disk): {file_path}")

    # Step 2: Delete DB row
    cursor.execute(
        "DELETE FROM PruebaResultados WHERE resultado_id = ? AND prueba_contador_id = ?",
        (resultado_id, prueba_contador_id)
    )
    conn.commit()
    cursor.close()
    conn.close()

    # Step 3: Delete file from disk
    if file_path and os.path.isfile(file_path):
        try:
            os.remove(file_path)
            print(f"🗑️ Deleted file: {file_path}")
        except Exception as e:
            print(f"⚠️ Error deleting file {file_path}: {e}")


def get_existing_mot_filenames(prueba_contador_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT file_path FROM PruebaResultados WHERE prueba_contador_id = ?",
        (prueba_contador_id,)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    return {os.path.basename(row[0]) for row in rows if row[0]}


# def delete_mot_by_resultado_id(prueba_contador_id, resultado_id):
#     from database.db import get_connection
#     conn = get_connection()
#     try:
#         cursor = conn.cursor()
#         print(
#             f"💣 DELETE attempt: prueba_contador_id={prueba_contador_id}, resultado_id={resultado_id}")
#         cursor.execute(
#             """
#             DELETE FROM PruebaResultados
#             WHERE prueba_contador_id = ? AND resultado_id = ?
#             """,
#             (prueba_contador_id, resultado_id)
#         )
#         conn.commit()
#     except Exception as e:
#         print(f"❌ DELETE FAILED: {e}")
#     finally:
#         cursor.close()
#         conn.close()


def delete_mot_by_path(prueba_contador_id, file_path):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            DELETE FROM PruebaResultados
            WHERE prueba_contador_id = ? AND file_path = ?
            """,
            (prueba_contador_id, file_path)
        )

        conn.commit()

    finally:
        cursor.close()
        conn.close()


def get_next_prueba_contador_id(conn=None, ):
    own_conn = False
    if conn is None:
        conn = get_connection()
        own_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(prueba_contador_id) FROM Pruebas")
        result = cursor.fetchone()
        return (result[0] or 0) + 1
    finally:
        cursor.close()
        if own_conn:
            conn.close()


def get_next_paciente_prueba_numero(paciente_id, conn=None):
    own_conn = False
    cursor = None

    if conn is None:
        conn = get_connection()
        own_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT MAX(paciente_prueba_numero) FROM Pruebas WHERE paciente_id = ?",
            (paciente_id,)
        )
        result = cursor.fetchone()
        return (result[0] or 0) + 1
    finally:
        if cursor:
            cursor.close()
        if own_conn:
            conn.close()


def delete_prueba_by_id(prueba_contador_id):
    print(f"🔥 DELETING Prueba {prueba_contador_id}")

    from database.db import get_connection

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM Pruebas WHERE prueba_contador_id = ?", (prueba_contador_id,))
        conn.commit()
        print(f"✅ Deleted prueba_contador_id {prueba_contador_id}")
    except Exception as e:
        print(f"❌ Error deleting prueba_contador_id {prueba_contador_id}: {e}")
    finally:
        cursor.close()
        conn.close()


def get_current_fecha_realizacion(date_obj):
    from PyQt5.QtCore import QTime, QDateTime
    datetime_obj = QDateTime(date_obj, QTime.currentTime())
    return datetime_obj.toString("yyyy-MM-dd HH:mm:ss")


def insert_prueba(data):
    from database.db import get_connection
    conn = get_connection()
    cursor = conn.cursor()

    query = (
        "INSERT INTO Pruebas ("
        "paciente_id, prueba_contador_id, paciente_prueba_numero, fecha_realizacion, "
        "tipo, simetria, hombro_afectado, archivo_medido, responsable_tipo, responsable_id"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )

    values = (
        data["paciente_id"],
        data["prueba_contador_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data.get("archivo_medido"),
        data.get("responsable_tipo"),
        data.get("responsable_id")
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()


def get_enum_options(table_name, column_name):
    # Hardcoded fallback values for SQLite
    fallback_enums = {
        ("Pruebas", "tipo"): ["Movimientos Netos", "Mover-Levantar"],
        ("Pruebas", "simetria"): ["Simetría Temporal", "Simetría Bilateral"],
        ("Pruebas", "hombro_afectado"): ["Hombro Derecho", "Hombro Izquierdo", "Hombro Ambos"]
    }
    return fallback_enums.get((table_name, column_name), [])


def update_prueba(prueba_contador_id, data):
    conn = get_connection()
    cursor = conn.cursor()

    update_query = """
        UPDATE Pruebas SET
            paciente_id = ?,
            paciente_prueba_numero = ?,
            fecha_realizacion = ?,
            tipo = ?,
            simetria = ?,
            hombro_afectado = ?,
            responsable_tipo = ?,
            responsable_id = ?
        WHERE prueba_contador_id = ?
    """

    values = (
        data["paciente_id"],
        data["paciente_prueba_numero"],
        data["fecha_realizacion"],
        data["tipo"],
        data["simetria"],
        data["hombro_afectado"],
        data["responsable_tipo"],
        data["responsable_id"],
        prueba_contador_id
    )

    print("==================================HERE==================================")
    print(data["responsable_tipo"])
    print(data["responsable_id"])

    try:
        cursor.execute(update_query, values)
        conn.commit()
    except Exception as e:
        print(f"❌ Error updating Prueba {prueba_contador_id}: {e}")
        raise
    finally:
        cursor.close()
        conn.close()


# def update_prueba(data):
#     from database.db import get_connection
#     conn = get_connection()
#     cursor = conn.cursor()

#     query = (
#         "UPDATE Pruebas SET "
#         "paciente_id = ?, "
#         "paciente_prueba_numero = ?, "
#         "fecha_realizacion = ?, "
#         "tipo = ?, "
#         "simetria = ?, "
#         "hombro_afectado = ?, "
#         "archivo_medido = ?, "
#         "responsable_tipo = ?, "
#         "responsable_id = ? "
#         "WHERE prueba_contador_id = ?"
#     )

#     values = (
#         data["paciente_id"],
#         data["paciente_prueba_numero"],
#         data["fecha_realizacion"],
#         data["tipo"],
#         data["simetria"],
#         data["hombro_afectado"],
#         data.get("archivo_medido"),
#         data.get("responsable_tipo"),
#         data.get("responsable_id"),
#         data["prueba_contador_id"]
#     )

#     cursor.execute(query, values)
#     conn.commit()
#     cursor.close()
#     conn.close()


def get_mot_files_for_prueba(prueba_contador_id):

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT resultado_id, ejercicio, motion_file, file_path
        FROM PruebaResultados
        WHERE prueba_contador_id = ?
        ORDER BY resultado_id
    """, (prueba_contador_id,))

    results = cursor.fetchall()
    conn.close()
    return [(
        row["resultado_id"],
        row["ejercicio"],
        row["motion_file"],
        row["file_path"]
    ) for row in results]


def get_prueba_by_id(prueba_contador_id):
    from database.db import get_connection
    conn = get_connection()
    conn.row_factory = sqlite3.Row  # Ensures rows are dict-like
    cursor = conn.cursor()

    query = """
        SELECT paciente_id, prueba_contador_id, paciente_prueba_numero, fecha_realizacion,
               tipo, simetria, hombro_afectado, archivo_medido
        FROM Pruebas
        WHERE prueba_contador_id = ?
    """
    cursor.execute(query, (prueba_contador_id,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    return dict(row) if row else None


def determine_ejercicio_from_filename(file_path):
    filename = os.path.basename(file_path)
    numbers = re.findall(r'\d+', filename)
    if not numbers:
        return "Desconocido"

    last_number = int(numbers[-1])

    if last_number == 1:
        return "Flexión/Extensión"
    elif last_number == 2:
        return "Abducción/Aducción"
    elif last_number == 3:
        return "RotaciónInt/RotaciónExt"
    else:
        return "Desconocido"


def parse_motion_file(blob):
    """
    Returns the global default frequency.
    Does not scan file contents.
    """
    return DEFAULT_FRECUENCIA_MUESTREO


def get_prueba_metadata(prueba_contador_id):

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get Prueba + Paciente data
    cursor.execute("""
        SELECT p.*,
               pa.nombre, pa.apellido_1, pa.apellido_2, pa.genero, pa.cedula,
               pa.consentimiento_informado, pa.actualizado 
        FROM Pruebas p
        JOIN Pacientes pa ON pa.paciente_id = p.paciente_id
        WHERE p.prueba_contador_id = ?
    """, (prueba_contador_id,))
    prueba = cursor.fetchone()
    if not prueba:
        conn.close()
        return {}

    meta = dict(prueba)

    # Lookup additional info from Responsables table if set
    responsable_id = prueba["responsable_id"]
    print(f"🧩 responsable_id = {responsable_id}")
    if responsable_id:
        cursor.execute("""
            SELECT nombre, correo, numero_contrato, fecha_contrato,
                   direccion, telefono, tipo, especialidad
            FROM Responsables
            WHERE responsable_id = ?
        """, (responsable_id,))
        responsable = cursor.fetchone()
        if responsable:
            print(f"✅ Responsable fetched: {responsable['nombre']}")
            meta.update({
                "responsable_nombre": responsable["nombre"],
                "responsable_correo": responsable["correo"],
                "responsable_contrato": responsable["numero_contrato"],
                "responsable_fecha_contrato": responsable["fecha_contrato"],
                "responsable_direccion": responsable["direccion"],
                "responsable_telefono": responsable["telefono"],
                "responsable_tipo": responsable["tipo"],
                "responsable_especialidad": responsable["especialidad"]
            })
        else:
            print(f"⚠️ Responsable not found for ID {responsable_id}")
    else:
        print("⚠️ No responsable assigned for this prueba.")

    conn.close()
    return meta


def build_report_replacements(meta):
    tipo = (meta.get("responsable_tipo") or "").lower()

    # Fill fields based on type
    if tipo == "entidad":
        entidad_nombre = meta.get("responsable_nombre", "")
        entidad_correo = meta.get("responsable_correo", "")
        medico_nombre = ""
        medico_correo = ""
    elif tipo == "medico":
        entidad_nombre = ""
        entidad_correo = ""
        medico_nombre = meta.get("responsable_nombre", "")
        medico_correo = meta.get("responsable_correo", "")
    else:
        entidad_nombre = entidad_correo = medico_nombre = medico_correo = ""

    return {
        "nombre": meta.get("nombre", ""),
        "apellido_1": meta.get("apellido_1", ""),
        "apellido_2": meta.get("apellido_2", ""),
        "cedula": meta.get("cedula", ""),
        "genero": meta.get("genero", ""),
        "consentimiento_informado": "Sí" if meta.get("consentimiento_informado") == 1 else "No",
        "updated_at": meta.get("updated_at", ""),
        "fecha_realizacion": meta.get("fecha_realizacion", ""),

        "prueba_contador_id": meta.get("prueba_contador_id", ""),
        "paciente_prueba_numero": meta.get("paciente_prueba_numero", ""),
        "tipo": meta.get("tipo", ""),
        "simetria": meta.get("simetria", ""),
        "hombro_afectado": meta.get("hombro_afectado", ""),

        "responsable_tipo": tipo,
        "responsable_especialidad": meta.get("responsable_especialidad", ""),
        "responsable_telefono": meta.get("responsable_telefono", ""),
        "responsable_direccion": meta.get("responsable_direccion", ""),
        "responsable_contrato": meta.get("responsable_contrato", ""),
        "responsable_fecha_contrato": meta.get("responsable_fecha_contrato", ""),

        "entidad_nombre": entidad_nombre,
        "entidad_correo": entidad_correo,
        "medico_nombre": medico_nombre,
        "medico_correo": medico_correo,
        "numero_de_contrato": meta.get("responsable_contrato", ""),
    }


def get_all_profesionales_medicos():

    db_path = os.path.join(os.path.dirname(__file__),
                           "../sqlite/bmcdatabase.db")
    # conn = sqlite3.connect(db_path)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    return cursor.fetchall()


def get_medico_entidad_combo_options():
    from database.db import get_connection

    conn = get_connection()
    cursor = conn.cursor()

    options = []

    # Load Entidades
    cursor.execute("SELECT entidad_id, nombre FROM EntidadContratante")
    for entidad_id, nombre in cursor.fetchall():
        label = f"[Entidad] {nombre} | ID: {entidad_id}"
        value = f"entidad:{entidad_id}"
        options.append((label, value))

        # Load Médicos
    cursor.execute("SELECT medico_id, nombre FROM ProfesionalTratanteMedico")
    for medico_id, nombre in cursor.fetchall():
        label = f"[Médico] {nombre} | ID: {medico_id}"
        value = f"medico:{medico_id}"
        options.append((label, value))

    conn.close()
    return options


def get_all_responsables():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT responsable_id, nombre, tipo
        FROM Responsables
        ORDER BY responsable_id ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_responsable_by_id(responsable_id):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT responsable_id, nombre, tipo, direccion, telefono, correo,
               numero_contrato, fecha_contrato, nit
        FROM Responsables
        WHERE responsable_id = ?
    """, (responsable_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else {}


def extract_mot_files_from_db(prueba_contador_id):
    # conn = sqlite3.connect(db_path)
    conn = get_connection()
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


def plot_all_motions_per_shoulder(mot_data_list, output_target, shoulder_label):
    """
    Create one image for HI or HD with 3 subplots (flex, abd, rot).
    The image can be saved to disk or to a BytesIO buffer.
    """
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


def normalize_string(s):
    return unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('utf-8').lower().replace(" ", "").replace("/", "")
