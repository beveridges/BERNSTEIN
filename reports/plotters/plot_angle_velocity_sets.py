
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from io import BytesIO


def compute_velocity(df, column, time_col="time"):
    displacement = df[column].to_numpy()
    time = df[time_col].to_numpy()
    velocity = np.gradient(displacement, time)
    return displacement, velocity


def plot_angle_velocity_grid(mot_data, hombro="ambos", show_debug=False):
    angle_columns = {
        "HI": {
            "flex": "arm_flex_l",
            "abd": "arm_add_l",
            "rot": "arm_rot_l",
        },
        "HD": {
            "flex": "arm_flex_r",
            "abd": "arm_add_r",
            "rot": "arm_rot_r",
        },
    }

    hi_colors = ["#ff9999", "#cc0000", "#990000"]
    hd_colors = ["#99ccff", "#3366cc", "#003366"]
    title_labels = {
        "flex": "Flexión/Extensión",
        "abd": "Abducción/Aducción",
        "rot": "Rotación Interna/Externa"
    }

    fig, axes = plt.subplots(3, 2, figsize=(10, 12))
    ejercicios = ["flex", "abd", "rot"]

    for row, ejercicio in enumerate(ejercicios):
        for col, side in enumerate(["HI", "HD"]):
            ax = axes[row, col]
            color_set = hi_colors if side == "HI" else hd_colors
            matching_sets = sorted([
                entry for entry in mot_data
                if entry["ejercicio"] == ejercicio and angle_columns[side][ejercicio] in entry["data"].columns
            ], key=lambda x: x["set"])

            if not matching_sets:
                ax.set_title(f"{side} - {title_labels[ejercicio]} (sin datos)")
                continue

            for i, entry in enumerate(matching_sets[:3]):
                df = entry["data"]
                colname = angle_columns[side][ejercicio]
                angle, velocity = compute_velocity(df, colname)
                ax.plot(angle, velocity,
                        color=color_set[i], linewidth=2, label=f"Set {i+1}")

            ax.set_title(f"{side} - {title_labels[ejercicio]}", fontsize=12)
            ax.set_xlabel("Ángulo (°)")
            ax.set_ylabel("Velocidad (°/s)")
            ax.legend(loc='upper right', fontsize=9)
            ax.grid(True)

    plt.tight_layout()

    if show_debug:
        plt.show()

    return fig

    # return None
    # else:
    #     buf = BytesIO()
    #     fig.savefig(buf, format='png', dpi=300, bbox_inches='tight')
    #     buf.seek(0)
    #     plt.close(fig)
    #     return buf
