
import matplotlib.pyplot as plt
import io
import re
from reports.plotters.plot_joint_range import JointRangePlotter


def calculate_zone_durations(df, column, zones):
    durations = [0.0] * len(zones)
    time = df["time"].values
    angle = df[column].values

    for i in range(1, len(df)):
        delta_t = time[i] - time[i - 1]
        angle_val = angle[i]
        for j, (start, end, _, _) in enumerate(zones):
            if start <= angle_val <= end:
                durations[j] += delta_t
                break

    total_time = sum(durations)
    return [(d / total_time) * 100 if total_time > 0 else 0 for d in durations]


def extract_sets_per_motion(mot_data, shoulder):
    side_suffix = "_l" if shoulder == "HI" else "_r"
    relevant_cols = {
        "flex": f"arm_flex{side_suffix}",
        "abd": f"arm_add{side_suffix}",
        "rot": f"arm_rot{side_suffix}"
    }

    sets_by_motion = {"flex": [], "abd": [], "rot": []}
    for entry in mot_data:
        motion_type = entry.get("ejercicio")
        df = entry.get("data")
        set_number = entry.get("set", 1)  # ✅ Use preassigned set
        if motion_type in relevant_cols and relevant_cols[motion_type] in df.columns:
            sets_by_motion[motion_type].append((set_number, df))
    return sets_by_motion


def plot_tiempo_de_permanencia_grid(mot_data, show_debug=False):
    buf = io.BytesIO()
    fig, axes = plt.subplots(3, 2, figsize=(6.79, 8.53), squeeze=False)

    motion_types = ["flex", "abd", "rot"]
    shoulder_labels = ["HI", "HD"]
    motion_titles = {
        "flex": "Flexión/Extensión",
        "abd": "Abducción/Aducción",
        "rot": "Rotación Interna/Externa"
    }

    color_map = {
        "HI": ["#ff9999", "#cc0000", "#990000"],
        "HD": ["#99ccff", "#3366cc", "#003366"]
    }

    column_map = {
        "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
        "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
    }

    for col, shoulder in enumerate(shoulder_labels):
        sets_by_motion = extract_sets_per_motion(mot_data, shoulder)

        for row, motion_type in enumerate(motion_types):
            ax = axes[row][col]
            plotter = JointRangePlotter({
                "flex": "flexion_extension",
                "abd": "abduccion_aduccion",
                "rot": "rotacion_interna_externa"
            }[motion_type])
            zones = plotter.config["zones"]
            zone_labels = [label for _, _, _, label in zones]
            n_zones = len(zones)
            x_positions = list(range(n_zones))
            bar_width = 0.2

            for i, (_, _, color, _) in enumerate(zones):
                ax.axvspan(i - 0.5, i + 0.5, facecolor=color, alpha=0.25)

            all_sets = sets_by_motion[motion_type]
            num_sets = len(all_sets)
            offset_start = -((num_sets - 1) / 2) * bar_width

            for s_idx, (set_num, df) in enumerate(all_sets):
                offset = offset_start + s_idx * bar_width
                durations = calculate_zone_durations(
                    df, column_map[shoulder][motion_type], zones)
                adjusted_x = [x + offset for x in x_positions]
                ax.bar(adjusted_x, durations, width=bar_width,
                       color=color_map[shoulder][s_idx % 3], label=f"Set {set_num}")

            ax.set_xticks(x_positions)
            ax.set_xticklabels(zone_labels, rotation=10, fontsize=8)
            ax.set_title(f"{shoulder} - {motion_titles[motion_type]}")
            ax.set_ylabel("% Tiempo" if col == 0 else "")
            ax.set_ylim(0, 100)
            ax.grid(True, axis='y', linestyle="--", alpha=0.4)
            if row == 2:
                ax.set_xlabel("Zonas")
            ax.legend(fontsize=6, loc="upper right")

    plt.tight_layout()
    if show_debug:
        plt.show()
    # else:
    plt.savefig(buf, format="png", dpi=300)
    plt.close()
    buf.seek(0)
    return buf
