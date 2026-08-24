import json
import os
from resources import data_path

DEFAULTS = {
    'skin': 'wood.png',
    'mode': 'A',  # 'A' or 'B'
    'reset_period': 'none',  # 'none', 'daily', 'weekly', 'monthly'
    'sound_on': True,
    'scale': 1.0,  # 木鱼大小缩放比例（0.5~2.0，1.0=标准）
    'window_x': None,
    'window_y': None,
}


class Settings:
    def __init__(self):
        self.path = data_path('settings.json')
        self._data = {}
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        for k, v in DEFAULTS.items():
            if k not in self._data:
                self._data[k] = v

    def save(self):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key):
        return self._data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self._data[key] = value
        self.save()
