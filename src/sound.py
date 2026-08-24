import math
import wave
import struct
import os
import threading
import queue
from resources import data_dir

_muyu_wav_path = None

# 高频播放主力：QSoundEffect 轮播池（4 个实例轮流放，最多同时 4 声重叠，互不掐断）
_sfx_pool = None
_sfx_index = 0

# 备用方案：winsound 后台队列（QSoundEffect 不可用时自动降级用）
_play_queue = queue.Queue(maxsize=32)
_worker = None


def generate_muyu_wav(path):
    """合成木鱼声：双频正弦 + 快速衰减（短促清脆的"笃"声）"""
    duration = 0.08
    sample_rate = 44100
    freq1 = 1000
    freq2 = 2000
    amplitude = 32767 * 0.6

    num_samples = int(sample_rate * duration)
    with wave.open(path, 'w') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sample_rate)
        for i in range(num_samples):
            t = i / sample_rate
            decay = math.exp(-50 * t)
            sample = (math.sin(2 * math.pi * freq1 * t) +
                      0.5 * math.sin(2 * math.pi * freq2 * t)) * amplitude * decay
            sample = max(-32768, min(32767, int(sample)))
            f.writeframes(struct.pack('<h', sample))


def get_muyu_wav_path():
    global _muyu_wav_path
    if _muyu_wav_path and os.path.exists(_muyu_wav_path):
        return _muyu_wav_path
    path = os.path.join(data_dir(), 'muyu.wav')
    # 旧版是 0.15 秒的旧声音，大小对不上就删掉重新生成新版
    expected = 44 + int(44100 * 0.08) * 2
    if os.path.exists(path) and os.path.getsize(path) != expected:
        try:
            os.remove(path)
        except OSError:
            pass
    if not os.path.exists(path):
        generate_muyu_wav(path)
    _muyu_wav_path = path
    return path


def _ensure_sfx():
    """初始化 QSoundEffect 轮播池；初始化失败返回空列表（触发备用方案）"""
    global _sfx_pool
    if _sfx_pool is not None:
        return _sfx_pool
    try:
        from PyQt5.QtWidgets import QApplication
        if QApplication.instance() is None:
            _sfx_pool = []
            return _sfx_pool
        from PyQt5.QtMultimedia import QSoundEffect
        from PyQt5.QtCore import QUrl
        path = get_muyu_wav_path().replace('\\', '/')
        pool = []
        for _ in range(4):
            e = QSoundEffect()
            e.setSource(QUrl.fromLocalFile(path))
            e.setVolume(1.0)
            pool.append(e)
        _sfx_pool = pool
    except Exception:
        _sfx_pool = []
    return _sfx_pool


def play_sound():
    pool = _ensure_sfx()
    if pool:
        global _sfx_index
        e = pool[_sfx_index % len(pool)]
        _sfx_index += 1
        e.play()
        return
    _fallback_play()


def _fallback_play():
    """备用：winsound 后台线程一个接一个完整播放（不掐断，但高频会稍慢）"""
    global _worker
    if _worker is None or not _worker.is_alive():
        _worker = threading.Thread(target=_worker_loop, daemon=True)
        _worker.start()
    try:
        _play_queue.put_nowait(get_muyu_wav_path())
    except queue.Full:
        pass


def _worker_loop():
    while True:
        path = _play_queue.get()
        try:
            import winsound
            winsound.PlaySound(path,
                               winsound.SND_FILENAME | winsound.SND_NODEFAULT)
        except Exception:
            pass
        finally:
            _play_queue.task_done()
