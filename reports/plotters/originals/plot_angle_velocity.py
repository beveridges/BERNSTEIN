import matplotlib.pyplot as plt
import numpy as np
import io

def generate_angle_velocity_plot():
    buf = io.BytesIO()

    # Create asymmetric loop shape (angle vs. angular velocity)
    t = np.linspace(0, 2*np.pi, 100)
    x = 90 * np.cos(t)           # Angle in degrees from -90 to 90
    y = 100 * np.sin(t) * (1 - 0.2 * np.cos(t))  # Velocity in deg/sec

    fig, ax = plt.subplots(figsize=(7.5, 3.5))  # Adjusted for page width
    ax.plot(x, y, color='navy', linewidth=2, alpha=0.8)

    # Optional: additional faded loops
    for scale in np.linspace(0.7, 1.0, 4):
        ax.plot(x * scale, y * scale, color='steelblue', alpha=0.4, linewidth=1)

    # Reference midlines
    ax.axhline(0, color='blue', linestyle='dotted')
    ax.axvline(0, color='blue', linestyle='dotted')

    # Double-headed arrows
    ax.annotate("", xy=(100, 0), xytext=(-100, 0),
                arrowprops=dict(arrowstyle="<->", color='blue', linewidth=1.5))
    ax.annotate("", xy=(0, 120), xytext=(0, -120),
                arrowprops=dict(arrowstyle="<->", color='blue', linewidth=1.5))

    # Directional labels
    ax.text(102, -5, "Extensión →", fontsize=10, color='blue')
    ax.text(-102, -5, "← Flexión", fontsize=10, color='blue')
    ax.text(-10, 123, "↑ Velocidad (°/s)", fontsize=10, color='blue')

    # Axis annotations
    ax.text(0, -130, "Ángulo articular (°)", ha='center', fontsize=10)

    ax.set_xlim(-100, 100)
    ax.set_ylim(-120, 120)
    ax.axis('off')

    plt.tight_layout(pad=1.0)
    plt.savefig(buf, format='png', dpi=300)
    plt.close()
    buf.seek(0)
    return buf
