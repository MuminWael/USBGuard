"""
gui.py — نافذة كلمة المرور المنبثقة (Tkinter).
الخاصيات:
  - دائمًا في المقدمة (topmost) حتى لا يخفيها المستخدم بسهولة.
  - حقل إدخال يخفي الأحرف (show="*")، زر تأكيد، عداد تنازلي.
  - نافذة modale (grab_set) تُمنع التفاعل مع النافذة الأم حتى يُحسم الأمر.
  - تُدار حماية تكرار النوافذ من main.py (تُعرض نافذة واحدة لكل محرك في كل مرة).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional


class PasswordDialog:
    """نافذة modale تطلب كلمة مرور الأداة قبل السماح بالوصول إلى القرص المكتشف."""

    def __init__(
        self,
        parent: tk.Tk,
        drive_letter: str,
        countdown_seconds: int,
        verify_password: Callable[[str], bool],
    ) -> None:
        self.top = tk.Toplevel(parent)
        self.top.title("تأمين USB — كلمة مرور")
        self.top.attributes("-topmost", True)  # دائمًا في المقدمة
        self.top.resizable(False, False)

        self.drive_letter = drive_letter
        self.countdown = countdown_seconds
        self.verify_password = verify_password
        self.result: Optional[str] = None  # "allow" عند النجاح، "eject" عند الفشل/انتهاء الوقت/الإلغاء
        self._after_id: Optional[str] = None

        self._build_ui()
        self.top.protocol("WM_DELETE_WINDOW", self._on_cancel)  # إغلاق النافذة بالـ X يُحسب فشلًا
        self.top.grab_set()
        self.top.focus_force()
        self.entry.focus_set()
        self._tick()
        self.top.wait_window(self.top)  # إ نافذة modale تُعطل الحلقة الرئيسية حتى تُغلق

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.top, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text=(
                f"تم اكتشاف قرص USB ({self.drive_letter}:)\n"
                "أدخل كلمة مرور الأداة للسماح بالوصول إليه:"
            ),
            justify="center",
        ).pack(pady=(0, 10))

        self.entry = ttk.Entry(frame, show="*", width=30)
        self.entry.pack(pady=5)
        self.entry.bind("<Return>", lambda _e: self._check())

        ttk.Button(frame, text="تأكيد", command=self._check).pack(pady=5)

        self.timer_label = ttk.Label(frame, text="", foreground="#c0392b")
        self.timer_label.pack(pady=(12, 0))

        self.error_label = ttk.Label(frame, text="", foreground="#c0392b")
        self.error_label.pack()

    def _tick(self) -> None:
        """تنفيذ العداد التنازلي؛ عند الوصول للصفر يُنهي العملية كفشل (إخراج القرص)."""
        if self.countdown <= 0:
            self.timer_label.config(text="انتهى الوقت — جاري إخراج القرص", foreground="#c0392b")
            self._finish("eject")
            return
        self.timer_label.config(text=f"الوقت المتبقي: {self.countdown} ثانية")
        self.countdown -= 1
        self._after_id = self.top.after(1000, self._tick)

    def _check(self) -> None:
        """التحقق من كلمة المرور المُدخلة؛ عند الصواب يُنهي بنجاح، وإلا يُنهي كفشل."""
        password = self.entry.get()
        if self.verify_password(password):
            self._finish("allow")
        else:
            self.error_label.config(text="كلمة مرور غير صحيحة — سيتم إخراج القرص")
            self._finish("eject")

    def _on_cancel(self) -> None:
        self._finish("eject")

    def _finish(self, result: str) -> None:
        self._cancel_after()
        self.result = result
        try:
            self.top.grab_release()
        except tk.TclError:
            pass
        self.top.destroy()

    def _cancel_after(self) -> None:
        if self._after_id is not None:
            self.top.after_cancel(self._after_id)
            self._after_id = None
