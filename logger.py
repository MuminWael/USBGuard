"""
logger.py — سجل الأحداث البسيط للأداة.
يسجل: إدخال فلاشة، نجاح/فشل كلمة المرور، إخراج القرص، أخطاء الإخراج.
"""

from __future__ import annotations

import datetime
import os
import sys

LOG_FILE_NAME = "usb_monitor.log"


def log_path() -> str:
    """مسار ملف السجل: بجوار ملف الـ exe بعد التجميد، أو بجوار السكريبت في التطوير."""
    if getattr(sys, "frozen", False):
        return os.path.join(os.path.dirname(sys.executable), LOG_FILE_NAME)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), LOG_FILE_NAME)


def log(message: str, path: str | None = None) -> None:
    """كتابة سطر في السجل مع طابع زمني، وطباعته أيضًا على المخرج القياسي."""
    path = path or log_path()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {message}\n"
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass
    print(line, end="")
