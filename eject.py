"""
eject.py — إخراج قرص USB بشكل آمن باستخدام Windows API (ctypes).
الطريقة الأساسية: CreateFileW → DeviceIoControl بثلاثة أوامر:
  FSCTL_LOCK_VOLUME (قفل الوحدة) → FSCTL_DISMOUNT_VOLUME (فك التركيب) → IOCTL_STORAGE_EJECT_MEDIA (إخراج الوسيلة).
الاسترجاع (fallback): PowerShell (Dismount-Volume) ثم mountvol /D — أقل موثوقية من الطريقة الأساسية.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wtypes
import subprocess
from typing import Callable, Tuple

kernel32 = ctypes.windll.kernel32

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
OPEN_EXISTING = 3
INVALID_HANDLE_VALUE = wtypes.HANDLE(-1).value

IOCTL_STORAGE_EJECT_MEDIA = 0x2D01C0
FSCTL_LOCK_VOLUME = 0x00090018
FSCTL_DISMOUNT_VOLUME = 0x00090020


def _open_volume(drive_letter: str) -> int:
    """فتح مقبض الوصول لوحدة التخزين بالشكل \\\\.\\X:."""
    path = f"\\\\.\\{drive_letter.upper()}:"
    return kernel32.CreateFileW(
        path,
        GENERIC_READ | GENERIC_WRITE,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        None,
        OPEN_EXISTING,
        0,
        None,
    )


def _device_io_control(handle: int, control_code: int) -> bool:
    """إرسال أمر تحكم إلى وحدة التخزين عبر DeviceIoControl."""
    buffer = ctypes.create_string_buffer(1024)
    returned = wtypes.DWORD()
    return bool(kernel32.DeviceIoControl(
        handle, control_code, None, 0,
        buffer, ctypes.sizeof(buffer),
        ctypes.byref(returned), None,
    ))


def eject_ctypes(drive_letter: str) -> Tuple[bool, str]:
    """محاولة إخراج القرص مباشرة عبر DeviceIoControl دون أوامر Shell."""
    handle = _open_volume(drive_letter)
    if handle == INVALID_HANDLE_VALUE:
        return False, (
            f"تعذر فتح مقبض وحدة التخزين {drive_letter}: (رمز الخطأ {ctypes.GetLastError()})"
        )
    try:
        for code in (FSCTL_LOCK_VOLUME, FSCTL_DISMOUNT_VOLUME, IOCTL_STORAGE_EJECT_MEDIA):
            if not _device_io_control(handle, code):
                return False, (
                    f"فشل أمر التحكم {code:#x} (رمز الخطأ {ctypes.GetLastError()})"
                )
        return True, "تم الإخراج عبر DeviceIoControl (IOCTL_STORAGE_EJECT_MEDIA)"
    finally:
        kernel32.CloseHandle(handle)


def eject_powershell(drive_letter: str) -> Tuple[bool, str]:
    """الاسترجاع: استخدام PowerShell لفك تركيب وحدة التخزين (أقل موثوقية)."""
    try:
        ps_command = (
            f"Get-Volume -DriveLetter '{drive_letter.upper()}' | Dismount-Volume -Force"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_command],
            capture_output=True, text=True, timeout=20,
        )
        if result.returncode == 0:
            return True, "تم فك التركيب عبر PowerShell (Dismount-Volume)"
        result2 = subprocess.run(
            ["mountvol", f"{drive_letter.upper()}:", "/D"],
            capture_output=True, text=True, timeout=20,
        )
        if result2.returncode == 0:
            return True, "تم إزالة نقطة التثبيت عبر mountvol /D"
        return False, (result.stderr or result2.stderr or "فشل غير معلوم").strip()
    except Exception as exc:  # pragma: no cover - تعتمد على بيئة المضيف
        return False, f"استثناء في الاسترجاع: {exc}"


def eject(drive_letter: str, log_fn: Callable[[str], None] = print) -> bool:
    """
    تُحاول إخراج القرص بالطريقة الأساسية (ctypes) ثم الاسترجاع (PowerShell/mountvol)،
    وتُُسجل النتيجة من خلال الدالة المُمررة (log_fn).
    تُعيد True إذا نجح أي من الأسلوبين، وإلا False.
    """
    ok, message = eject_ctypes(drive_letter)
    if ok:
        log_fn(f"[EJECT] {drive_letter}: تم بنجاح — {message}")
        return True
    log_fn(f"[EJECT] {drive_letter}: الطريقة الأساسية فشلت — {message}. وجاري تجربة الاسترجاع...")
    ok2, message2 = eject_powershell(drive_letter)
    log_fn(f"[EJECT] {drive_letter}: نتيجة الاسترجاع — {'تم' if ok2 else 'فشل'}: {message2}")
    return ok2
