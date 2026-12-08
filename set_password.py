"""
set_password.py — سكريبت مساعد لتعيين أو تغيير كلمة مرور أداة تأمين USB.
يُخزّن الهش مع Salt في config.json وليس النص الصريح لكلمة المرور أبدًا.
"""

from __future__ import annotations

import getpass
import sys

import config


def main() -> int:
    password = getpass.getpass("أدخل كلمة مرور الأداة الجديدة: ")
    if not password:
        print("كلمة المرور لا يمكن أن تكون فارغة.")
        return 1
    confirm = getpass.getpass("أعد إدخال كلمة المرور للتأكيد: ")
    if password != confirm:
        print("كلمتا المرور غير متطابقتين. تم الإلغاء.")
        return 1

    cfg = config.default_config(password)
    config.save_config(cfg)
    print(f"تم حفظ الإعدادات بنجاح في: {config.config_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
