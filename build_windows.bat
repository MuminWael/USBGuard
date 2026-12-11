@echo off
REM =========================================================================
REM build_windows.bat — سكريبت بناء ملف USBGuard.exe على ويندوز
REM يشغل هذا الملف على Windows 10/11 فقط (ليس على Linux).
REM =========================================================================

setlocal enabledelayedexpansion

echo [1/6] التحقق من وجود Python...
where python >nul 2>&1
if errorlevel 1 (
    echo خطأ: لم يُعثر على Python في PATH. يُرجى تثبيت Python 3.9+ من https://python.org وإعادة التشغيل.
    pause
    exit /b 1
)
echo تم العثور على Python.
python --version

echo [2/6] إنشاء بيئة افتراضية (venw)...
if not exist ".venv" (
    python -m venv .venv
    if errorlevel 1 (
        echo خطأ: فشل إنشاء البيئة الافتراضية.
        pause
        exit /b 1
    )
)
echo تم إنشاء البيئة الافتراضية.

echo [3/6] تثبيت التبعيات من requirements.txt...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo خطأ: فشل تفعيل البيئة الافتراضية.
    pause
    exit /b 1
)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo خطأ: فشل تثبيت التبعيات.
    pause
    exit /b 1
)
echo تم تثبيت التبعيات.

echo [4/6] تثبيت PyInstaller...
python -m pip install pyinstaller
if errorlevel 1 (
    echo خطأ: فشل تثبيت PyInstaller.
    pause
    exit /b 1
)
echo تم تثبيت PyInstaller.

echo [5/6] بناء ملف USBGuard.exe (الأداة الرئيسية) باستخدام PyInstaller...
REM --onefile: ملف 실행 واحد. --noconsole: بدون نافذة موجه أوامر.
REM --add-data: يضيف config.json داخل exe (الفاصل ; على ويندوز).
REM --hidden-import: يضمن ألا ينسى PyInstaller وحدات pywin32/wmi/tkinter.
python -m PyInstaller ^
    --onefile ^
    --noconsole ^
    --name USBGuard ^
    --add-data "config.json;." ^
    --hidden-import tkinter ^
    --hidden-import win32timezone ^
    --hidden-import wmi ^
    --hidden-import pywintypes ^
    --manifest USBGuard.manifest ^
    main.py
if errorlevel 1 (
    echo خطأ: فشل بناء ملف الـ exe الرئيسي.
    pause
    exit /b 1
)
echo تم بناء ملف الـ exe الرئيسي بنجاح.

echo [5b/6] بناء ملف USBGuardSetPassword.exe (أداة تعيين كلمة المرور)...
REM هذه الأداة نافذة موجه أوامر (بدون --noconsole) لأن getpass يحتاج إلى مدخل من المستخدم.
python -m PyInstaller ^
    --onefile ^
    --name USBGuardSetPassword ^
    set_password.py
if errorlevel 1 (
    echo خطأ: فشل بناء أداة تعيين كلمة المرور.
    pause
    exit /b 1
)
echo تم بناء أداة تعيين كلمة المرور بنجاح.

echo [6/6] التحقق من وجود المخرجات...
if exist "dist\USBGuard.exe" (
    echo تم إنشاء الملف: dist\USBGuard.exe
) else (
    echo تحذير: لم يُعثر على dist\USBGuard.exe بعد البناء.
)
if exist "dist\USBGuardSetPassword.exe" (
    echo تم إنشاء الملف: dist\USBGuardSetPassword.exe
) else (
    echo تحذير: لم يُعثر على dist\USBGuardSetPassword.exe بعد البناء.
)

echo.
echo =========================================================================
echo اكتمل البناء. الملف النهائي في: %CD%\dist\USBGuard.exe
echo ملاحظة: احتفظ بملف config.json في نفس مجلد ملف exe (أو شغّل set_password.py أول مرة).
echo =========================================================================
pause
