"""Collect GUI data without workstation metadata in either Windows build."""
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("customtkinter", excludes=["**/.DS_Store"])
