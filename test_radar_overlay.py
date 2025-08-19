# -*- coding: utf-8 -*-
"""
Created on Tue Aug 12 23:43:18 2025

@author: Scott
"""

from reports.plotters.radar_plotter import plot_sessions_radar_overlay
import os


def save_image(buf, filename):
    """Helper to save BytesIO to file."""
    with open(filename, "wb") as f:
        f.write(buf.read())


if __name__ == "__main__":
    # Replace these IDs with real prueba_contador_id values from your DB
    prueba_ids = [69, 72]

    print(f"🔍 Testing radar overlay for sessions: {prueba_ids}")

    # Generate radar plots for HI
    image_map_hi = plot_sessions_radar_overlay(
        prueba_ids, hombro="HI", debug=False)
    for key, buf in image_map_hi.items():
        if hasattr(buf, "seek"):
            buf.seek(0)
            save_image(buf, f"radar_overlay_{key}_HI.png")
            print(f"✅ Saved HI radar plot: radar_overlay_{key}_HI.png")
        else:
            print(f"❌ HI plot for {key} is invalid.")

    # Generate radar plots for HD
    image_map_hd = plot_sessions_radar_overlay(
        prueba_ids, hombro="HD", debug=False)
    for key, buf in image_map_hd.items():
        if hasattr(buf, "seek"):
            buf.seek(0)
            save_image(buf, f"radar_overlay_{key}_HD.png")
            print(f"✅ Saved HD radar plot: radar_overlay_{key}_HD.png")
        else:
            print(f"❌ HD plot for {key} is invalid.")

    print("🎯 Test complete. Check the generated PNG files.")
