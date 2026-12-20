# نشر LAMRABTI-LANG على GitHub

الاسم المقترح والثابت للمستودع: `LAMRABTI-LANG`، واسم اللغة: `LAM-E`.

## النشر من Termux باستخدام GitHub CLI

1. نزّل ملف ZIP الخاص بالمشروع وفكّه.
2. افتح Termux وانتقل إلى مجلد `LAMRABTI-LANG`.
3. تأكد من تسجيل الدخول:

```bash
gh auth status
```

4. شغّل سكربت النشر المرفق:

```bash
bash publish-termux.sh
```

سيُنشئ السكربت المستودع العام `lamrabti-3/LAMRABTI-LANG` عند عدم وجوده، أو يحاول الدفع إلى المستودع الموجود إذا كان فارغاً. إذا كان المستودع يحتوي على تاريخ/ملفات سابقة، يتوقف السكربت بدلاً من الكتابة فوقها.

## النشر اليدوي

أنشئ مستودعاً عاماً فارغاً في GitHub بالاسم `LAMRABTI-LANG`، ولا تضف README أو License أو `.gitignore` من واجهة GitHub لأن هذه الملفات موجودة محلياً. ثم من داخل مجلد المشروع:

```bash
git init -b main
git add .
git commit -m "Initial public release: LAMRABTI-LANG 0.8.1"
git remote add origin https://github.com/lamrabti-3/LAMRABTI-LANG.git
git push -u origin main
```

لا تستخدم `git push --force` على مستودع يحتوي على ملفات أو commits لا توجد في النسخة المحلية. ادمج المحتوى أولاً أو احتفظ بالمستودع القائم.

## بعد النشر

تحقق من صفحة GitHub، ثم أضف وصف المستودع:

`LAMRABTI-LANG — Arabic-first engineering and scientific programming language LAM-E.`

أبقِ المستودع عاماً إذا كان هدفك مشاركة المصدر والتجارب. لا ترفع ملفات شخصية أو رموز وصول أو كلمات مرور.
