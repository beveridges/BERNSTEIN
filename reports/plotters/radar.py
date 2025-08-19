# # reports/plotters/radar.py


from io import BytesIO
import matplotlib.pyplot as plt
import numpy as np


def _plot_radar_set(mot_data, hombro, debug=False, summary=None):
    """
    Overlaid radar chart for multiple sessions (averaged sets).
    mot_data: list of dicts with 'session', 'ejercicio', 'data'
    hombro: 'HI' or 'HD'
    """

    import matplotlib.pyplot as plt
    import numpy as np
    from io import BytesIO

    # Map exercise -> column names for each shoulder
    motion_map = {
        "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
        "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
    }

    labels = [
        "Flexión", "Abducción", "Rotación Ext.",
        "Extensión", "Aducción", "Rotación Int."
    ]
    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]  # close loop

    # Distinct colors per session
    session_colors = ["#ff9999", "#99ccff", "#99ff99", "#ffcc99", "#cc99ff"]

    # Organize data by session
    sessions_dict = {}
    for entry in mot_data:
        if entry["ejercicio"] not in ["flex", "abd", "rot"]:
            continue
        if "session" not in entry:
            entry["session"] = "Session 1"  # fallback
        if entry["session"] not in sessions_dict:
            sessions_dict[entry["session"]] = {}
        df = entry["data"]
        col = motion_map[hombro][entry["ejercicio"]]
        if col in df.columns:
            sessions_dict[entry["session"]
                          ][f"{entry['ejercicio']}_max"] = df[col].max()
            sessions_dict[entry["session"]
                          ][f"{entry['ejercicio']}_min"] = df[col].min()

    # === Plot ===
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_rlabel_position(0)
    ax.set_xticks([])
    ax.set_yticklabels([])

    push_labels = {"Abducción", "Aducción"}
    for angle, label in zip(angles[:-1], labels):
        radius = 1.35 if label in push_labels else (
            1.15 if label in {"Flexión", "Extensión"} else 1.4)
        ax.text(angle, radius, label, size=10, weight='bold',
                ha='center', va='center', transform=ax.get_xaxis_transform())

    # Plot each session
    for idx, (session_name, s) in enumerate(sessions_dict.items()):
        if len(s) < 6:
            continue
        values = [
            s.get("flex_max", 0), s.get("abd_max", 0), s.get("rot_max", 0),
            s.get("flex_min", 0), s.get("abd_min", 0), s.get("rot_min", 0)
        ]
        values += values[:1]
        color = session_colors[idx % len(session_colors)]
        ax.plot(angles, values, color=color, linewidth=2, label=session_name)
        ax.fill(angles, values, color=color, alpha=0.25)

    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    ax.set_title(f"{hombro} — Radar Overlay", fontsize=14, weight='bold')

    plt.tight_layout()

    if debug:
        plt.show()
        return None

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


# def _plot_radar_set(mot_data, hombro, debug=False, summary=None):
#     motion_map = {
#         "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
#         "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
#     }

#     labels = [
#         "Flexión", "Abducción", "Rotación Ext.",
#         "Extensión", "Aducción", "Rotación Int."
#     ]
#     num_vars = len(labels)
#     angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
#     angles += angles[:1]

#     color_palettes = {
#         "HI": ["#ff9999", "#cc0000", "#990000"],
#         "HD": ["#99ccff", "#3366cc", "#003366"]
#     }

#     sets = {}
#     for entry in mot_data:
#         if entry["ejercicio"] not in ["flex", "abd", "rot"]:
#             continue
#         df = entry["data"]
#         column = motion_map[hombro][entry["ejercicio"]]
#         set_number = entry.get("set", 1)
#         if column in df.columns:
#             sets.setdefault(set_number, {})
#             sets[set_number][f"{entry['ejercicio']}_max"] = df[column].max()
#             sets[set_number][f"{entry['ejercicio']}_min"] = df[column].min()

#     fig = plt.figure(figsize=(10, 12))
#     positions = [
#         [0.05, 0.70, 0.35, 0.23], [0.55, 0.70, 0.35, 0.23],
#         [0.05, 0.39, 0.35, 0.23], [0.55, 0.39, 0.35, 0.23],
#         [0.05, 0.08, 0.35, 0.23], [0.55, 0.08, 0.35, 0.23],
#     ]

#     for i, set_number in enumerate(sorted(sets.keys())):
#         s = sets[set_number]
#         if len(s) < 6:
#             continue

#         ax = fig.add_axes(positions[i * 2], polar=True)
#         table_ax = fig.add_axes(positions[i * 2 + 1])
#         table_ax.axis("off")

#         ax.set_theta_offset(np.pi / 2)
#         ax.set_theta_direction(-1)
#         ax.set_rlabel_position(0)
#         ax.set_xticks([])

#         values = [
#             s.get("flex_max", 0), s.get("abd_max", 0), s.get("rot_max", 0),
#             s.get("flex_min", 0), s.get("abd_min", 0), s.get("rot_min", 0)
#         ]
#         values += values[:1]

#         color = color_palettes[hombro][i]
#         ax.plot(angles, values, color=color, linewidth=2)
#         ax.fill(angles, values, color=color, alpha=0.25)

#         push_labels = {"Abducción", "Aducción"}
#         for angle, label in zip(angles[:-1], labels):
#             radius = 1.35 if label in push_labels else (
#                 1.15 if label in {"Flexión", "Extensión"} else 1.4)
#             ax.text(angle, radius, label, size=10, weight='bold',
#                     ha='center', va='center', transform=ax.get_xaxis_transform())

#         table = table_ax.table(
#             cellText=[
#                 [f"{s.get('flex_max', 0):.1f}", f"{s.get('flex_min', 0):.1f}"],
#                 [f"{s.get('abd_max', 0):.1f}", f"{s.get('abd_min', 0):.1f}"],
#                 [f"{s.get('rot_max', 0):.1f}", f"{s.get('rot_min', 0):.1f}"]
#             ],
#             rowLabels=["Flexión", "Abducción", "Rotación"],
#             colLabels=["Max", "Min"],
#             loc='center',
#             cellLoc='center'
#         )

#         for (row, col), cell in table.get_celld().items():
#             text = cell.get_text().get_text().strip().lower()
#             if text in ["max", "min"]:
#                 cell.set_facecolor(color)
#                 cell.set_text_props(color='white', weight='bold')
#             else:
#                 cell.set_facecolor("white")

#         fig.text(0.5, 0.93 - (i * 0.305), f"{hombro} - Set {set_number}",
#                  ha='center', va='bottom', fontsize=14, weight='bold')

#     plt.tight_layout(rect=[0, 0, 1, 0.96])

#     if debug:
#         plt.show()
#         return None

#     buf = BytesIO()
#     fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#     plt.close(fig)
#     buf.seek(0)
#     return buf


# from io import BytesIO
# import matplotlib.pyplot as plt


# def _plot_radar_set(mot_data, hombro, debug=False, summary=None):
#     """
#     Create a radar chart for HI or HD using .mot data.

#     Args:
#         mot_data (list): List of motion dicts with 'data', 'ejercicio', 'set'.
#         hombro (str): 'HI' or 'HD'.
#         debug (bool): If True, shows plot.
#         summary (dict): Optional future support.

#     Returns:
#         BytesIO buffer or None (if debug=True).
#     """
#     # === Step 1: Prepare data ===
#     angle_keys = {
#         "HI": ["arm_flex_l", "arm_add_l", "arm_rot_l"],
#         "HD": ["arm_flex_r", "arm_add_r", "arm_rot_r"]
#     }[hombro]

#     angle_labels = [
#         "Flexión/Extensión",
#         "Abducción/Aducción",
#         "Rotación Interna/Externa"
#     ]

#     # Most recent 3 sets
#     latest_sets = sorted(
#         [e for e in mot_data if e["ejercicio"] in ["flex", "abd", "rot"]],
#         key=lambda x: x.get("set", 0),
#         reverse=True
#     )[:3]

#     datasets = []
#     for entry in latest_sets:
#         df = entry["data"]
#         set_index = entry.get("set", 0)
#         row = []

#         for col in angle_keys:
#             if col in df.columns:
#                 angle_range = df[col].max() - df[col].min()
#                 row.append(angle_range)
#             else:
#                 row.append(0)

#         datasets.append((set_index, row))

#     if not datasets:
#         return None  # nothing to plot

#     # === Step 2: Plot ===
#     angles = [n / float(len(angle_labels)) * 2 *
#               3.1416 for n in range(len(angle_labels))]
#     angles += angles[:1]

#     fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))

#     color_map = {
#         1: "#ff9999",
#         2: "#cc0000",
#         3: "#990000"
#     } if hombro == "HI" else {
#         1: "#99ccff",
#         2: "#3366cc",
#         3: "#003366"
#     }

#     for set_index, values in sorted(datasets):
#         values += values[:1]  # close the loop
#         ax.plot(angles, values, label=f"Set {set_index}", color=color_map.get(
#             set_index, "gray"))
#         ax.fill(angles, values, alpha=0.25,
#                 color=color_map.get(set_index, "gray"))

#     ax.set_xticks(angles[:-1])
#     ax.set_xticklabels(angle_labels, fontsize=10)
#     ax.set_yticklabels([])
#     ax.set_title(f"Ángulos por tipo de movimiento - {hombro}", size=12)
#     ax.legend(loc="upper right", bbox_to_anchor=(1.1, 1.1))

#     plt.tight_layout()

#     if summary:
#         # TODO: handle mean overlays
#         pass

#     if debug:
#         plt.show()
#         return None

#     buf = BytesIO()
#     fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#     plt.close(fig)
#     buf.seek(0)
#     return buf
