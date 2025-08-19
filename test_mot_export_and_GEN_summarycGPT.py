
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_mot_export_and_GEN_summary.py
----------------------------------
Create a *summary* radar chart by comparing **two sessions** of MOT data
(9 .mot files per session: 3 exercises × 3 sets).

You can source the sessions either:
  A) from the database using two prueba_contador_ids, or
  B) from two folders that each contain 9 .mot files.

The script will:
  1) load the three sets per exercise,
  2) compute a simple metric per exercise (ROM = max - min of the chosen column),
  3) average the 3 sets to get one score per exercise per session,
  4) render a radar plot comparing Session A vs Session B.

Usage examples
--------------
From database (preferred if your environment has the project packages):
    python test_mot_export_and_GEN_summary.py --prueba-a 123 --prueba-b 456 --db /path/to/motus.db

From directories:
    python test_mot_export_and_GEN_summary.py --dir-a /path/to/sessionA --dir-b /path/to/sessionB

Output:
    By default saves to ./summary_radar.png (override with --out)

Notes
-----
- We attempt to use your existing RadarPlotter from
  `reports.plotters.radar_plotter import RadarPlotter`. If import fails,
  we fall back to a small self-contained radar chart implementation.
- The expected signal names per exercise can vary across deployments.
  We therefore try a mapping first; if a column isn't found, we pick the
  column (excluding 'time') with the largest amplitude.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --------------------------- Radar helper (fallback) ---------------------------
def _fallback_radar(ax: plt.Axes, labels: List[str], series: Dict[str, List[float]]):
    """Draw a simple radar chart on the provided polar axes.
    `series` is a dict: {label: [v1, v2, v3, ...]}
    """
    # angles for each axis
    N = len(labels)
    angles = np.linspace(0, 2*np.pi, N, endpoint=False).tolist()
    angles += angles[:1]  # close the loop

    # draw axis lines and labels
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles[:-1]), labels)
    ax.set_rlabel_position(0)
    ax.grid(True)

    # auto radius
    vmax = 0.0
    for vals in series.values():
        vmax = max(vmax, max(vals) if len(vals) else 0.0)
    if vmax <= 0:
        vmax = 1.0
    ax.set_ylim(0, vmax * 1.15)

    for name, vals in series.items():
        data = vals + vals[:1]
        ax.plot(angles, data, linewidth=2, label=name)
        ax.fill(angles, data, alpha=0.15)

    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))

# Try to import the project's RadarPlotter. If unavailable, use fallback.
_USE_PROJECT_RADAR = False
try:
    from reports.plotters.radar_plotter import RadarPlotter  # type: ignore
    _USE_PROJECT_RADAR = True
except Exception:
    _USE_PROJECT_RADAR = False


# ------------------------------ Data structures -------------------------------
EXERCISE_LABELS = {
    1: "Flex/Ext",
    2: "Abd/Add",
    3: "Rot Int/Ext",
}

# Typical column names. Fallback will auto-pick widest-amplitude column.
EXERCISE_SIGNAL_MAP = {
    1: ["arm_flex_r", "arm_flex_l", "arm_flex"],      # choose the first that exists
    2: ["arm_add_r", "arm_add_l", "arm_add"],
    3: ["arm_rot_r", "arm_rot_l", "arm_rot"],
}

@dataclass
class SessionSummary:
    session_name: str
    # Per exercise id -> average ROM across its 3 sets
    exercise_rom: Dict[int, float]


# ---------------------------- Database access ---------------------------------
def _get_connection(db_path: Optional[str]) -> sqlite3.Connection:
    """Try to use the app's get_connection() if available; else sqlite3.connect."""
    if db_path is None:
        db_path = os.getenv("MOTUS_DB_PATH", "database/motus.db")

    try:
        # Preferred: project helper
        from database.db import get_connection  # type: ignore
        return get_connection()
    except Exception:
        return sqlite3.connect(db_path)


def _get_patient_id_for_prueba(conn: sqlite3.Connection, prueba_contador_id: int) -> int:
    sql = """
        SELECT paciente_id
        FROM Pruebas
        WHERE prueba_contador_id = ?
    """
    cur = conn.execute(sql, (prueba_contador_id,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"prueba_contador_id {prueba_contador_id} not found")
    return int(row[0])


def _fetch_mot_rows_for_prueba(conn: sqlite3.Connection, prueba_contador_id: int) -> List[Tuple]:
    """
    Fetch rows that contain the .mot data for a given prueba.
    We try several likely schemas (since deployments vary).

    Returns a list of tuples with columns:
        (ejercicio, set_num, mot_bytes or mot_path, maybe_more...)
    """
    candidates = [
        # (sql, mot_is_blob, notes)
        ("""
         SELECT ejercicio, set_num, mot_file
         FROM PruebaResultados
         WHERE prueba_contador_id = ?
         ORDER BY ejercicio, set_num
        """, True),
        ("""
         SELECT ejercicio, set_num, mot_blob
         FROM PruebaResultados
         WHERE prueba_contador_id = ?
         ORDER BY ejercicio, set_num
        """, True),
        ("""
         SELECT ejercicio, set_num, mot_path
         FROM PruebaResultados
         WHERE prueba_contador_id = ?
         ORDER BY ejercicio, set_num
        """, False),
        ("""
         SELECT ejercicio, set, fichero
         FROM PruebaResultados
         WHERE prueba_contador_id = ?
         ORDER BY ejercicio, set
        """, False),
    ]

    last_err = None
    for sql, _blob in candidates:
        try:
            cur = conn.execute(sql, (prueba_contador_id,))
            rows = cur.fetchall()
            if rows:
                return rows
        except Exception as e:
            last_err = e
            continue

    raise RuntimeError(f"Could not fetch MOT rows for prueba_contador_id={prueba_contador_id}. "
                       f"Last error: {last_err}")


def _rows_to_sets(rows: List[Tuple]) -> Dict[int, Dict[int, bytes | str]]:
    """
    Transform SQL rows -> {ejercicio: {set_num: mot_content_or_path}}
    """
    out: Dict[int, Dict[int, bytes | str]] = {}
    for r in rows:
        if len(r) < 3:
            continue
        ejercicio = int(r[0])
        set_num = int(r[1])
        mot_payload = r[2]
        out.setdefault(ejercicio, {})[set_num] = mot_payload
    return out


# ---------------------------- MOT loading/parsing -----------------------------
def _read_mot_from_path(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, skiprows=6, sep=r'\t+', engine='python')


def _read_mot_from_bytes(data: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(data), skiprows=6, sep=r'\t+', engine='python')


def _column_for_exercise(df: pd.DataFrame, exercise_id: int) -> str:
    # Pick the first mapped name that exists
    for name in EXERCISE_SIGNAL_MAP.get(exercise_id, []):
        if name in df.columns:
            return name
    # Fallback: pick the numeric column (excluding 'time') with max amplitude
    candidates = [c for c in df.columns if c.lower() != "time"]
    if not candidates:
        raise ValueError("MOT file has no data columns")
    amplitudes = {c: (df[c].max() - df[c].min()) for c in candidates}
    return max(amplitudes.items(), key=lambda kv: kv[1])[0]


def _rom_of_column(df: pd.DataFrame, col: str) -> float:
    series = df[col].astype(float)
    return float(series.max() - series.min())


def _rom_of_exercise_sets(mots: Dict[int, pd.DataFrame], exercise_id: int) -> float:
    """Average ROM across sets for the given exercise_id (1..3)."""
    roms = []
    for set_id, df in sorted(mots.items()):
        col = _column_for_exercise(df, exercise_id)
        roms.append(_rom_of_column(df, col))
    return float(np.mean(roms)) if roms else 0.0


# ------------------------------- Pipelines ------------------------------------
def build_session_from_db(conn: sqlite3.Connection, prueba_contador_id: int, session_name: str) -> SessionSummary:
    rows = _fetch_mot_rows_for_prueba(conn, prueba_contador_id)
    grouped = _rows_to_sets(rows)

    # Convert payloads to dataframes
    df_sets: Dict[int, Dict[int, pd.DataFrame]] = {}
    for ejercicio, sets in grouped.items():
        df_sets[ejercicio] = {}
        for set_num, payload in sets.items():
            if isinstance(payload, (bytes, bytearray, memoryview)):
                df_sets[ejercicio][set_num] = _read_mot_from_bytes(bytes(payload))
            else:
                df_sets[ejercicio][set_num] = _read_mot_from_path(Path(str(payload)))

    # Average ROM per exercise
    exercise_rom: Dict[int, float] = {}
    for ex_id in sorted(df_sets.keys()):
        exercise_rom[ex_id] = _rom_of_exercise_sets(df_sets[ex_id], ex_id)

    return SessionSummary(session_name=session_name, exercise_rom=exercise_rom)


def build_session_from_dir(folder: Path, session_name: str) -> SessionSummary:
    """
    Expect 9 .mot files in `folder`. We infer ejercicio (1..3) and set (1..3)
    from the filename pattern "..._<set>_<exercise>.mot" if present; otherwise
    we group by best effort.
    """
    files = sorted(folder.glob("*.mot"))
    if len(files) < 3:
        raise ValueError(f"Found only {len(files)} .mot files in {folder}")

    # Group by exercise and set by parsing trailing numbers: *_<set>_<exercise>.mot
    import re
    grouped: Dict[int, Dict[int, Path]] = {}
    for f in files:
        m = re.search(r'_(\d)_(\d)\.mot$', f.name)
        if m:
            set_num = int(m.group(1))
            ejercicio = int(m.group(2))
        else:
            # fallback: do round-robin
            idx = len(grouped) % 3 + 1
            ejercicio = idx
            set_num = (sum(len(v) for v in grouped.values()) % 3) + 1
        grouped.setdefault(ejercicio, {})[set_num] = f

    # Load
    df_sets: Dict[int, Dict[int, pd.DataFrame]] = {}
    for ejercicio, sets in grouped.items():
        df_sets[ejercicio] = {}
        for set_num, p in sets.items():
            df_sets[ejercicio][set_num] = _read_mot_from_path(p)

    # Compute average ROM per exercise
    exercise_rom: Dict[int, float] = {}
    for ex_id in sorted(df_sets.keys()):
        exercise_rom[ex_id] = _rom_of_exercise_sets(df_sets[ex_id], ex_id)

    return SessionSummary(session_name=session_name, exercise_rom=exercise_rom)


# ------------------------------ Plotting --------------------------------------
def plot_summary_radar(out_path: Path, a: SessionSummary, b: SessionSummary):
    labels = [EXERCISE_LABELS[i] for i in sorted(set(a.exercise_rom.keys()) | set(b.exercise_rom.keys()))]
    a_vals = [a.exercise_rom.get(i, 0.0) for i in range(1, 4)]
    b_vals = [b.exercise_rom.get(i, 0.0) for i in range(1, 4)]

    if _USE_PROJECT_RADAR:
        # Use your project's RadarPlotter (expects data in a specific format)
        try:
            rp = RadarPlotter(title="Resumen de sesiones", labels=labels)  # type: ignore
            rp.add_series(a.session_name, a_vals)  # type: ignore
            rp.add_series(b.session_name, b_vals)  # type: ignore
            rp.save(out_path)  # type: ignore
            return
        except Exception as e:
            print(f"[WARN] Falling back to internal radar due to: {e}")

    # Fallback radar
    fig = plt.figure(figsize=(7, 7))
    ax = fig.add_subplot(111, projection="polar")
    _fallback_radar(ax, labels=labels, series={a.session_name: a_vals, b.session_name: b_vals})
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


# ------------------------------- CLI ------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Create a summary radar plot comparing two sessions.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--prueba-a", type=int, help="prueba_contador_id for Session A")
    src.add_argument("--dir-a", type=str, help="directory containing 9 .mot files for Session A")
    ap.add_argument("--prueba-b", type=int, help="prueba_contador_id for Session B")
    ap.add_argument("--dir-b", type=str, help="directory containing 9 .mot files for Session B")
    ap.add_argument("--db", type=str, default=None, help="Path to SQLite DB (optional if your project provides database.db.get_connection())")
    ap.add_argument("--out", type=str, default="summary_radar.png", help="Output image path")
    ap.add_argument("--label-a", type=str, default="Sesión A", help="Legend name for Session A")
    ap.add_argument("--label-b", type=str, default="Sesión B", help="Legend name for Session B")

    args = ap.parse_args()

    # Validate the second source matches the first mode (db vs dir)
    using_db = args.prueba_a is not None
    if using_db and args.prueba_b is None:
        ap.error("When using --prueba-a you must also pass --prueba-b.")
    if not using_db and args.dir_b is None:
        ap.error("When using --dir-a you must also pass --dir-b.")

    if using_db:
        conn = _get_connection(args.db)
        # Ensure both pruebas belong to the same patient
        pid_a = _get_patient_id_for_prueba(conn, args.prueba_a)
        pid_b = _get_patient_id_for_prueba(conn, args.prueba_b)
        if pid_a != pid_b:
            raise SystemExit(f"ERROR: The two sessions do not belong to the same patient (A:{pid_a} vs B:{pid_b}).")

        sess_a = build_session_from_db(conn, args.prueba_a, args.label_a)
        sess_b = build_session_from_db(conn, args.prueba_b, args.label_b)

    else:
        dA = Path(args.dir_a).expanduser().resolve()
        dB = Path(args.dir_b).expanduser().resolve()
        if not dA.exists() or not dA.is_dir():
            raise SystemExit(f"Session A directory not found: {dA}")
        if not dB.exists() or not dB.is_dir():
            raise SystemExit(f"Session B directory not found: {dB}")

        sess_a = build_session_from_dir(dA, args.label_a)
        sess_b = build_session_from_dir(dB, args.label_b)

    out_path = Path(args.out).expanduser().resolve()
    plot_summary_radar(out_path, sess_a, sess_b)
    print(f"[OK] Saved radar to {out_path}")

if __name__ == "__main__":
    main()
