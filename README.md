# כתב ברור | HebrewInk
תוכנה לזיהוי כתב יד בעברית ב-Windows 10/11 ‏(64 ביט).

## הורדה – גרסת ניסיון 0.1

- [הורדת קובץ ההפעלה EXE](https://github.com/i0534160689-png/HebrewInk/raw/refs/heads/main/downloads/HebrewInk-Setup.exe)
- [הורדת חבילת ZIP הכוללת קוד מקור והוראות](https://github.com/i0534160689-png/HebrewInk/raw/refs/heads/main/downloads/HebrewInk-Windows.zip)
- [הוראות מפורטות בעברית](source/payload/README-HE.txt)
- [תוצאות הבדיקות](TESTS.txt)

## שימוש
1. הורידו והפעילו את קובץ ה-EXE. ההכנה הראשונה מחייבת אינטרנט להורדת סביבת Python פרטית, הספריות והמודלים; אין צורך להתקין Python בנפרד.
2. לאחר ההכנה, ניתן לנתק את האינטרנט ולהפעיל שוב את התוכנה.
3. פתחו תמונות, בחרו מנוע זיהוי, תקנו את הפלט וייצאו ל-Word.

הממשק בעברית וכולל את Mishkefet-v1 ואת cyttic/exp35-htr-large, עם מצב השוואה, חלוקת עמוד לשורות עבור עמודים פשוטים וייצוא DOCX מימין לשמאל. ההכנה מורידה כ-1.43GB של קבצי מודל, בנוסף לספריות ההפעלה.

**המפעיל אינו חתום דיגיטלית ולא נוסה בהרצה על Windows בפועל.** שני המודלים נבדקו על Linux עם תמונות טקסט בגופן דמוי כתב יד; לא נמדדה כאן איכות על כתב יד אמיתי. המשקולות אינן כלולות במאגר או בחבילת ההורדה. בשל רישיונות המודלים, השימוש מיועד לשימוש לא מסחרי; פרטים בהוראות.

## בנייה
קוד המקור נמצא בתיקיית `source`. עם Go מותקן, עבור ל-`source` ובנה ל-Windows x64:
```powershell
$env:GOOS="windows"
$env:GOARCH="amd64"
$env:CGO_ENABLED="0"
go build -trimpath -ldflags="-s -w -H windowsgui" -o HebrewInk-Setup.exe main.go
```

## אימות קובצי ההפצה
מופיע ב-[SHA256SUMS.txt](downloads/SHA256SUMS.txt).
