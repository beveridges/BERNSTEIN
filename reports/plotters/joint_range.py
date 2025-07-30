# /reports/plotters/joint_range.py

from io import BytesIO
import matplotlib.pyplot as plt

# -- CUSTOM ---------------------
from .zone_configs import ZONE_CONFIGS


def generate_joint_range_images(mot_data, hombro="ambos", debug=False):
    """
    Generate joint range images for HI, HD, or both (ambos).
    Returns a dict with keys: joint_range_hi, joint_range_hd
    """
    image_map = {}

    if hombro.lower() in ("hi", "ambos"):
        image_map["joint_range_hi"] = _plot_joint_set(
            mot_data, hombro="HI", debug=debug)

    if hombro.lower() in ("hd", "ambos"):
        image_map["joint_range_hd"] = _plot_joint_set(
            mot_data, hombro="HD", debug=debug)

    return image_map


def _plot_joint_set(mot_data, hombro, debug=False, summary=None):
    motion_types = {
        "flex": "flexion_extension",
        "abd": "abduccion_aduccion",
        "rot": "rotacion_interna_externa"
    }

    side_map = {
        "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
        "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
    }

    plot_labels = {
        "flex": "Flexión/Extensión",
        "abd": "Abducción/Aducción",
        "rot": "Rotación Interna/Externa"
    }

    arrow_labels = {
        "flex": [("(+) Flexión", "up"), ("(–) Extensión", "down")],
        "abd":  [("(+) Abducción", "up"), ("(–) Aducción", "down")],
        "rot":  [("(+) Rotación Externa", "up"), ("(–) Rotación Interna", "down")]
    }

    color_palettes = {
        "HI": {1: "#ff9999", 2: "#cc0000", 3: "#990000"},
        "HD": {1: "#99ccff", 2: "#3366cc", 3: "#003366"}
    }

    fig, axes = plt.subplots(3, 1, figsize=(6.57, 8.26))

    for idx, motion_key in enumerate(["flex", "abd", "rot"]):
        ax = axes[idx]
        motion_type = motion_types[motion_key]
        column = side_map[hombro][motion_key]
        plot_label = plot_labels[motion_key]

        zones = ZONE_CONFIGS[motion_type]["zones"]

        ax.set_title(f"{hombro} - {plot_label}")

        y_min, y_max = float("inf"), float("-inf")
        for start, end, color, _ in zones:
            ax.axhspan(start, end, facecolor=color, alpha=0.2)
            y_min = min(y_min, start)
            y_max = max(y_max, end)
        ax.set_ylim(y_min, y_max)

        # Plot all matching sets
        for entry in [e for e in mot_data if e["ejercicio"] == motion_key]:
            df = entry["data"]
            set_index = entry.get("set", 0)
            if column in df.columns:
                df["time"] = df["time"] - df["time"].iloc[0]
                ax.plot(df["time"], df[column],
                        label=f"Set {set_index}",
                        color=color_palettes[hombro].get(set_index, "gray"))

        # Arrows
        y_mid = (y_min + y_max) / 2
        y_range = y_max - y_min
        xlim = ax.get_xlim()
        x_center = sum(xlim) / 2
        x_text = x_center + (xlim[1] - xlim[0]) * 0.015

        for label_text, direction in arrow_labels[motion_key]:
            if direction == "up":
                y_pos = y_mid + y_range * 0.05
                dy = y_range * 0.25
            else:
                y_pos = y_mid - y_range * 0.05
                dy = -y_range * 0.25
            ax.annotate("", xy=(x_center, y_pos + dy), xytext=(x_center, y_pos),
                        arrowprops=dict(arrowstyle="->", color="gray", lw=1.5))
            ax.text(x_text, y_pos + dy / 2, label_text,
                    va="center", ha="left", fontsize=9, color="gray")

        ax.grid(True)
        if idx == 2:
            ax.set_xlabel("Tiempo (s)")
        ax.set_ylabel("Ángulo (°)")

    plt.tight_layout()

    if summary:
        # TODO Placeholder: in future, overlay mean ranges
        pass

    if debug:
        plt.show()
        return None

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf
