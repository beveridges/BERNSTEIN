# -*- coding: utf-8 -*-
"""
Created on Tue Jul  8 21:31:10 2025

@author: Scott
"""
# reports/plotters/zone_configs.py

ZONE_CONFIGS = {
    "flexion_extension": {
        "title": "Rango Articular - Flexión/Extensión",
        "zones": [
            (0, 45, 'whitesmoke', 'Neutro (0–45°)'),
            (45, 90, 'yellow', 'Medio (46–90°)'),
            (90, 180, 'orange', 'Extremo (>90°)')
        ]
    },
    "abduccion_aduccion": {
        "title": "Rango Articular - Abducción/Aducción",
        "zones": [
            (0, 45, 'whitesmoke', 'Aducción (<45°)'),
            (45, 90, 'yellow', 'Abducción (46–90°)'),
            (90, 180, 'orange', 'Abducción Extrema (>90°)')
        ]
    },
    "rotacion_interna_externa": {
        "title": "Rango Articular - Rotación Interna/Externa",
        "zones": [
            (0, 15, 'whitesmoke', 'Rot. Interna'),
            (13, 30, 'yellow', 'Rot. Externa'),
            (30, 90, 'orange', 'Rot. Extrema (>30°)')
        ]
    }
}
