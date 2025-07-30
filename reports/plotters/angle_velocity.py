# reports/plotters/angle_velocity.py

from io import BytesIO
import matplotlib.pyplot as plt
import numpy as np

def generate_angle_velocity_images(mot_data, hombro="ambos", debug=False):
    image_map = {}

    if hombro.lower() in ("hi", "ambos"):
        image_map["angle_velocity_hi"] = _plot_angle_velocity_set(mot_data, "HI", debug=debug)

    if hombro.lower() in ("hd", "ambos"):
        image_map["angle_velocity_hd"] = _plot_angle_velocity_set(mot_data, "HD", debug=debug)

    return image_map


def _plot_angle_velocity_set(mot_data, hombro, debug=False, summary=None):
    motion_map = {
        "HI": {"flex": "arm_flex_l", "abd": "arm_add_l", "rot": "arm_rot_l"},
        "HD": {"flex": "arm_flex_r", "abd": "arm_add_r", "rot": "arm_rot_r"},
    }

    title_map = {
        "flex": "Flexión/Extensión",
        "abd": "Abducción/Aducción",
        "rot": "Rotación Interna/Externa"
    }

    color_palettes = {
        "HI": ["#ff9999", "#cc0000", "#990000"],
        "HD": ["#99ccff", "#3366cc", "#003366"]
    }

    def compute_velocity(df, col):
        t = df["time"].to_numpy()
        angle = df[col].to_numpy()
        velocity = np.gradient(angle, t)
        return angle, velocity

    fig, axes = plt.subplots(3, 1, figsize=(6.57, 8.26))  # A4 height

    for idx, motion_key in enumerate(["flex", "abd", "rot"]):
        ax = axes[idx]
        colname = motion_map[hombro][motion_key]
        entries = [e for e in mot_data if e["ejercicio"] == motion_key and colname in e["data"].columns]
        if not entries:
            ax.set_title(f"{hombro} - {title_map[motion_key]} (sin datos)")
            continue

        for i, entry in enumerate(sorted(entries, key=lambda x: x.get("set", 0))[:3]):
            df = entry["data"]
            angle, velocity = compute_velocity(df, colname)
            ax.plot(angle, velocity, label=f"Set {entry.get('set', i+1)}",
                    color=color_palettes[hombro][i], linewidth=2)

        ax.set_title(f"{hombro} - {title_map[motion_key]}")
        ax.set_xlabel("Ángulo (°)")
        ax.set_ylabel("Velocidad (°/s)")
        ax.grid(True)
        ax.legend(loc="upper right", fontsize=9)

    plt.tight_layout()

    if debug:
        plt.show()
        return None

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf

















# from io import BytesIO
# import matplotlib.pyplot as plt
# from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid


# def _plot_angle_velocity_set(mot_data, hombro, debug=False, summary=None):
    # """
    # Generate a single angle velocity plot for one shoulder.

    # Args:
        # mot_data (list): Motion data.
        # hombro (str): "HI" or "HD".
        # debug (bool): If True, show plot.
        # summary (any): Reserved for future use.

    # Returns:
        # BytesIO or None
    # """
    # fig = plot_angle_velocity_grid(mot_data, hombro=hombro)

    # if summary:
        # # TODO: add mean overlays later
        # pass

    # if debug:
        # plt.show()
        # return None

    # buf = BytesIO()
    # fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    # plt.close(fig)
    # buf.seek(0)
    # return buf





















# from io import BytesIO
# import matplotlib.pyplot as plt
# from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid


# def generate_angle_velocity_images(mot_data):
    # """
    # Generate angle velocity plots for both shoulders.

    # Args:
        # mot_data (list): Motion data.

    # Returns:
        # dict: {"angle_velocity_hi": BytesIO, "angle_velocity_hd": BytesIO}
    # """
    # image_map = {}

    # for hombro_label in ["HI", "HD"]:
        # fig = plot_angle_velocity_grid(mot_data, hombro=hombro_label)
        # buf = BytesIO()
        # fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
        # buf.seek(0)
        # plt.close(fig)
        # image_map[f"angle_velocity_{hombro_label.lower()}"] = buf

    # return image_map


# from io import BytesIO
# import matplotlib.pyplot as plt
# from reports.plotters.plot_angle_velocity_sets import plot_angle_velocity_grid


# def generate_angle_velocity_images(mot_data, hombro="ambos"):
#     """
#     Generate angle velocity plots for HI, HD, or both.

#     Args:
#         mot_data (list): List of motion data dictionaries.
#         hombro (str): "hi", "hd", or "ambos".

#     Returns:
#         dict: Mapping of plot keys to BytesIO buffers.
#     """
#     image_map = {}
#     hombro = hombro.lower()

#     def get_velocity_buffer(mot_data, hombro_label):
#         fig = plot_angle_velocity_grid(mot_data, hombro=hombro_label)
#         buf = BytesIO()
#         fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
#         buf.seek(0)
#         plt.close(fig)
#         return buf

#     if hombro == "hi":
#         image_map["angle_velocity_hi"] = get_velocity_buffer(mot_data, "HI")
#     elif hombro == "hd":
#         image_map["angle_velocity_hd"] = get_velocity_buffer(mot_data, "HD")
#     elif hombro == "ambos":
#         image_map["angle_velocity_hi"] = get_velocity_buffer(mot_data, "HI")
#         image_map["angle_velocity_hd"] = get_velocity_buffer(mot_data, "HD")
#     else:
#         raise ValueError(f"Unsupported hombro value: {hombro}")

#     return image_map
