# plotting/joint_range_plotter.py

from io import BytesIO
import matplotlib.pyplot as plt


class JointRangePlotter:
    def __init__(self, movement_type="flexion_extension"):
        self.movement_type = movement_type
        self.config = self._get_config(movement_type)

    def set_movement_type(self, movement_type):
        """Change movement type if reusing the same object."""
        self.movement_type = movement_type
        self.config = self._get_config(movement_type)

    def _get_config(self, movement_type):
        """Returns zone definitions and titles for each movement."""
        configs = {
            "flexion_extension": {
                "title": "Rango Articular - Flexión/Extensión",
                "zones": [(0, 45, 'whitesmoke', 'Neutro (0–45°)'),
                          (45, 90, 'yellow', 'Medio (46–90°)'),
                          (90, 180, 'orange', 'Extremo (>90°)')]
            },
            "abduccion_aduccion": {
                "title": "Rango Articular - Abducción/Aducción",
                "zones": [(0, 45, 'whitesmoke', 'Aducción (<45°)'),
                          (45, 90, 'yellow', 'Abducción (46–90°)'),
                          (90, 180, 'orange', 'Abducción Extrema (>90°)')]
            },
            "rotacion_interna_externa": {
                "title": "Rango Articular - Rotación Interna/Externa",
                "zones": [(0, 15, 'whitesmoke', 'Rot. Interna'),
                          (13, 30, 'yellow', 'Rot. Externa'),
                          (30, 90, 'orange', 'Rot. Extrema (>30°)')]
            }
        }
        if movement_type not in configs:
            raise ValueError(f"Unsupported movement type: {movement_type}")
        return configs[movement_type]

    def generate_plot(self, values):
        """Generate the joint angle plot and return a PNG buffer."""
        buf = io.BytesIO()
        plt.figure(figsize=(7, 3))

        # Angular background zones
        for start, end, color, label in self.config["zones"]:
            plt.axhspan(start, end, facecolor=color, label=label, alpha=0.3)

        # Plot joint angle over time
        plt.plot(values, label="Ángulo articular", color='blue', linewidth=2)

        plt.title(self.config["title"])
        plt.xlabel("Tiempo (s)")
        plt.ylabel("Ángulo (°)")
        plt.grid(True)
        plt.legend(loc='best')
        plt.tight_layout()

        plt.savefig(buf, format='png', dpi=300)
        plt.close()
        buf.seek(0)
        return buf
