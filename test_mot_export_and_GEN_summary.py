# -*- coding: utf-8 -*-
"""
Created on Tue Aug 12 10:47:29 2025

@author: Scott
"""

# scripts/generate_summary_radar.py
# -*- coding: utf-8 -*-
"""
Generate an overlaid radar chart comparing TWO sessions from the SAME patient.

- Reuses MOT extraction from test_mot_export_and_GEN.extract_mot_files_from_db
- Reuses column mapping + labels from reports/plotters/radar.py

Usage:
    python scripts/generate_summary_radar.py --a 101 --b 118 --hombro HI --set latest --out out/radar_101_118.png
"""


# --- Import your project helpers ---
# (Assumes you run this inside the repo so these modules resolve)
# If your radar.py lives under reports/plotters, import-friendly copy here:


# === SAME LABELS AND MAPPING YOU USE INSIDE radar.py ===
from radar import _plot_radar_set  # only to borrow labels & mapping idea; we won't call it directly
LABELS = [
    "Flexión", "Abducción", "Rotación Ext.",
    "Extensión", "Aducción", "Rotación Int."
]

MOTION_COLUMN_MAP = {
    "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
    "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
}

# Colors roughly matching your style (reds for HI, blues for HD)
SESSION_COLORS = {
    "HI": ("#cc0000", "#990000"),
    "HD": ("#3366cc", "#003366"),
}


def build_sets_dict(mot_data, hombro):
    """
    Convert mot_data list -> per-set dict with the six values you use on radar:
      { set_number: {
          'flex_max','flex_min','abd_max','abd_min','rot_max','rot_min'
        }, ... }
    """
    col_map = MOTION_COLUMN_MAP[hombro]
    sets = {}

    for entry in mot_data:
        if entry.get("ejercicio") not in ("flex", "abd", "rot"):
            continue
        df = entry["data"]
        set_number = entry.get("set", 1)
        key = entry["ejercicio"]  # 'flex' | 'abd' | 'rot'
        col = col_map.get(key)
        if not col or col not in df.columns:
            continue
        sets.setdefault(set_number, {})
        sets[set_number][f"{key}_max"] = float(df[col].max())
        sets[set_number][f"{key}_min"] = float(df[col].min())

    return sets


def pick_set_number(sets_dict, selector="latest"):
    """
    Pick which set to plot. 'latest' -> max set number, or an explicit integer.
    """
    if not sets_dict:
        return None

    if selector == "latest":
        return max(sets_dict.keys())
    try:
        n = int(selector)
        return n if n in sets_dict else None
    except Exception:
        return None


def values_for_radar(six_dict):
    """
    Order the 6 values the same way your radar.py does:
      [flex_max, abd_max, rot_max, flex_min, abd_min, rot_min]
    """
    return [
        six_dict.get("flex_max", 0.0),
        six_dict.get("abd_max", 0.0),
        six_dict.get("rot_max", 0.0),
        six_dict.get("flex_min", 0.0),
        six_dict.get("abd_min", 0.0),
        six_dict.get("rot_min", 0.0),
    ]


def plot_two_session_radar(values_a, values_b, hombro, label_a, label_b, out_path=None, show=False):
    """
    Draw one polar axis and overlay two polygons (Session A vs Session B).
    """
    num_vars = len(LABELS)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]

    vA = values_a + values_a[:1]
    vB = values_b + values_b[:1]

    c1, c2 = SESSION_COLORS[hombro]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

    # Style similar to your radar
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_rlabel_position(0)

    # No radial ticks (clean look like yours)
    ax.set_yticklabels([])

    # Labels placed around
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(LABELS, fontsize=10, fontweight='bold')

    # Session A polygon
    ax.plot(angles, vA, color=c1, linewidth=2, label=label_a)
    ax.fill(angles, vA, color=c1, alpha=0.25)

    # Session B polygon
    ax.plot(angles, vB, color=c2, linewidth=2, label=label_b)
    ax.fill(angles, vB, color=c2, alpha=0.25)

    ax.set_title(f"Resumen Radar — {hombro}", fontsize=13, pad=18)
    ax.legend(loc="upper right", bbox_to_anchor=(1.15, 1.15))

    plt.tight_layout()
    if out_path:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        fig.savefig(out_path, dpi=300, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(
        description="Create overlaid radar plot for two sessions of the SAME patient.")
    ap.add_argument("--a", "--session-a", dest="session_a", required=True,
                    type=int, help="First session prueba_contador_id")
    ap.add_argument("--b", "--session-b", dest="session_b", required=True,
                    type=int, help="Second session prueba_contador_id")
    ap.add_argument("--hombro", choices=["HI", "HD"], default="HI",
                    help="Shoulder: HI (izquierdo) or HD (derecho)")
    ap.add_argument("--set", dest="set_selector", default="latest",
                    help="Which set to use: 'latest' (default) or an integer set number")
    ap.add_argument("--out", dest="out_path",
                    default="test_exports/summary_radar.png", help="Output PNG path")
    ap.add_argument("--show", action="store_true", help="Show the plot window")
    args = ap.parse_args()

    # Enforce SAME patient
    pac_a = get_paciente_id_from_prueba(args.session_a)
    pac_b = get_paciente_id_from_prueba(args.session_b)
    if not pac_a or not pac_b:
        raise SystemExit(
            "❌ Could not resolve paciente_id for one or both sessions.")
    if str(pac_a) != str(pac_b):
        raise SystemExit(
            f"❌ Sessions belong to different patients: {pac_a} vs {pac_b}")

    # Load mot entries for each session
    mot_a = extract_mot_files_from_db(args.session_a)
    mot_b = extract_mot_files_from_db(args.session_b)

    sets_a = build_sets_dict(mot_a, args.hombro)
    sets_b = build_sets_dict(mot_b, args.hombro)

    pick_a = pick_set_number(sets_a, args.set_selector)
    pick_b = pick_set_number(sets_b, args.set_selector)
    if pick_a is None:
        raise SystemExit(
            f"❌ Session A ({args.session_a}) has no usable data/sets for hombro={args.hombro}.")
    if pick_b is None:
        raise SystemExit(
            f"❌ Session B ({args.session_b}) has no usable data/sets for hombro={args.hombro}.")

    vals_a = values_for_radar(sets_a[pick_a])
    vals_b = values_for_radar(sets_b[pick_b])

    label_a = f"Sesión {args.session_a} (Set {pick_a})"
    label_b = f"Sesión {args.session_b} (Set {pick_b})"

    plot_two_session_radar(vals_a, vals_b, args.hombro, label_a,
                           label_b, out_path=args.out_path, show=args.show)
    print(f"✅ Saved radar to: {args.out_path} (Paciente {pac_a})")


if __name__ == "__main__":
    main()
