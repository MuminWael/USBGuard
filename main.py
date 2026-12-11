"""
main.py — نقطة دخول أداة مراقبة أقراص USB وتأمينها بكلمة مرور.

تدفق العمل:
  1. تحميل الإعدادات من config.json (هش كلمة المرور، مدة العداد، فاصل المراقبة).
  2. مراقبة المحركات كل Fاصل (Polling) باستخدام WMI (أو ctypes كبديل).
  3. عند اكتشاف محرك جديد: عرض نافذة كلمة المرور (modale، في المقدمة، مع عداد تنازلي).
  4. كلمة المرور صحيحة → السماح بالوصول وتسجيل الحدث.
  5. كلمة مرور خاطئة / انتهاء الوقت / إغلاق النافذة → إخراج القرص فورًا وتسجيل الحدث.
"""

from __future__ import annotations

import sys
import tkinter as tk

import config
import eject
import gui
import logger
import monitor


def main() -> int:
    cfg = config.load_config()
    if cfg is None:
        print("لم يُعثر على ملف الإعدادات config.json. يُرجى تشغيل set_password.py أولاً لتعيين كلمة مرور.")
        return 1

    password_entry = cfg.get("password")
    countdown = int(cfg.get("countdown_seconds", config.DEFAULT_COUNTDOWN_SECONDS))
    poll_interval = float(cfg.get("poll_interval_seconds", config.DEFAULT_POLL_INTERVAL_SECONDS))

    if not password_entry or "hash" not in password_entry:
        print("ملف الإعدادات غير صالح: لا يحتوي على هش كلمة مرور. يُرجى تشغيل set_password.py.")
        return 1

    log = logger.log
    log("بدء تشغيل أداة مراقبة USB")

    root = tk.Tk()
    root.withdraw()  # لا تُعرض نافذة رئيسية؛ فقط نوافذ كلمة المرور المنبثقة

    known_drives: set[str] = set()
    authorized_drives: set[str] = set()  # المحركات التي أُذن لها بالوصول خلال الجلسة الحالية
    seeded = False  #emark: في التشغيل الأول تُسجّل المحركات الحالية دون إرسال تنبيهات

    def verify(password: str) -> bool:
        return config.verify_password(password, password_entry)

    def poll() -> None:
        nonlocal known_drives, seeded
        try:
            current = monitor.get_drives()
        except Exception as exc:  # pragma: no cover - تعتمد على بيئة المضيف
            log(f"خطأ في المراقبة: {exc}")
            current = set()

        if not seeded:
            known_drives = current
            seeded = True
            log(f"تمت تهيئة المراقبة على المحركات الحالية: {sorted(known_drives)}")
        else:
            new_drives = current - known_drives
            known_drives = current
            for drive in sorted(new_drives):
                if drive in authorized_drives:
                    continue
                log(f"تم اكتشاف قرص USB جديد: {drive}:")
                dialog = gui.PasswordDialog(root, drive, countdown, verify)
                if dialog.result == "allow":
                    authorized_drives.add(drive)
                    log(f"تم قبول كلمة المرور للقرص {drive}: — يُسمَح بالوصول إليه")
                else:
                    log(f"فشل مصادقة القرص {drive}: — جاري الإخراج")
                    eject.eject(drive, log)

        root.after(int(poll_interval * 1000), poll)

    root.after(1000, poll)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
