# -*- coding: utf-8 -*-
"""
Created on Tue Jun 10 13:00:35 2025

@author: Scott
"""

# helpers/path_utils.py

import os

# Always resolve from where main.py resides
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
while not os.path.exists(os.path.join(BASE_DIR, 'main.py')):
    BASE_DIR = os.path.dirname(BASE_DIR)


def base_path(*parts):
    return os.path.join(BASE_DIR, *parts)


def resource_path(*parts):
    return os.path.join(BASE_DIR, 'resources', *parts)
