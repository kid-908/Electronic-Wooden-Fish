import sys
import os


def base_dir():
    """程序运行根目录（exe 旁或项目目录）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _meipass_path(subpath):
    """打包后的内部资源路径回退"""
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, subpath)
    return None


def skin_dir():
    d = os.path.join(base_dir(), 'skins')
    if os.path.isdir(d):
        return d
    fallback = _meipass_path('skins')
    if fallback and os.path.isdir(fallback):
        return fallback
    return d


def data_dir():
    d = os.path.join(base_dir(), 'data')
    os.makedirs(d, exist_ok=True)
    return d


def data_path(filename):
    return os.path.join(data_dir(), filename)


def asset_path(filename):
    d = os.path.join(base_dir(), 'assets', filename)
    if os.path.exists(d):
        return d
    fallback = _meipass_path(os.path.join('assets', filename))
    if fallback and os.path.exists(fallback):
        return fallback
    return d


def skin_list():
    d = skin_dir()
    if not os.path.isdir(d):
        return []
    return sorted([f for f in os.listdir(d) if f.lower().endswith('.png')])
