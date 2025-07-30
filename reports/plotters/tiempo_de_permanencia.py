from io import BytesIO
import matplotlib.pyplot as plt


# -- CUSTOM ---------------------
from reports.plotters.plot_utils import set_global_plot_style
from .zone_configs import ZONE_CONFIGS

set_global_plot_style()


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
        set_number = entry.get("set", 1)
        if motion_type in relevant_cols and relevant_cols[motion_type] in df.columns:
            sets_by_motion[motion_type].append((set_number, df))
    return sets_by_motion


def _plot_tiempo_de_permanencia_set(mot_data, hombro="ambos", debug=False):
    # fig, axes = plt.subplots(3, 2, figsize=(6.79, 8.53), squeeze=False)
    # cols = len(shoulder_labels)
    # fig, axes = plt.subplots(3, cols, figsize=(
    #     3.39 * cols, 8.53), squeeze=False)

    motion_types = ["flex", "abd", "rot"]
    # shoulder_labels = ["HI", "HD"]
    if hombro.lower() == "hi":
        shoulder_labels = ["HI"]
    elif hombro.lower() == "hd":
        shoulder_labels = ["HD"]
    else:
        shoulder_labels = ["HI", "HD"]

    cols = len(shoulder_labels)
    fig, axes = plt.subplots(3, cols, figsize=(6.57, 8.26), squeeze=False)
    # fig, axes = plt.subplots(3, cols, figsize=(
    #     5 * cols, 7), squeeze=False)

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
            # plotter = JointRangePlotter({
            #     "flex": "flexion_extension",
            #     "abd": "abduccion_aduccion",
            #     "rot": "rotacion_interna_externa"
            # }[motion_type])
            # zones = plotter.config["zones"]

            motion_to_zone_key = {
                "flex": "flexion_extension",
                "abd": "abduccion_aduccion",
                "rot": "rotacion_interna_externa"
            }
            zone_key = motion_to_zone_key[motion_type]
            zones = ZONE_CONFIGS[zone_key]["zones"]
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
            ax.set_title(
                f"{shoulder} - {motion_titles[motion_type]}", fontsize=10)
            ax.set_ylabel("% Tiempo" if col == 0 else "", fontsize=9)
            ax.set_ylim(0, 100)
            ax.grid(True, axis='y', linestyle="--", alpha=0.4)
            if row == 2:
                ax.set_xlabel("Zonas")
            ax.legend(loc="upper right", fontsize=7)

    plt.tight_layout()
    if debug:
        plt.show()
        return None

    plt.tight_layout()
    return fig


def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
    hombro = hombro.lower()
    image_map = {}

    if hombro in ("hi", "hd"):
        fig = _plot_tiempo_de_permanencia_set(mot_data, hombro)
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
        buf.seek(0)
        plt.close(fig)
        image_map[f"tiempo_permanencia_{hombro}"] = buf

    elif hombro == "ambos":
        # ✅ Generate left (HI)
        fig_hi = _plot_tiempo_de_permanencia_set(mot_data, hombro="hi")
        buf_hi = BytesIO()
        fig_hi.savefig(buf_hi, format="png", dpi=300, bbox_inches="tight")
        buf_hi.seek(0)
        plt.close(fig_hi)
        image_map["tiempo_permanencia_hi"] = buf_hi

        # ✅ Generate right (HD)
        fig_hd = _plot_tiempo_de_permanencia_set(mot_data, hombro="hd")
        buf_hd = BytesIO()
        fig_hd.savefig(buf_hd, format="png", dpi=300, bbox_inches="tight")
        buf_hd.seek(0)
        plt.close(fig_hd)
        image_map["tiempo_permanencia_hd"] = buf_hd

    else:
        raise ValueError(f"Unsupported hombro value: {hombro}")

    return image_map


# def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
#     hombro = hombro.lower()
#     image_map = {}

#     if hombro in ("hi", "hd"):
#         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro)
#         buf = BytesIO()
#         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#         buf.seek(0)
#         plt.close(fig)
#         image_map[f"tiempo_permanencia_{hombro}"] = buf

#     elif hombro == "ambos":
#         fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="ambos")
#         buf = BytesIO()
#         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#         buf.seek(0)
#         plt.close(fig)
#         image_map["tiempo_permanencia"] = buf

#     else:
#         raise ValueError(f"Unsupported hombro value: {hombro}")

#     return image_map
