# FORMA — 3D байгууллагын жишиг сайт

Монгол хэлтэй, өөрийн GLB модель болон текстуртай Three.js архитектурын танилцуулга.

## Сангийн төлөв

Одоогоор main салбарт зөвхөн энэ тайлбар бий. Доорх бүтэц, шалгалтын тэмдэглэл нь FORMA загварын тухай. Эндээс татсан хувилбарт сайт, загвар, текстур болон лицензийн файлууд байхгүй тул үзүүлэнг ажиллуулах боломжгүй. Нийтлэхийн өмнө доорх файлуудыг эх сурвалж, лицензтэй нь хамт нэмж шалгана.

## dist хавтсыг нэмсний дараа ажиллуулах

Python 3 суулгасан бол төслийн хавтсанд:

```bash
python -m http.server 8000 --directory dist
```

Нээх: http://localhost:8000

HTML файлыг file:// хэлбэрээр шууд нээхэд JavaScript module болон GLB ачаалал ажиллахгүй байж болно. HTTP server ашиглана уу.

## GitHub руу оруулах

Repository хоосон үед энэ хавтсан дотор:

```bash
git init -b main
git add .
git commit -m "Add FORMA 3D architecture website"
git remote add origin https://github.com/geminiboroo/jishigweb3d.git
git push -u origin main
```

## Хостинг

Static hosting-ийн publish/output directory: `dist`. Build command шаардлагагүй. Vercel, Cloudflare Pages, Netlify болон static HTTP server дээр байрлуулж болно.

## Функц

- Гадна 360° эргэлт, ойртуулах
- Дотор камер, WASD болон touch хөдөлгөөн
- Үүд, амрах өрөө, хоолны хэсэг, дээд давхар, дэнж рүү шилжих
- Өдөр–оройн гэрэл, нягтралын сонголт
- Гар утасны 1.1 MB модель болон өндөр текстуртай 15.2 MB модель
- WebGL ажиллахгүй үед зурагт горим
- Хүсэлтийн текст бэлтгэх, хуулах жишиг маягт

## Файлууд

- `dist/index.html`: UI, Монгол контент
- `dist/assets/local-villa.mjs`: 3D scene, камер, хөдөлгөөн
- `dist/assets/models/`: GLB модель, лицензийн эх сурвалж
- Three.js болон loader/controls нь локал файл; гаднын viewer ашиглахгүй.

## Лиценз

Барилга болон импортолсон буйдангийн модель: Innerscene, CC0. Эх сурвалжууд: `dist/assets/models/CREDITS.txt`.
Three.js: MIT, лицензийн мэдээлэл эх JS файлд хадгалагдсан.

## Загварын өмнөх шалгалтын тэмдэглэл ба хязгаар

Модель loader-аар уншигдсан; full/lite геометр ижил; локал dependency болон UI target-ууд шалгагдсан; exterior camera framing тооцоогоор баталгаажсан.
Бодит desktop browser, Android, iPhone дээр визуал болон хөдөлгөөний QA хараахан хийгдээгүй. Бүх нөхцөлд алдаагүй ажиллана гэсэн баталгаа биш.

FORMA болон үйлчилгээ нь жишиг контент. Маягт сервер рүү мэдээлэл илгээхгүй.
