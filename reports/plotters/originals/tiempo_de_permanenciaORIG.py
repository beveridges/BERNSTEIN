from io import BytesIO
import matplotlib.pyplot as plt
from reports.plotters.plot_tiempo_de_perm import _plot_tiempo_de_permanencia_set


def generate_tiempo_de_permanencia_images(mot_data, hombro="ambos"):
    """
    Generate tiempo de permanencia plots.

    Returns a dictionary with one or more of the following keys:
    - 'tiempo_permanencia_hi'
    - 'tiempo_permanencia_hd'
    - 'tiempo_permanencia' (if both)
    """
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
        fig = _plot_tiempo_de_permanencia_set(mot_data, hombro="ambos")
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
        buf.seek(0)
        plt.close(fig)
        image_map["tiempo_permanencia"] = buf

    else:
        raise ValueError(f"Unsupported hombro value: {hombro}")

    return image_map
