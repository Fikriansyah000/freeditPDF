import os
import sys

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, relative_path)

def truncate_path(path, max_len=30):
    if not path:
        return ""
    basename = os.path.basename(path)
    if len(path) <= max_len:
        return path
    if len(basename) >= max_len - 5:
        return "..." + basename[-(max_len-3):]
    remain = max_len - len(basename) - 5
    return path[:remain] + ".../" + basename

def format_file_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
