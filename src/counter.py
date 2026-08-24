import json
import os
from datetime import datetime
from resources import data_path


class Counter:
    def __init__(self):
        self.path = data_path('data.json')
        self.count = 0
        self.last_reset = None
        self.history = []
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.count = data.get('count', 0)
                self.last_reset = data.get('last_reset')
                self.history = data.get('history', [])
            except Exception:
                pass

    def save(self):
        # 原子写：先写临时文件，再整文件替换，避免写一半断电/崩溃把 data.json 写坏
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({
                'count': self.count,
                'last_reset': self.last_reset,
                'history': self.history,
            }, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def add(self, n=1):
        # 只改内存计数，不立即写盘！由主窗口延迟保存（避免连点卡顿）
        self.count += n

    def reset(self, record_history=True):
        if record_history and self.count > 0:
            self.history.append({
                'time': datetime.now().isoformat(),
                'amount': self.count,
            })
            self.history = self.history[-100:]
        self.count = 0
        self.last_reset = datetime.now().isoformat()
        self.save()

    def total_merit(self):
        return self.count
