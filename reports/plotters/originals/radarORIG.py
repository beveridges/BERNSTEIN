from io import BytesIO
import matplotlib.pyplot as plt
from reports.plotters.plot_radar_sets import plot_radar_sets_from_mot_data


def generate_radar_images(mot_data, hombro="ambos"):
    """
    Generate radar plots for the report.

    Args:
        mot_data (list): List of motion data dictionaries.
        hombro (str): "hi", "hd", or "ambos".

    Returns:
        dict: Mapping of plot keys to BytesIO buffers.
    """
    image_map = {}
    hombro = hombro.lower()

    def get_radar_buffer(mot_data, hombro_label):
        fig = plot_radar_sets_from_mot_data(
            mot_data, hombro_label)  # MUST return a Figure
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
        buf.seek(0)
        plt.close(fig)
        return buf

    if hombro == "hi":
        image_map["radar_plot_hi"] = get_radar_buffer(mot_data, "HI")
    elif hombro == "hd":
        image_map["radar_plot_hd"] = get_radar_buffer(mot_data, "HD")
    elif hombro == "ambos":
        image_map["radar_plot_hi"] = get_radar_buffer(mot_data, "HI")
        image_map["radar_plot_hd"] = get_radar_buffer(mot_data, "HD")
    else:
        raise ValueError(f"Unsupported hombro value: {hombro}")

    return image_map
