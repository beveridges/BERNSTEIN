# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 21:47:45 2025

@author: Scott
"""

# preferences.py
import configparser
import os

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".motus_prefs.ini")


class Preferences:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if os.path.exists(CONFIG_FILE):
            self.config.read(CONFIG_FILE)
        else:
            self.config["General"] = {
                "suppress_warning": "False",
                "suppress_all": "False"
            }

    def get(self, section, key, fallback=None):
        return self.config.get(section, key, fallback=fallback)

    def set(self, section, key, value):
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = str(value)

    def save(self):
        with open(CONFIG_FILE, "w") as configfile:
            self.config.write(configfile)
