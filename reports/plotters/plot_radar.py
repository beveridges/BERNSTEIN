# plot_radar.py
import numpy as np
import matplotlib.pyplot as plt
import io

def generate_radar_plot(raw_values1, raw_values2):
    categories = ["Flexión", "Abducción", "Rotación externa", "Extensión", "Aducción", "Rotación Interna"]
    category_mins = [20, 30, 20, 10, 25, 30]
    category_maxs = [100, 90, 60, 60, 50, 80]
    num_vars = len(categories)

    def normalize(values, vmin, vmax):
        return [(v - mn) / (mx - mn) if mx != mn else 0.5 for v, mn, mx in zip(values, vmin, vmax)]

    values1 = normalize(raw_values1, category_mins, category_maxs)
    values2 = normalize(raw_values2, category_mins, category_maxs)

    plot_values1 = values1 + values1[:1]
    plot_values2 = values2 + values2[:1]

    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles_plot = angles + angles[:1]

    # Create square figure and manually centered polar axes
    # fig = plt.figure(figsize=(6, 6))
    # ax = fig.add_axes([0.2, 0.05, 0.6, 0.9], polar=True)

    fig = plt.figure(figsize=(8, 5))  # Wider
    ax = fig.add_axes([0.15, 0.15, 0.7, 0.7], polar=True)


    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    ax.plot(angles_plot, plot_values1, color='brown', linewidth=2, label="Prueba 1")
    ax.fill(angles_plot, plot_values1, color='brown', alpha=0.2)

    ax.plot(angles_plot, plot_values2, color='red', linewidth=2, label="Prueba 2")
    ax.fill(angles_plot, plot_values2, color='red', alpha=0.2)

    ax.set_ylim(0, 1)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels([])
    ax.grid(color="blue", linestyle="dashed", linewidth=0.5)
    ax.spines['polar'].set_visible(False)
    ax.set_xticks(angles)
    ax.set_xticklabels([])

    for i, label in enumerate(categories):
        angle_rad = angles[i]
        r = 1.15
        ha = 'center'
        if label in ["Abducción", "Rotación externa"]:
            ha = 'left'
        elif label in ["Aducción", "Rotación Interna"]:
            ha = 'right'

        ax.text(angle_rad, r, label, ha=ha, va='center', fontsize=12, fontweight='bold')
        ax.text(angle_rad, 0.03, f"{category_mins[i]}–{category_maxs[i]}", ha='center', va='top', fontsize=8)
        ax.text(angle_rad, values1[i] + 0.05, str(raw_values1[i]), color='brown', fontsize=9, ha='center')
        ax.text(angle_rad, values2[i] - 0.1, str(raw_values2[i]), color='red', fontsize=9, ha='center')

    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))

    # Save plot to in-memory buffer
    buf = io.BytesIO()
    plt.savefig('debug_radar1.png', dpi=300)
    plt.savefig(buf, format='png', dpi=300)
    plt.close()
    buf.seek(0)
    return buf
