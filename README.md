# مفاتيحي | Mafateeh

تطبيق ويندوز خفيف لإسناد اختصارات لوحة المفاتيح إلى التطبيقات والملفات، مع واجهة متعددة اللغات ووضعين فاتح وداكن.

## المزايا

- إضافة تطبيق أو ملف وربطه بتركيبة مفاتيح.
- دعم العربية والإنجليزية والفرنسية والإسبانية والروسية والصينية.
- واجهة فاتحة أو داكنة.
- دعم اختصارات عامة عبر واجهات Windows.

## التشغيل من المصدر

يتطلب Windows وPython 3.10 أو أحدث.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py mafateeh.py
```

أو شغّل `run.bat`.

## بناء ملف EXE

شغّل `build.bat`. سيُنشأ الملف `dist/Mafateeh.exe` باستخدام PyInstaller بنمط الملف الواحد.

## الاعتمادات

- PySide6-Essentials
- pywin32 (على Windows)
- PyInstaller (للبناء فقط)

تُثبّت الاعتمادات من `requirements.txt`، ويُثبّت PyInstaller تلقائياً بواسطة `build.bat`.

## الترخيص

هذا المشروع مرخّص بموجب GNU GPL الإصدار 3 فقط (GPL-3.0-only). راجع ملف `LICENSE`.

## English

Mafateeh is a lightweight Windows app for assigning keyboard shortcuts to applications and files. It includes Arabic, English, French, Spanish, Russian, and Chinese UI, plus light and dark themes.

Requirements: Windows and Python 3.10+. Install dependencies with `py -m pip install -r requirements.txt`, then run `py mafateeh.py` or `run.bat`. Build a single-file executable by running `build.bat`; the result is `dist/Mafateeh.exe`.

Licensed under GNU GPL v3 only. See `LICENSE`.
