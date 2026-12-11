"""
config.py — إدارة إعدادات أداة تأمين أقراص USB.
يقرأ ويكتب ملف config.json حيث يُخزّن هش كلمة المرور مع Salt وليس النص الصريح.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sys
from typing import Any, Dict

CONFIG_FILE_NAME = "config.json"
DEFAULT_ITERATIONS = 100_000
DEFAULT_COUNTDOWN_SECONDS = 10
DEFAULT_POLL_INTERVAL_SECONDS = 2


def config_path() -> str:
    """
    المسار الفعلي لملف الإعدادات:
    - بعد تجميد الكود إلى exe: neben (بجوار) ملف الـ exe.
    - في مرحلة التطوير: بجانب هذا السكريبت.
    """
    if getattr(sys, "frozen", False):
        return os.path.join(os.path.dirname(sys.executable), CONFIG_FILE_NAME)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), CONFIG_FILE_NAME)


def bundled_config_path() -> str | None:
    """
    مسار config.json المضمّن داخل ملف exe أحادي الملف (PyInstaller onefile).
    يُستخدم للقراءة فقط؛ أي تعديل يُكتب في المسار الخارجي بجوار exe.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, CONFIG_FILE_NAME)
    return None


def derive_hash(password: str, salt: str, iterations: int = DEFAULT_ITERATIONS) -> str:
    """تُDerive مفتاح تشفيري من كلمة المرور باستخدام PBKDF2-SHA256."""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    ).hex()


def make_password_entry(password: str, salt: str | None = None,
                        iterations: int = DEFAULT_ITERATIONS) -> Dict[str, Any]:
    """تُنشئ دفتر دخول كلمة المرور (هش + Salt + عدد التكرارات) للتخزين."""
    if salt is None:
        salt = secrets.token_hex(16)
    return {
        "salt": salt,
        "hash": derive_hash(password, salt, iterations),
        "iterations": iterations,
    }


def verify_password(password: str, entry: Dict[str, Any]) -> bool:
    """تتحقق من كلمة مرور ضد الهش المخزن، باستخدام مقارنة ثابتة الوقت لتجنب هجمات التوقيت."""
    expected = derive_hash(
        password, entry["salt"], entry.get("iterations", DEFAULT_ITERATIONS)
    )
    return hashlib.compare_digest(expected, entry["hash"])


def default_config(password: str) -> Dict[str, Any]:
    """تُنشئ تكوينًا افتراضيًا لكلمة مرور جديدة."""
    return {
        "password": make_password_entry(password),
        "countdown_seconds": DEFAULT_COUNTDOWN_SECONDS,
        "poll_interval_seconds": DEFAULT_POLL_INTERVAL_SECONDS,
    }


def load_config(path: str | None = None) -> Dict[str, Any] | None:
    """
    تحميل الإعدادات من ملف JSON.
    أولوية البحث: المسار الممرر/الخارجي (بجوار exe)، ثم الملف المضمّن داخل exe (للبناء أحادي الملف).
    تُعيد None إذا لم يوجد الملف في أي مكان.
    """
    candidates: list[str] = []
    if path:
        candidates.append(path)
    else:
        candidates.append(config_path())
    bundled = bundled_config_path()
    if bundled:
        candidates.append(bundled)
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            with open(candidate, "r", encoding="utf-8") as fh:
                return json.load(fh)
    return None


def save_config(config: Dict[str, Any], path: str | None = None) -> None:
    """حفظ الإعدادات في ملف JSON."""
    path = path or config_path()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, ensure_ascii=False, indent=2)
