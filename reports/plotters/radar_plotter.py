# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 21:52:00 2025
@author: Scott
"""

# was: from ...data_loader import extract_mot_files_from_db
from helpers.prueba_helpers import extract_mot_files_from_db

import pandas as pd
from .base_plotter import BasePlotter
from .radar import _plot_radar_set


class RadarPlotter(BasePlotter):
    key_prefix = "radar_plot"

    def plot_single(self, hombro):
        return _plot_radar_set(
            self.mot_data,
            hombro.upper(),
            debug=self.debug,
            summary=self.summary_data  # Optional for future use
        )


def average_sets_for_session(mot_data):
    """Average the 3 sets for each exercise type into one DataFrame."""
    averaged_data = []
    exercises = ["flex", "abd", "rot"]

    for ejercicio in exercises:
        dfs = [m["data"] for m in mot_data if m["ejercicio"] == ejercicio]
        if not dfs:
            continue
        min_len = min(len(df) for df in dfs)
        dfs_trimmed = [df.iloc[:min_len].reset_index(drop=True) for df in dfs]
        df_avg = pd.concat(dfs_trimmed).groupby(
            level=0).mean(numeric_only=True)
        averaged_data.append({
            "ejercicio": ejercicio,
            "set": 1,
            "data": df_avg
        })
    return averaged_data


def plot_sessions_radar_overlay(prueba_ids, hombro="ambos", debug=False):
    """
    Retrieve multiple sessions, average their sets,
    and overlay radar plots for each hombro.
    """
    all_sessions_data = []

    for idx, pid in enumerate(prueba_ids, start=1):
        mot_data = extract_mot_files_from_db(pid)
        if not mot_data:
            print(f"⚠️ No .mot data for prueba_contador_id={pid}")
            continue
        averaged = average_sets_for_session(mot_data)
        for entry in averaged:
            entry["session"] = f"Session {idx}"
        all_sessions_data.extend(averaged)

    if not all_sessions_data:
        return {}

    plotter = RadarPlotter(all_sessions_data, hombro=hombro, debug=debug)
    return plotter.plot()  # Returns {key: BytesIO}


# # -*- coding: utf-8 -*-
# """
# Created on Tue Jul  8 21:52:00 2025

# @author: Scott
# """

# # reports/plotters/radar_plotter.py

# from .base_plotter import BasePlotter
# from .radar import _plot_radar_set
# from ..data_loader import extract_mot_files_from_db
# import pandas as pd


# class RadarPlotter(BasePlotter):
#     key_prefix = "radar_plot"

#     def plot_single(self, hombro):
#         return _plot_radar_set(
#             self.mot_data,
#             hombro.upper(),
#             debug=self.debug,
#             summary=self.summary_data  # Optional for future use
#         )


# def average_sets_for_session(mot_data):
#     """Average the 3 sets for each exercise type into one DataFrame."""
#     averaged_data = []
#     exercises = ["flex", "abd", "rot"]

#     for ejercicio in exercises:
#         dfs = [m["data"] for m in mot_data if m["ejercicio"] == ejercicio]
#         if not dfs:
#             continue
#         min_len = min(len(df) for df in dfs)
#         dfs_trimmed = [df.iloc[:min_len].reset_index(drop=True) for df in dfs]
#         df_avg = pd.concat(dfs_trimmed).groupby(
#             level=0).mean(numeric_only=True)
#         averaged_data.append({
#             "ejercicio": ejercicio,
#             "set": 1,
#             "data": df_avg
#         })
#     return averaged_data


# def plot_sessions_radar_overlay(prueba_ids, hombro="ambos", debug=False):
#     """
#     Retrieve multiple sessions, average their sets,
#     and overlay radar plots for each hombro.
#     """
#     all_sessions_data = []

#     for idx, pid in enumerate(prueba_ids, start=1):
#         mot_data = extract_mot_files_from_db(pid)
#         if not mot_data:
#             print(f"⚠️ No .mot data for prueba_contador_id={pid}")
#             continue
#         averaged = average_sets_for_session(mot_data)
#         for entry in averaged:
#             entry["session"] = f"Session {idx}"
#         all_sessions_data.extend(averaged)

#     if not all_sessions_data:
#         return {}

#     plotter = RadarPlotter(all_sessions_data, hombro=hombro, debug=debug)
#     return plotter.plot()  # Returns {key: BytesIO}
