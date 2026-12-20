# إضافة ملفات العرض إلى مشروعك من Termux

هذا الملحق يحدّث صفحات GitHub والوثائق والصورة فقط. لا يستبدل المفسّر أو محرك الرسم أو أمثلة اللغة.

1. نزّل `LAMRABTI-LANG-GITHUB-PRESENTATION-KIT.zip` إلى مجلد Downloads.
2. افتح Termux وانتقل إلى مجلد المشروع الحالي. غيّر المسار إذا كان اسم مجلدك مختلفاً:

```bash
cd ~/LAMRABTI-LANG-v0.8.1-LAN
```

3. فك الملحق فوق جذر المشروع:

```bash
pkg install unzip git -y
unzip -o ~/storage/downloads/LAMRABTI-LANG-GITHUB-PRESENTATION-KIT.zip -d .
```

4. راجع الملفات التي تغيرت قبل الرفع:

```bash
git status --short
```

5. أضف ملفات العرض فقط، ثم أنشئ commit:

```bash
git add README.md README_AR.md README_EN.md CONTRIBUTING.md SECURITY.md docs .github assets
git commit -m "Add bilingual GitHub presentation for LAM-E"
```

6. ارفع التحديث إلى GitHub:

```bash
git push
```

إذا لم يكن المشروع مربوطاً بمستودع GitHub بعد، نفّذ إعداد remote والنشر أولاً. لا تستخدم `git push --force` لمجرد حل تعارض.

بعد الرفع، ارفع `assets/LAM-E-GITHUB-SOCIAL-PREVIEW.png` من صفحة المستودع عبر **Settings → Social preview → Edit**، وفعّل Discussions من **Settings → General → Features** إذا أردت استقبال الأسئلة هناك.
