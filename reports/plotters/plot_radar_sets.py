
import matplotlib.pyplot as plt
import numpy as np
from io import BytesIO


def plot_radar_sets_from_mot_data(mot_data, shoulder_label="HI", show_debug=False):
    shoulder_label = shoulder_label.upper()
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
    angles += angles[:1]

    color_palettes = {
        "HI": ["#ff9999", "#cc0000", "#990000"],
        "HD": ["#99ccff", "#3366cc", "#003366"]
    }

    sets = {1: {}, 2: {}, 3: {}}
    for entry in mot_data:
        if entry["ejercicio"] not in ["flex", "abd", "rot"]:
            continue
        df = entry["data"]
        column = motion_map[shoulder_label][entry["ejercicio"]]
        set_number = entry.get("set", 1)
        if column in df.columns:
            if set_number not in sets:
                sets[set_number] = {}
            if entry["ejercicio"] == "flex":
                sets[set_number]["flex_max"] = df[column].max()
                sets[set_number]["flex_min"] = df[column].min()
            elif entry["ejercicio"] == "abd":
                sets[set_number]["abd_max"] = df[column].max()
                sets[set_number]["abd_min"] = df[column].min()
            elif entry["ejercicio"] == "rot":
                sets[set_number]["rot_max"] = df[column].max()
                sets[set_number]["rot_min"] = df[column].min()

    fig, axes = plt.subplots(3, 2, figsize=(10, 12), subplot_kw=dict(polar=True))

    for i, set_number in enumerate(sorted(sets.keys())):
        ax = axes[i, 0]
        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)
        ax.set_rlabel_position(0)
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=8)

        s = sets[set_number]
        if len(s) < 6:
            continue

        values = [
            s.get("flex_max", 0),
            s.get("abd_max", 0),
            s.get("rot_max", 0),
            s.get("flex_min", 0),
            s.get("abd_min", 0),
            s.get("rot_min", 0)
        ]
        values += values[:1]

        color = color_palettes[shoulder_label][i]
        ax.plot(angles, values, color=color, linewidth=2)
        ax.fill(angles, values, color=color, alpha=0.25)
        ax.set_title("")  # Clear previous title

        table_ax = axes[i, 1]
        table_ax.axis("off")

        row_labels = ["Flexión", "Abducción", "Rotación"]
        col_labels = ["Max", "Min"]
        cell_data = [
            [f"{s.get('flex_max', 0):.1f}", f"{s.get('flex_min', 0):.1f}"],
            [f"{s.get('abd_max', 0):.1f}", f"{s.get('abd_min', 0):.1f}"],
            [f"{s.get('rot_max', 0):.1f}", f"{s.get('rot_min', 0):.1f}"],
        ]

        table = table_ax.table(
            cellText=cell_data,
            rowLabels=row_labels,
            colLabels=col_labels,
            loc='center',
            cellLoc='center'
        )

        # Color ONLY Max/Min header cells
        for (row, col), cell in table.get_celld().items():
            txt = cell.get_text().get_text().strip().lower()
            if txt in ["max", "min"]:
                cell.set_facecolor(color)
                cell.set_text_props(color='white', weight='bold')
            else:
                cell.set_facecolor("white")

        # Centered supertitle above this row
        fig.text(
            0.5,                # center horizontally
            0.93 - (i * 0.305), # vertically place each title near its row
            f"{shoulder_label} - Set {set_number}",
            ha='center', va='bottom',
            fontsize=14, weight='bold'
        )

    plt.tight_layout(rect=[0, 0, 1, 0.96])

    if show_debug:
        plt.show()
        return None

    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=300, bbox_inches='tight')
    buf.seek(0)
    plt.close(fig)
    return buf
