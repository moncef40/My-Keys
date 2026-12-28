# مفاتيحي | Mafateeh

[GPL-3](LICENSE) · [README (English)](README.md) · [README بالعربية](README.ar.md)

تطبيق خفيف لنظام Windows يتيح ربط اختصارات لوحة المفاتيح بالتطبيقات والملفات. يدعم واجهة متعددة اللغات ووضعاً فاتحاً وآخر داكناً.

## المزايا

- ربط اختصار لوحة مفاتيح بتطبيق أو ملف.
- لغات الواجهة: العربية والإنجليزية والفرنسية والإسبانية والروسية والصينية.
- وضع فاتح ووضع داكن.
- اختصارات عامة باستخدام واجهات Windows.

## التشغيل من المصدر

يتطلب Windows وPython 3.10 أو أحدث.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py mafateeh.py
```

يمكنك أيضاً تشغيل `run.bat`.

## بناء ملف EXE

شغّل `build.bat`. سينشئ PyInstaller ملفاً تنفيذياً مستقلاً في `dist/Mafateeh.exe`.

## الاعتمادات

- PySide6-Essentials
- pywin32 (لنظام Windows)
- PyInstaller (للبناء فقط، ويثبّته `build.bat`)

## الترخيص

مرخّص بموجب GNU GPL الإصدار 3 فقط. راجع ملف `LICENSE`.

للتعليمات بالإنجليزية، راجع [README.md](README.md).
