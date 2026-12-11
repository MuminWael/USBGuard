"""
monitor.py — مراقبة محركات الأقراص(logical drives) للكشف عن إدخال أقراص USB.
تستخدم مكتبة WMI إن كانت متوفّرة (عبر pywin32)، وتعود إلى واجهة Windows API
 GetDriveTypeW من خلال ctypes إن لم تكن المكتبات الخارجية متوفّرة.
"""

from __future__ import annotations

import ctypes
import os
import string
from typing import Set, Tuple

try:
    import wmi  # type: ignore
    _HAS_WMI = True
except Exception:  # pragma: no cover - تعتمد على توافر pywin32/wmi على الجهاز
    _HAS_WMI = False

DRIVE_REMOVABLE = 2   # أقراص قابلة للإزالة (فلاشات، وأقراص صلبة خارجية تُرى كمتحركة)
DRIVE_FIXED = 3       # أقراص ثابتة (بعض الأقراص الصلبة الخارجية تُرى كثابتة)
EXCLUDE_LETTERS = {"C"}  # لا نراقب محرك نظام الويندوز نفسه


def _drives_via_ctypes() -> list[Tuple[str, int]]:
    """قائمة المحركات المتصلة باستخدام GetDriveTypeW من kernel32 (لا تحتاج مكتبات خارجية)."""
    drives: list[Tuple[str, int]] = []
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        if os.path.exists(root):
            drive_type = ctypes.windll.kernel32.GetDriveTypeW(root)
            drives.append((letter, drive_type))
    return drives


def _drives_via_wmi() -> list[Tuple[str, int]]:
    """قائمة المحركات المتصلة عبر WMI Win32_LogicalDisk."""
    drives: list[Tuple[str, int]] = []
    for disk in wmi.WMI().Win32_LogicalDisk():  # type: ignore[attr-defined]
        device_id = disk.DeviceID or ""
        letter = device_id[0].upper() if device_id else ""
        if letter:
            drives.append((letter, int(disk.DriveType)))
    return drives


def get_drives(drive_types=(DRIVE_REMOVABLE, DRIVE_FIXED),
               exclude: Set[str] = EXCLUDE_LETTERS) -> Set[str]:
    """
    تُعيد مجموعة حروف المحركات المتصلة حالياً من الأنواع المطلوبة (مُستبعدة أحرف الاستثناء).
    مثالysty: get_drives() يُعطي أحرف所有連なる محركات التخزين USB الجديدة.
    """
    if _HAS_WMI:
        try:
            raw = _drives_via_wmi()
        except Exception:
            raw = _drives_via_ctypes()
    else:
        raw = _drives_via_ctypes()

    return {
        letter.upper()
        for letter, dtype in raw
        if dtype in drive_types and letter.upper() not in exclude
    }
