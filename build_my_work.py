"""Build the standalone portfolio page from the project folders in My Work."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "My Work"
OUTPUT = ROOT / "my-work.html"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def section(text: str, language: str) -> str:
    marker = "(?:EN|ENG|ENGLISH)" if language == "EN" else "RU"
    match = re.search(rf"(?im)^\s*{marker}\s*$", text)
    if not match:
        return ""
    tail = text[match.end():]
    next_section = re.search(r"(?im)^\s*(?:RU|EN|ENG|ENGLISH|Изображения\s*/\s*Images.*)\s*$", tail)
    return tail[: next_section.start() if next_section else None].strip()


def field(text: str, names: tuple[str, ...]) -> str:
    for name in names:
        match = re.search(rf"(?im)^\s*{re.escape(name)}\s*:\s*(.+)$", text)
        if match:
            return match.group(1).strip()
    return ""


def summary(text: str) -> str:
    clean = re.sub(r"(?m)^\s*(?:Клиент|Тип сайта|Сроки работы|Client|Website type|Timeline)\s*:.*$", "", text)
    parts = [p.strip() for p in re.split(r"\n\s*\n", clean) if p.strip()]
    for part in parts:
        if re.match(r"(?i)^(?:Особенности|Задача|О проекте|Features|Challenge|About the project)\s*:?$", part):
            continue
        if part.startswith(("1.", "- ")):
            continue
        first = re.sub(r"^(?:Особенности|Задача|О проекте|Features|Challenge|About the project)\s*:\s*", "", part, flags=re.I)
        first = first.splitlines()[0].strip()
        if len(first) > 35:
            return first[:155].rstrip(" ,.;:") + ("…" if len(first) > 155 else "")
    return ""


def image_order(path: Path) -> tuple[int, str]:
    name = path.name.lower()
    if any(word in name for word in ("glavnaya", "главная", "desktop", "osnovnoj", "главн", "site-")):
        return (0, name)
    return (1, name)


def ordered_images(raw: str, images: list[Path]) -> list[Path]:
    marker = re.search(r"(?im)^\s*Изображения\s*/\s*Images.*$", raw)
    listed = []
    if marker:
        names = re.findall(r"(?m)^\s*\d+\.\s*(.+\.(?:jpe?g|png|webp|avif))\s*$", raw[marker.end():], re.I)
        by_name = {path.name.casefold(): path for path in images}
        listed = [by_name[name.strip().casefold()] for name in names if name.strip().casefold() in by_name]
    ordered = listed + [path for path in images if path not in listed]
    webp_by_stem = {path.stem.casefold(): path for path in images if path.suffix.lower() == ".webp"}
    # Prefer the optimized copy after applying the source document's image order.
    return list(dict.fromkeys(webp_by_stem.get(path.stem.casefold(), path) for path in ordered))


def load_mgu_work(folder: Path, images: list[Path]) -> dict:
    raw = (folder / "МГУ ВДМЦ для портфолио.txt").read_text(encoding="utf-8-sig")
    ru, en = re.split(r"(?m)^ENG\s*$", raw, maxsplit=1)
    title_ru, _, body_ru = ru.strip().partition("\n")
    title_en, _, body_en = en.strip().partition("\n")
    cover = "MGU_case/marine-academy-preview.webp"
    case_href = "MGU.html"
    labels = {"ru": "детали читайте в кейсе.", "en": "see the case study for details."}
    if not body_ru.endswith(labels["ru"]) or not body_en.endswith(labels["en"]):
        raise ValueError("The MGU portfolio text must end with the localized case link.")
    for path in (cover, case_href):
        if not (ROOT / path).is_file():
            raise FileNotFoundError(ROOT / path)
    return {
        "slug": folder.name,
        "title": {"ru": "ДВМТЦ", "en": "FEMTC"},
        "detailTitle": {"ru": title_ru, "en": title_en},
        "type": {"ru": "Интернет-магазин курсов", "en": "Online course store"},
        "time": {"ru": "", "en": ""},
        "summary": {
            "ru": "Интернет-магазин образовательных программ с интеграцией 1С и iSpring Learn.",
            "en": "An online store for training programmes integrated with 1C and iSpring Learn.",
        },
        "body": {"ru": body_ru.strip(), "en": body_en.strip()},
        "cover": cover,
        "caseLink": {"href": case_href, "label": labels},
        "images": [path.relative_to(ROOT).as_posix() for path in images],
    }


def load_yokee_b2b_work() -> dict:
    media = "yokee case/"
    labels = {"ru": "Смотреть полный кейс", "en": "Read the full case study"}
    return {
        "slug": "yokee-b2b",
        "title": {"ru": "YOKEEOPT", "en": "YOKEEOPT"},
        "detailTitle": {
            "ru": "Онлайн платформа для оптовых продаж",
            "en": "Online wholesale platform",
        },
        "type": {"ru": "Оптовый интернет-магазин", "en": "Wholesale online store"},
        "time": {"ru": "", "en": ""},
        "summary": {
            "ru": "Каталог азиатских сладостей и снеков с оптовыми ценами, заказами для бизнеса и интеграцией с 1С.",
            "en": "A catalogue of Asian sweets and snacks with wholesale pricing, business ordering and 1C integration.",
        },
        "bodyIntro": {
            "ru": "Разработали на 1С-Битрикс интернет-магазин для оптового бизнеса YOKEEOPT.",
            "en": "We built a wholesale online store for YOKEEOPT on 1C-Bitrix.",
        },
        "bodyHeading": {"ru": "Задача", "en": "The challenge"},
        "body": {
            "ru": (
                "Перенести на сайт ту часть оптовой закупки, которую клиент может выполнить самостоятельно. "
                "Покупателю нужно быстро найти нужные позиции, понять, в какой фасовке они продаются, рассчитать "
                "сумму закупки и передать менеджеру готовый заказ. Для постоянных клиентов важно сохранить историю, "
                "чтобы следующий заказ можно было собрать на основе предыдущего.\n\n"
                "На сайте реализована возможность формирования заявки с разных складов, регистрация по смс или "
                "сервисам идентификации, учтены разные цены в зависимости от объёмов закупки.\n\n"
                "Реализован личный кабинет клиента с множеством функций.\n\n"
                + labels["ru"]
            ),
            "en": (
                "Move the steps of wholesale purchasing that customers can complete themselves online. "
                "Buyers need to find the right products quickly, check the available pack sizes, calculate "
                "the order total and send a complete order to their account manager. Regular customers need "
                "access to their order history so they can build their next order from a previous one.\n\n"
                "Customers can place orders using stock from different warehouses, register by SMS or through "
                "an identity provider, and access different price tiers based on order volume.\n\n"
                "The store also includes a customer account with a range of self-service features.\n\n"
                + labels["en"]
            ),
        },
        "cover": media + "yokee-b2b-preview.webp",
        "caseLink": {"href": "yokee-b2b-case.html", "label": labels},
        "images": [
            media + "2026-11-29_16-38-22.webp",
            media + "2026-11-29_12-42-00.webp",
            media + "2026-11-29_12-47-17.webp",
            media + "2026-11-29_12-46-48.webp",
            media + "2026-11-29_12-44-03.webp",
            media + "2026-11-29_12-45-13.webp",
            media + "2026-11-29_12-45-40.webp",
            media + "2026-11-29_12-43-05.webp",
        ],
    }


def build_works() -> list[dict]:
    works = [load_yokee_b2b_work()]
    mgu = None
    for folder in sorted(p for p in SOURCE.iterdir() if p.is_dir()):
        texts = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".txt")
        images = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT), key=image_order)
        if not texts or not images:
            continue
        if folder.name == "MGU":
            mgu = load_mgu_work(folder, images)
            continue
        raw = texts[0].read_text(encoding="utf-8-sig", errors="replace")
        images = ordered_images(raw, images)
        title_line = raw.splitlines()[0].strip()
        title_ru, _, title_en = title_line.partition(" / ")
        ru, en = section(raw, "RU"), section(raw, "EN")
        if not ru:
            continue
        works.append({
            "slug": folder.name,
            "title": {"ru": title_ru, "en": title_en or title_ru},
            "type": {"ru": field(ru, ("Тип сайта",)), "en": field(en, ("Website type", "Site type", "Type of website")) or field(ru, ("Тип сайта",))},
            "time": {"ru": field(ru, ("Сроки работы",)), "en": field(en, ("Timeline", "Project duration", "Timeframe")) or field(ru, ("Сроки работы",))},
            "summary": {"ru": summary(ru), "en": summary(en) or summary(ru)},
            "body": {"ru": ru, "en": en or ru},
            "images": ["My Work/" + folder.name + "/" + p.name for p in images],
        })
    if mgu is not None:
        works.append(mgu)
    priority = {
        slug: index
        for index, slug in enumerate((
            "fish-elbrus", "MGU", "yokee-b2b", "vodnik", "lichnyj-kabinet-pl", "sem",
        ))
    }
    return sorted(works, key=lambda work: priority.get(work["slug"], len(priority)))


PAGE = r'''<!doctype html>
<html lang="ru" data-lang="ru">
<head>
  <meta charset="utf-8">
  <script>
    (() => {
      const root = document.documentElement;
      const preferenceKey = 'site-lang';

      function applyLanguage(language) {
        if (root.lang !== language) {
          root.dataset.lang = language;
          root.lang = language;
        }
        for (const button of document.querySelectorAll('[data-set-lang]')) {
          const active = button.dataset.setLang === language;
          button.classList.toggle('active', active);
          button.setAttribute('aria-pressed', String(active));
        }
      }

      function restoreLanguage() {
        let saved;
        try { saved = localStorage.getItem(preferenceKey); } catch {}
        applyLanguage(saved === 'en' || saved === 'ru' ? saved : root.lang);
      }

      restoreLanguage();
      document.addEventListener('DOMContentLoaded', restoreLanguage);
      window.addEventListener('pageshow', restoreLanguage);

      document.addEventListener('click', event => {
        const button = event.target.closest('button[data-set-lang]');
        if (!button) return;
        const language = button.dataset.setLang;
        try { localStorage.setItem(preferenceKey, language); } catch {}
        applyLanguage(language);
      });
    })();
  </script>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Портфолио Михаила Труфанова: сайты и цифровые решения для задач бизнеса.">
  <title>Портфолио сайтов · Михаил Труфанов</title>
  <!-- Фавиконки -->
  <link rel="icon" href="./картинки/favicon.ico" sizes="16x16 32x32 48x48">
  <link rel="icon" href="./картинки/favicon.svg" type="image/svg+xml" sizes="any">
  <link rel="icon" href="./картинки/favicon-96x96.png" type="image/png" sizes="96x96">
  <link rel="apple-touch-icon" href="./картинки/apple-touch-icon.png" sizes="180x180">
  <link rel="mask-icon" href="./картинки/safari-pinned-tab.svg" color="#E6A23C">
  <link rel="manifest" href="./картинки/site.webmanifest">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600;700&family=Montserrat:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
  <style>
    :root{--bg:#0f1113;--panel:#1d2126;--panel2:#15181c;--grey:#303740;--fg:#f2f2f2;--muted:#a3a7ac;--amber:#e6a23c;--amberdeep:#c8842a;--line:rgba(243,240,233,.12);--display:"Oswald",sans-serif;--body:"Montserrat",sans-serif;--mono:"JetBrains Mono",monospace;--max:1240px}
    *{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--body);font-size:15px;line-height:1.6}body.modal-open{overflow:hidden}a{color:inherit;text-decoration:none}button,input,textarea,select{font:inherit}button{cursor:pointer}img{display:block;max-width:100%}::selection{background:var(--amber);color:var(--bg)}:focus-visible{outline:2px solid var(--amber);outline-offset:4px}.wrap{width:min(calc(100% - 40px),var(--max));margin:auto}.eyebrow,.mono{font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase}.eyebrow{color:var(--amber)}.muted{color:var(--muted)}.amber{color:var(--amber)}.ru,.en{display:inline}html[data-lang="ru"] .en,html[data-lang="en"] .ru{display:none!important}
    .btn{display:inline-flex;align-items:center;justify-content:center;gap:14px;min-height:48px;padding:11px 19px;border:1px solid var(--amber);border-radius:3px;color:var(--amber);background:transparent;font-size:12px;font-weight:700;letter-spacing:.01em;transition:background .2s,color .2s,transform .2s}.btn:hover{background:var(--amber);color:var(--bg);transform:translateY(-2px)}.btn-fill{background:var(--amber);color:#111}.btn-fill:hover{background:#f1b65d}.text-link{display:inline-flex;align-items:center;gap:10px;color:var(--fg);font-size:13px;font-weight:600;border-bottom:1px solid var(--amber);padding-bottom:5px}.text-link:hover{color:var(--amber)}
    header{position:sticky;top:0;z-index:30;background:rgba(15,17,19,.95);border-bottom:1px solid var(--line);backdrop-filter:blur(14px)}.nav{min-height:82px;display:flex;align-items:center;gap:30px}.brand{display:inline-flex;align-items:center;gap:12px;white-space:nowrap;font-family:var(--display);font-size:20px;font-weight:600;letter-spacing:.035em}.brand svg{width:29px;height:31px;flex:none}.menu{display:flex;align-items:center;gap:21px;margin-left:auto}.menu a{font-size:11px;font-weight:600;white-space:nowrap;transition:color .2s}.menu a:hover,.menu a[aria-current]{color:var(--amber)}.nav-right{display:flex;align-items:center;gap:16px}.lang{display:flex;gap:3px}.lang button{border:0;background:none;color:var(--muted);font:500 11px var(--mono);padding:8px 3px}.lang button.active{color:var(--amber)}.nav-right .btn{min-height:40px;padding:8px 14px}.burger{display:none;background:none;border:0;padding:9px}.burger span{display:block;width:22px;height:2px;background:var(--fg);margin:5px 0}
    .hero{overflow:hidden;border-bottom:1px solid var(--line)}.hero-grid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(300px,.85fr);min-height:690px;gap:58px}.hero-copy{padding:118px 0 100px;display:flex;flex-direction:column;align-items:flex-start;justify-content:center}.hero h1{font:500 clamp(54px,6.3vw,101px)/.98 var(--display);text-transform:uppercase;letter-spacing:-.022em;margin:24px 0 26px;max-width:740px}.hero h1 span{color:var(--amber)}.hero p{max-width:540px;color:#bdc0c4;font-size:15px;line-height:1.8;margin:0 0 33px}.hero-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;width:max-content;max-width:100%}.hero-actions .btn{width:100%;white-space:nowrap}@media(max-width:860px){.hero-actions{grid-template-columns:1fr;width:100%}}.hero-art{position:relative;overflow:hidden;min-height:650px;border-left:1px solid var(--line);border-right:1px solid var(--line);background:linear-gradient(135deg,#1a1e22,#101214)}.hero-art:before,.hero-art:after{content:"";position:absolute;left:0;right:0;height:120px;z-index:2;pointer-events:none}.hero-art:before{top:0;background:linear-gradient(var(--bg),transparent)}.hero-art:after{bottom:0;background:linear-gradient(transparent,var(--bg))}.reel{position:absolute;top:0;left:8%;right:8%;display:flex;flex-direction:column;gap:15px;animation:reelMove 55s linear infinite}.hero-art:hover .reel{animation-play-state:paused}.reel img{width:100%;height:190px;object-fit:cover;object-position:top;border:1px solid rgba(255,255,255,.2);box-shadow:0 10px 25px rgba(0,0,0,.4)}@keyframes reelMove{to{transform:translateY(-50%)}}.hero-art-label{position:absolute;z-index:3;left:25px;bottom:25px;color:var(--amber);background:rgba(15,17,19,.86);padding:8px 10px}
    section{scroll-margin-top:90px}.section-head{display:flex;align-items:end;justify-content:space-between;gap:25px;margin:0 0 35px}.section-head h2,.process h2,.contact h2{font:500 clamp(38px,4vw,62px)/1.05 var(--display);text-transform:uppercase;margin:9px 0 0}.works-section{padding:105px 0 115px}.works-intro{max-width:410px;color:var(--muted);font-size:13px}.works-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:27px}.work-card{min-width:0;display:flex;flex-direction:column;background:var(--panel2);border:1px solid var(--line);transition:border-color .25s,transform .25s}.work-card:hover{border-color:rgba(230,162,60,.5);transform:translateY(-3px)}.browser{height:235px;background:#262d33;overflow:hidden;position:relative;border-bottom:1px solid var(--line)}.browser-bar{height:24px;display:flex;align-items:center;gap:5px;padding:0 10px;background:#303740;position:relative;z-index:1}.browser-bar i{width:5px;height:5px;border-radius:50%;background:#777f87}.browser-bar small{margin-left:auto;color:#9fa7ae;font:9px var(--mono)}.browser-view{height:calc(100% - 24px);overflow:hidden}.browser-view img{width:100%;height:auto;min-height:100%;object-fit:cover;object-position:top;transition:transform 7s ease-in-out}.work-card:hover .browser-view img{transform:translateY(calc(-100% + 211px))}.card-body{padding:23px;display:flex;flex-direction:column;flex:1}.card-body h3{font:500 26px/1.15 var(--display);text-transform:uppercase;margin:0 0 8px}.card-meta{color:var(--amber);font:11px/1.5 var(--mono);min-height:34px}.card-summary{color:#b7bbc0;font-size:12px;line-height:1.65;margin:17px 0 21px;min-height:59px}.card-actions{display:flex;align-items:center;gap:18px;margin-top:auto;flex-wrap:wrap}.card-actions .btn{min-height:36px;padding:7px 12px;font-size:11px}.card-actions .text-link{font-size:11px}.grid-cta{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:20px;background:var(--amber);color:#151515;padding:25px 31px;margin:11px 0}.grid-cta strong{font:500 clamp(23px,2.6vw,35px)/1.1 var(--display);text-transform:uppercase}.grid-cta .btn{border-color:#151515;color:#151515}.grid-cta .btn:hover{background:#151515;color:var(--amber)}
    .process{padding:100px 0 112px;background:var(--panel2);border-block:1px solid var(--line)}.process-head{margin-bottom:44px}.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:1px solid var(--line);border-left:1px solid var(--line)}.step{min-height:180px;padding:22px 25px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}.step-num{color:var(--amber)}.step h3{font:500 25px var(--display);text-transform:uppercase;margin:26px 0 7px}.step p{color:var(--muted);font-size:12px;margin:0;max-width:290px}
    .contact{padding:110px 0 120px}.contact-grid{display:grid;grid-template-columns:1fr 1fr;gap:80px;align-items:start}.contact h2{font-size:clamp(43px,5vw,72px);margin-bottom:20px}.contact-copy>p{color:#b8bcc0;max-width:450px;margin:0 0 30px}.contact-primary{display:flex;justify-content:space-between;align-items:center;max-width:450px;padding:16px 0;border-block:1px solid var(--line);font:500 23px var(--display)}.contact-primary span{color:var(--amber);font:11px var(--mono)}.contact-email{display:inline-block;color:var(--amber);margin:19px 0 22px;font-size:13px}.contact-secondary{display:flex;gap:24px;font-size:12px}.contact-secondary a{border-bottom:1px solid var(--amber)}
    /* Контакты с иконками — как на главной */
    .clinks{display:flex;flex-direction:column;gap:14px;margin-bottom:22px}.cl{display:flex;align-items:center;gap:14px;font-size:17px;font-weight:600}.cl .circle,.soc{width:50px;height:50px;border-radius:50%;background:var(--amber);display:grid;place-items:center;flex:none}.cl .circle img,.soc img{height:22px;width:auto}.socials{display:flex;gap:12px}
.enquiry{padding:32px;background:var(--panel);border:1px solid var(--line)}.enquiry h3{font:500 30px var(--display);text-transform:uppercase;margin:0 0 26px}.enquiry label{display:block;font-size:11px;font-weight:600;margin:17px 0 8px}.enquiry input,.enquiry textarea,.enquiry select{display:block;width:100%;border:1px solid #454b52;border-radius:2px;background:var(--bg);color:var(--fg);padding:12px 13px;font-size:12px;resize:vertical}.enquiry textarea{min-height:100px}.enquiry .btn{margin-top:20px}.copy-button{display:block;color:var(--amber);background:none;border:0;padding:14px 0 0;font-size:11px;text-decoration:underline}.form-note,.form-status{color:var(--muted);font-size:11px;line-height:1.6}.form-status{color:var(--amber)}.copy-fallback{margin-top:10px}.footer{border-top:1px solid var(--line);padding:25px 0;color:var(--muted);font-size:11px}.footer .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
    .dialog{width:min(1050px,calc(100vw - 32px));max-height:calc(100dvh - 32px);padding:0;border:1px solid #4b5055;background:var(--bg);color:var(--fg);box-shadow:0 20px 80px #000}.dialog::backdrop{background:rgba(0,0,0,.82);backdrop-filter:blur(5px)}.dialog-top{position:sticky;top:0;z-index:5;display:flex;align-items:center;justify-content:space-between;gap:15px;padding:14px 22px;background:var(--panel);border-bottom:1px solid var(--line)}.dialog-close{border:0;background:transparent;color:var(--fg);font-size:25px;line-height:1}.dialog-inner{padding:36px}.dialog h2{font:500 clamp(36px,5vw,60px)/1.05 var(--display);text-transform:uppercase;margin:4px 0 13px}.dialog-meta{color:var(--amber);font:11px var(--mono)}.dialog-gallery{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:32px 0}.dialog-gallery img{width:100%;height:auto;border:1px solid var(--line)}.dialog-text{max-width:790px;white-space:pre-line;color:#cbd0d4;font-size:13px;line-height:1.85}
    .dialog-text > h3{color:var(--fg);font-size:16px;margin:16px 0 6px}.dialog-text::first-line{color:var(--fg)}.dialog-text a{color:var(--amber);text-decoration:underline;text-underline-offset:.2em}.dialog .btn{margin:26px 0 12px}
    @media(max-width:1050px){.menu{gap:12px}.menu a{font-size:10px}.nav{gap:15px}.brand{font-size:17px}.hero-grid{gap:25px}.works-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
    @media(max-width:900px){.menu{display:none;position:absolute;left:0;right:0;top:100%;padding:22px 20px;background:var(--panel);border-bottom:1px solid var(--line);flex-direction:column;align-items:flex-start;gap:18px}.menu-open .menu{display:flex}.menu a{font-size:13px}.nav-right{margin-left:auto}.burger{display:block}.hero-grid{grid-template-columns:1fr minmax(260px,.75fr)}.hero h1{font-size:clamp(48px,7vw,75px)}.hero-copy{padding:70px 0}.contact-grid{gap:35px}}
    @media(max-width:680px){.wrap{width:min(calc(100% - 32px),var(--max))}.nav{min-height:68px}.brand{font-size:17px}.nav-right .btn{display:none}.hero-grid{display:block;min-height:0}.hero-copy{padding:75px 0 40px}.hero h1{font-size:clamp(47px,11vw,72px)}.hero-art{min-height:270px;border:1px solid var(--line);margin-bottom:30px}.reel{left:0;right:0;flex-direction:row;width:max-content;animation:reelMobile 40s linear infinite}.reel img{width:190px;height:265px;flex:none}.hero-art:before,.hero-art:after{display:none}@keyframes reelMobile{to{transform:translateX(-50%)}}.section-head{display:block}.works-section,.process,.contact{padding:72px 0}.works-grid,.steps,.contact-grid{grid-template-columns:1fr}.browser{height:240px}.card-summary{min-height:0}.step{min-height:150px}.grid-cta{padding:24px;align-items:flex-start;flex-direction:column}.enquiry{padding:22px}.dialog-inner{padding:22px}.dialog-gallery{grid-template-columns:1fr}.footer .wrap{display:block}.footer .mono{display:block;margin-top:8px}}
    @media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.reel{animation:none}.btn,.work-card,.browser-view img{transition:none}.work-card:hover .browser-view img{transform:none}}
  </style>
  <link rel="stylesheet" href="forms/contact.css">
  <script src="forms/captcha.js" defer></script>
  <script src="forms/contact.js" defer></script>
  <link rel="stylesheet" href="legal/documents.css">
  <script src="legal/documents.js" defer></script>
</head>
<body id="top">
  <a class="sr-only" href="#main" style="position:absolute;left:-9999px">Перейти к содержимому</a>
  <header><div class="wrap nav">
    <a class="brand" href="index.html#top" aria-label="Михаил Труфанов — главная">__BRAND_SVG__<b><span class="ru">МИХАИЛ&nbsp;ТРУФАНОВ</span><span class="en">MIKHAIL TRUFANOV</span></b></a>
    <nav class="menu" id="site-menu" aria-label="Основное меню"><a href="index.html#services"><span class="ru">Услуги</span><span class="en">Services</span></a><a href="sites_prises.html"><span class="ru">Разработка сайтов</span><span class="en">Website development</span></a><a href="index.html#ai"><span class="ru">Маркетинг с ИИ</span><span class="en">AI marketing</span></a><a href="index.html#cases"><span class="ru">Кейсы</span><span class="en">Cases</span></a><a href="my-work.html" aria-current="page"><span class="ru">Портфолио</span><span class="en">Portfolio</span></a><a href="#contact"><span class="ru">Контакты</span><span class="en">Contacts</span></a></nav>
    <div class="nav-right"><div class="lang" role="group" aria-label="Language / Язык"><button data-set-lang="ru" class="active" type="button">RU</button><button data-set-lang="en" type="button">EN</button></div><a class="btn btn-fill" href="#contact"><span class="ru">Обсудить проект</span><span class="en">Let’s talk</span></a></div>
    <button class="burger" type="button" aria-label="Открыть меню" aria-expanded="false" aria-controls="site-menu"><span></span><span></span><span></span></button>
  </div></header>
  <main id="main">
    <section class="hero" aria-labelledby="hero-title"><div class="wrap hero-grid"><div class="hero-copy"><div class="eyebrow"><span class="ru">Михаил Труфанов / портфолио</span><span class="en">Mikhail Trufanov / portfolio</span></div><h1 id="hero-title"><span class="ru">Сайты, в которых задачи бизнеса становятся <span>решениями</span></span><span class="en">Websites that turn business goals into <span>solutions</span></span></h1><p><span class="ru">Каждый проект начинается с задачи. Здесь — примеры сайтов и цифровых решений, в которых идея получила работающую форму.</span><span class="en">Every project starts with a goal. Explore websites and digital solutions shaped around real business needs.</span></p><div class="hero-actions"><a class="btn btn-fill" href="#contact"><span class="ru">Обсудить проект</span><span class="en">Discuss a project</span><span aria-hidden="true">↗</span></a><a class="btn" href="#contact"><span class="ru">Помогите определиться</span><span class="en">Help me choose</span><span aria-hidden="true">↗</span></a></div></div><div class="hero-art" aria-label="Лента изображений проектов"><div class="reel" id="hero-reel"></div><span class="hero-art-label mono"><span class="ru">Листайте работы ↓</span><span class="en">Explore the work ↓</span></span></div></div></section>
    <section class="works-section" id="works" aria-labelledby="works-title"><div class="wrap"><div class="section-head"><div><div class="eyebrow"><span class="ru">Избранные проекты</span><span class="en">Selected projects</span></div><h2 id="works-title"><span class="ru">Работы</span><span class="en">Work</span></h2></div><p class="works-intro"><span class="ru">Откройте проект, чтобы увидеть задачу, ход работы и все материалы.</span><span class="en">Open a project to see its brief, process and visuals.</span></p></div><div class="works-grid" id="works-grid"></div></div></section>
    <section class="process" id="process" aria-labelledby="process-title"><div class="wrap"><div class="process-head"><div class="eyebrow"><span class="ru">От первого разговора до публикации</span><span class="en">From the first conversation to launch</span></div><h2 id="process-title"><span class="ru">Как проходит работа</span><span class="en">How we work</span></h2></div><div class="steps" id="steps"></div></div></section>
    <section class="contact" id="contact" aria-labelledby="contact-title"><div class="wrap contact-grid"><div class="contact-copy"><div class="eyebrow"><span class="ru">Есть задача?</span><span class="en">Have a project?</span></div><h2 id="contact-title"><span class="ru">Давайте<br><span class="amber">обсудим</span></span><span class="en">Let's<br><span class="amber">talk</span></span></h2><p><span class="ru">Расскажите о бизнесе и задаче. Помогу определить формат сайта и следующий шаг.</span><span class="en">Tell me about your business and goals. I will help choose the right website format and next step.</span></p><div class="clinks"><a class="cl" href="tel:+79147926696"><span class="circle"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOC4yMiIgaGVpZ2h0PSIyOC4yMiIgdmlld0JveD0iLTAuMTEwIC0wLjExMCAyOC4yMjAgMjguMjIwIiBmaWxsPSJub25lIj48cGF0aCBmaWxsLXJ1bGU9ImV2ZW5vZGQiIGNsaXAtcnVsZT0iZXZlbm9kZCIgZD0iTTE4LjMwNjMgMTUuNjc3N0MxOS40NzM4IDE0LjUxMTQgMjEuMzY1MyAxNC41MTE0IDIyLjUzNiAxNS42Nzc3TDI3LjEyNjEgMjAuMjYzMUMyNy42ODc1IDIwLjgyMzkgMjguMDAzMyAyMS41ODIzIDI4LjAwMzMgMjIuMzc1OEMyOC4wMDMzIDIzLjE2OTIgMjcuNjg3NSAyMy45Mjc2IDI3LjEyNjEgMjQuNDg1M0wyNS45NDU5IDI1LjY2NzVDMjMuMzk0MSAyOC4yMTY3IDE5LjQ0ODMgMjguNzM2MSAxNi4zMjIzIDI2LjkzMjVIMTYuMzE5MUMxMC4wNjcxIDIzLjI4MzkgNC42OTIzIDE3LjkwODMgMS4wNjU1IDExLjY1MzFDLTAuNzI3MTYxIDguNTQ5NDUgLTAuMjE2Nzk0IDQuNjMwMDIgMi4zMDMxNCAyLjA5OTkyQzIuNzA1MDYgMS42NTY5OSAzLjExNjU0IDEuMjQyNzQgMy40ODY1NiAwLjg3NjI5NEM0LjA0Nzk2IDAuMzEyMjc5IDQuODA3MTMgMCA1LjYwMTM5IDBDNi4zOTI0NiAwIDcuMTU0ODIgMC4zMTIyNzkgNy43MTYyMiAwLjg3MzEwOEwxMi4zMDYzIDUuNDU4NTJDMTMuNDczOCA2LjYyNDc5IDEzLjQ3MzggOC41MTc1OCAxMi4zMDYzIDkuNjgzODVMMTAuODU1IDExLjEzMzdDMTAuNTQ4OCAxMS40Mzk2IDEwLjQ3NTQgMTEuOTE0NCAxMC42Nzk1IDEyLjMwNjRDMTEuODc1NyAxNC40NDQ1IDEzLjU0NCAxNi4xMDc5IDE1LjY5MzkgMTcuMjg2OUMxNi4wNzM1IDE3LjQ4NzcgMTYuNTM5MiAxNy40MTc1IDE2Ljg0MjIgMTcuMTE0OEwxNi44NjQ1IDE3LjA5MjVDMTcuMzE0MyAxNi42NzE5IDE3LjgzNDIgMTYuMTUyNSAxOC4zMDYzIDE1LjY4MDlWMTUuNjc3N1pNMTkuNzE2MiAxNy4wODYxQzE5LjIzMTQgMTcuNTcwNSAxOC42OTg3IDE4LjEwMjYgMTguMjQ1NyAxOC41MjY1QzE3LjMyMDcgMTkuNDQ0MiAxNS45MDQ0IDE5LjY1NDUgMTQuNzU2MSAxOS4wMzk1QzE0Ljc1MjkgMTkuMDM5NSAxNC43NDk3IDE5LjAzMzEgMTQuNzQ2NSAxOS4wMzMxQzEyLjI1MjEgMTcuNjY5MyAxMC4zMTkxIDE1Ljc0MTQgOC45MzQ3MiAxMy4yNTkxQzguOTI4MzQgMTMuMjUyOCA4LjkyODM0IDEzLjI0OTYgOC45MjUxNSAxMy4yNDMyQzguMzA2MzMgMTIuMDgzMyA4LjUyMDA1IDEwLjY1NTcgOS40NTE0NyA5LjcyNTI4TDEwLjkwMjggOC4yNzU0MUMxMS4yOTIgNy44ODY2NSAxMS4yOTIgNy4yNTU3MiAxMC45MDI4IDYuODY2OTZMNi4zMTI3MSAyLjI4MTU1QzYuMTI0NTEgMi4wOTM1NSA1Ljg3MjUyIDEuOTkxNTggNS42MDc3NyAxLjk4ODM5QzUuMzQzMDEgMS45ODgzOSA1LjA5MTAyIDIuMDkzNTUgNC45MDI4MiAyLjI4MTU1QzQuNTUxOTUgMi42MzIwNyA0LjE1OTYgMy4wMjA4MyAzLjc3NjgzIDMuNDQ0NjNDMy43NjQwNyAzLjQ1NzM4IDMuNzU0NSAzLjQ2Njk0IDMuNzQxNzQgMy40Nzk2OUMxLjgzNzQzIDUuMzgyMDQgMS40NTE0NyA4LjMyMzIgMi43OTc1NiAxMC42NTU3QzYuMjUyMTEgMTYuNjE0NSAxMS4zNzE3IDIxLjczNTMgMTcuMzIzOSAyNS4yMDg2QzE5LjY2NTIgMjYuNTU5NyAyMi42MjUzIDI2LjE3MDkgMjQuNTM2IDI0LjI1OUwyNS43MTk0IDIzLjA4QzI1LjkwNzYgMjIuODkyIDI2LjAwOTcgMjIuNjQwMyAyNi4wMTI5IDIyLjM3NThDMjYuMDEyOSAyMi4xMTEzIDI1LjkwNzYgMjEuODU5NiAyNS43MTk0IDIxLjY3MTZMMjEuMTI5MyAxNy4wODYxQzIwLjc0MDEgMTYuNjk3NCAyMC4xMDg2IDE2LjY5NzQgMTkuNzE5NCAxNy4wODYxSDE5LjcxNjJaIiBmaWxsPSIjMjYyNjI2IiBzdHJva2U9IiMyNjI2MjYiIHN0cm9rZS13aWR0aD0iMC4yMjAiIHN0cm9rZS1saW5lam9pbj0icm91bmQiLz48L3N2Zz4=" alt=""></span>+7 914 792 66 96</a><a class="cl" href="mailto:m.trufanov@hmedia.pro"><span class="circle"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNyIgaGVpZ2h0PSIyMCIgdmlld0JveD0iMCAwIDI3IDIwIiBmaWxsPSJub25lIiBzdHJva2U9IiMyNjI2MjYiIHN0cm9rZS13aWR0aD0iMS41NTAiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHJlY3QgeD0iMC43NzUiIHk9IjAuNzc1IiB3aWR0aD0iMjUuNDUwIiBoZWlnaHQ9IjE4LjQ1MCIgcng9IjIuNDAiLz48cGF0aCBkPSJNMi40IDIuMyBMMTIuNCAxMS45IFExMy41IDEyLjkgMTQuNiAxMS45IEwyNC42IDIuMyIvPjxwYXRoIGQ9Ik0yLjIgMTcuNiBMOS42IDEwLjMgTTI0LjggMTcuNiBMMTcuNCAxMC4zIi8+PC9zdmc+" alt=""></span>m.trufanov@hmedia.pro</a></div><div class="socials"><a class="soc" href="https://t.me/MikTruef" target="_blank" rel="noopener" aria-label="Telegram"><img src="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzMiIGhlaWdodD0iMzAiIHZpZXdCb3g9IjAgMCAzMyAzMCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPGcgY2xpcC1wYXRoPSJ1cmwoI2NsaXAwXzEyNl82MzMpIj4KPHBhdGggZmlsbC1ydWxlPSJldmVub2RkIiBjbGlwLXJ1bGU9ImV2ZW5vZGQiIGQ9Ik0yOS41MzE3IDAuMjc2MTU4QzIzLjYwMzQgMy40MTY1MSA3LjE0Mjg2IDEyLjEzMDggMS4yMzUxNyAxNS4yNTc2QzAuNDQyNjggMTUuNjc4NCAtMC4wMzc2MTkgMTYuNTA2NCAwLjAwMDExODc2NiAxNy4zOTE2QzAuMDQxMjg3MyAxOC4yNzY4IDAuNTkzNjMyIDE5LjA2MTEgMS40MjM4NiAxOS40MTExTDkuNDAwMjYgMjIuNzcwM0w5LjM2MjUzIDI3LjY3NzdDOS4zNTU2NiAyOC42MzM2IDkuOTQ1NzUgMjkuNDk1MyAxMC44NTQ5IDI5Ljg0MkMxMS43NjA2IDMwLjE5MiAxMi43OTMyIDI5Ljk1NjQgMTMuNDUxOSAyOS4yNTI5TDE2LjgyMDkgMjUuNjQxNEwyNS40MDggMjguNDI4M0MyNi4wNTI5IDI4LjYzNyAyNi43NTk3IDI4LjU2MjkgMjcuMzQ2MyAyOC4yMjNDMjcuOTMzIDI3Ljg4MyAyOC4zMzc4IDI3LjMxMDggMjguNDYxMyAyNi42NTQ1TDMyLjk2NTggMi43MjY1MUMzMy4xMzA1IDEuODUxMzggMzIuNzcwMyAwLjk2Mjc5NSAzMi4wMzYxIDAuNDQxMDg1QzMxLjMwMTkgLTAuMDgwNjI0NiAzMC4zMzEgLTAuMTQ0NTc2IDI5LjUzNTEgMC4yNzYxNThIMjkuNTMxN1pNMzAuMjgzIDQuMjQ3ODhMMjYuMTQyMSAyNi4yMzcxTDE2LjgzNDYgMjMuMjE0NkMxNi4zOTU1IDIzLjA2OTggMTUuOTA4MyAyMy4xOTc3IDE1LjU5NjEgMjMuNTMxTDExLjcxMjYgMjcuNjkxMkwxMS43NTM3IDIyLjQ4NzVMMzAuMjgzIDQuMjQ3ODhaTTIuMzUzNTkgMTcuMjg3M0wxMC4zMTYzIDIwLjYzOTdMMjYuOTMxMiA0LjI3ODE4TDIuMzUzNTkgMTcuMjg3M1oiIGZpbGw9IiMyNjI2MjYiLz4KPC9nPgo8ZGVmcz4KPGNsaXBQYXRoIGlkPSJjbGlwMF8xMjZfNjMzIj4KPHJlY3Qgd2lkdGg9IjMzIiBoZWlnaHQ9IjMwIiBmaWxsPSJ3aGl0ZSIvPgo8L2NsaXBQYXRoPgo8L2RlZnM+Cjwvc3ZnPgo=" alt=""></a><a class="soc" href="https://wa.me/79242340277" target="_blank" rel="noopener" aria-label="WhatsApp"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMi40NiIgaGVpZ2h0PSIzMi40NiIgdmlld0JveD0iLTAuMjMwIC0wLjIzMCAzMi40NjAgMzIuNDYwIiBmaWxsPSJub25lIj48cGF0aCBkPSJNMjEuOTExMyAxNi4yNjQ4QzIxLjA4MjggMTUuNDM4OSAxOS43MzcgMTUuNDM4OSAxOC45MDg1IDE2LjI2NDhMMTcuODUyOCAxNy4zNTkxQzE1Ljg4ODIgMTYuNDQ2IDE0Ljc0NTEgMTQuNzEwNSAxNC4yMTAyIDEzLjY3NTRMMTUuMjYyNCAxMi42MjY0QzE2LjA5MDkgMTEuODAwNCAxNi4wOTA5IDEwLjQ1ODcgMTUuMjYyNCA5LjYzNjJMMTMuMTQ0IDcuNTI0MjRDMTIuNzQ1NSA3LjEyNjk0IDEyLjI0NTYgNi45MjQ4IDExLjY2NTMgNi45MjQ4QzExLjExNjUgNi45MjQ4IDEwLjU2NDIgNy4xNDc4NSAxMC4xODY2IDcuNTI0MjRMOS4zMzcxNSA4LjM3MTExQzguNTcxNTggOS4xNzk2NSA4LjE0NTEgMTAuMTEwMiA4LjEwMzE1IDExLjA1NDZDNy45NzM4MSAxMi43Mzc5IDguMTkwNTUgMTYuMDM4MyAxMS4xMTMgMTkuMjA5N0wxMS43MDczIDE5Ljg0NEMxNC42MzY3IDIyLjg5IDE3LjcyMzQgMjMuNTMxMiAxOS43OTY0IDIzLjUzMTJDMjAuMDU1MSAyMy41MzEyIDIwLjMyMDggMjMuNTMxMiAyMC41MzA1IDIzLjQ4OTRDMjEuNTQwOCAyMy40MDIzIDIyLjUwOTEgMjIuOTY2NiAyMy4yNjQyIDIyLjI1NTdMMjQuMTEwMSAyMS40MTIzQzI0LjUwODcgMjEuMDE1IDI0LjcxMTQgMjAuNTE2NiAyNC43MTE0IDE5LjkzODFDMjQuNzExNCAxOS4zOTA5IDI0LjQ4NzcgMTguODQwMyAyNC4xMTAxIDE4LjQ2MzlMMjEuOTA3OCAxNi4yNjQ4SDIxLjkxMTNaTTEzLjgyNTcgMTEuMjAxTDEyLjY4MjYgMTIuMzQwNkMxMi4xMzAyIDEyLjg5MTMgMTEuOTc2NCAxMy43Njk1IDEyLjMxMiAxNC40ODM5QzEzLjQ0ODEgMTYuNzQ5MiAxNS4xMTkxIDE4LjQxMTYgMTcuMTM5NiAxOS4yOTM0QzE3LjgxNDMgMTkuNjA3IDE4LjY1NjggMTkuNDU3MiAxOS4yNDQxIDE4LjkyMDRMMjAuNDI5MSAxNy43MzlDMjAuNDI5MSAxNy43MzkgMjAuNTA2IDE3LjcyNTEgMjAuNTIgMTcuNzM5TDIyLjYzODQgMTkuODUxQzIyLjYzODQgMTkuODUxIDIyLjY1MjQgMTkuODY4NCAyMi42NTk0IDE5Ljg3ODhDMjIuNjQxOSAxOS44OTk4IDIyLjYxNCAxOS45MjQyIDIyLjYgMTkuOTM4MUwyMS43NTA1IDIwLjc4NUMyMS4zNjI1IDIxLjE3MTggMjAuODQ4NiAyMS40MTIzIDIwLjMzNDcgMjEuNDUwNkMxOC44NDIxIDIxLjU3MjYgMTUuOTE2MSAyMS4zNDYxIDEzLjE0NCAxOC40MTg2TDEyLjU1NjcgMTcuODMzMUMxMC4wNDMzIDE1LjA2MjUgMTAuMDAxMyAxMi4zMDkzIDEwLjEwMjcgMTEuMjQ5OEMxMC4xNDQ3IDEwLjczNzUgMTAuMzg1OSAxMC4yMjE3IDEwLjc3MDQgOS44MzgzM0wxMS42MTY0IDguOTk0OTRDMTEuNjE2NCA4Ljk5NDk0IDExLjY2MTggOC45NjM1OCAxMS42NzIzIDguOTQ5NjRMMTMuODIyMiAxMS4xMDY5QzEzLjgyMjIgMTEuMTA2OSAxMy44Mzk3IDExLjE4MzYgMTMuODIyMiAxMS4xOTc1TDEzLjgyNTcgMTEuMjAxWiIgZmlsbD0iIzI2MjYyNiIgc3Ryb2tlPSIjMjYyNjI2IiBzdHJva2Utd2lkdGg9IjAuNDYwIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+PHBhdGggZD0iTTI3LjM3NTEgNC42MTA3NkMyNC4zOTMzIDEuNjM3OTkgMjAuNDIyMSAwIDE2LjE5NTggMEgxNS45MTI2QzExLjc5MTEgMC4wNzMxODY3IDcuOTMxODMgMS43MDQyIDUuMDEyODkgNC42MTQyNEMtMC4wNjY0MTg5IDkuNjgxNTUgLTEuMDgzNjggMTcuNTI2NSAyLjUzNzkxIDIzLjcxOTRMMCAzMkw3Ljg3MjQxIDI5LjE2NjZDMTQuMDY2OSAzMi45OTMyIDIyLjI1MzkgMzIuMDQ4OCAyNy4zNzUxIDI2LjkwMTNDMzAuMzU3IDIzLjkyODYgMzIgMTkuOTY5NSAzMiAxNS43NTZDMzIgMTEuNTQyNiAzMC4zNTcgNy41ODM1MyAyNy4zNzUxIDQuNjEwNzZaTTI1Ljk0MTkgMjUuNDcyNEMyMS4zMTM1IDMwLjA4NjcgMTQuMDE0NCAzMC44MDQ2IDguNTkyNTMgMjcuMTg3MUw4LjE3NjUzIDI2Ljg3NjlMMy4xNjM2NCAyOC42ODkyTDQuNzc4NjggMjMuNDEyOEw0LjUyMzQ5IDIzLjAwODVDMS4xMDExNiAxNy41NTQzIDEuODkxMiAxMC41NzcyIDYuNDQ5NjQgNi4wMzYxNkM5LjAzOTk4IDMuNDUzNzEgMTIuNTAwOCAyLjAzMTggMTYuMTk1OCAyLjAzMThDMTkuODkwOCAyLjAzMTggMjMuMzU1IDMuNDUzNzEgMjUuOTQxOSA2LjAzNjE2QzI4LjUzMjIgOC42MTg2IDI5Ljk1ODUgMTIuMDY4OCAyOS45NTg1IDE1Ljc1MjZDMjkuOTU4NSAxOS40Mzk4IDI4LjUyODcgMjIuODkgMjUuOTQxOSAyNS40NjlWMjUuNDcyNFoiIGZpbGw9IiMyNjI2MjYiIHN0cm9rZT0iIzI2MjYyNiIgc3Ryb2tlLXdpZHRoPSIwLjQ2MCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==" alt=""></a><a class="soc" href="https://max.ru/u/f9LHodD0cOIjYq-bW_DKjBgMsAPnSGMA6B4l_44J5GDy4AVkhQdPqwYwMp8" target="_blank" rel="noopener" aria-label="MAX"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyMiIgaGVpZ2h0PSIyMiIgdmlld0JveD0iLTEwLjAwIC0xMC4wMCAyNDUuMDAgMjQ1LjAwIj48cGF0aCBkPSJNMTE5LjAgMjIwLjUgTDEwMC4wIDIxOS41IEw5MS4wIDIxNy41IEw3OS4wIDIxMi41IEw2Ny4wIDIwNC41IEw1Ny4wIDIxMi41IEw0MS4wIDIxOS41IEwyOS4wIDIyMC41IEwyMi4wIDIxNy41IEwxOS41IDIxMy4wIEwxNy41IDE4OS4wIEwxMS41IDE2My4wIEw4LjUgMTU1LjAgTDQuNSAxMzUuMCBMNC41IDEyOC4wIEwzLjUgMTI3LjAgTDMuNSAxMDUuMCBMOC41IDc5LjAgTDE4LjUgNTYuMCBMMzAuNSAzOS4wIEw0Ni4wIDI0LjUgTDY2LjAgMTIuNSBMODYuMCA1LjUgTDk2LjAgMy41IEwxMDMuMCAzLjUgTDEwNC4wIDIuNSBMMTI1LjAgMi41IEwxMjYuMCAzLjUgTDEzMy4wIDMuNSBMMTQyLjAgNS41IEwxNjMuMCAxMy41IEwxNzYuMCAyMS41IEwxODYuMCAyOS41IEwyMDEuNSA0Ny4wIEwyMTMuNSA2OC4wIEwyMTkuNSA4Ni4wIEwyMjAuNSA5Ni4wIEwyMjEuNSA5Ny4wIEwyMjEuNSAxMDcuMCBMMjIyLjUgMTA4LjAgTDIyMS41IDEyNi4wIEwyMTUuNSAxNTAuMCBMMjA4LjUgMTY1LjAgTDE5Ni41IDE4Mi4wIEwxODAuMCAxOTcuNSBMMTYxLjAgMjA5LjUgTDE0My4wIDIxNi41IEwxMjkuMCAyMTkuNSBMMTIwLjAgMjE5LjUgTDExOS4wIDIyMC41IFogTTEyMC41IDE2Ni4wIEwxMzIuMCAxNjMuNSBMMTQyLjAgMTU4LjUgTDE1Ni41IDE0Ni4wIEwxNjEuNSAxMzkuMCBMMTY3LjUgMTI1LjAgTDE2OC41IDEyMS4wIEwxNjguNSAxMDIuMCBMMTYyLjUgODUuMCBMMTU1LjUgNzUuMCBMMTQ1LjAgNjUuNSBMMTM2LjAgNjAuNSBMMTI0LjAgNTYuNSBMMTE3LjAgNTYuNSBMMTE2LjAgNTUuNSBMMTAxLjAgNTYuNSBMODYuMCA2Mi41IEw3OC4wIDY4LjUgTDY5LjUgNzguMCBMNjEuNSA5My4wIEw1Ny41IDExMS4wIEw1OC41IDE0NS4wIEw2Mi41IDE2MC4wIEw2Ny4wIDE2Ni41IEw3NC4wIDE2NS41IEw4My4wIDE1Ny41IEw4NS4wIDE1Ny41IEw4Ny4wIDE1OS41IEwxMDEuMCAxNjUuNSBMMTA2LjAgMTY2LjUgTDEyMC41IDE2Ni4wIFoiIGZpbGw9Im5vbmUiIHN0cm9rZT0iIzI2MjYyNiIgc3Ryb2tlLXdpZHRoPSIxOSIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==" alt=""></a></div></div><form class="enquiry" id="enquiry" method="post" action="forms/send.php" data-contact-form>
          <input type="hidden" name="source" value="portfolio"><h3><span class="ru">Начнём с вашей задачи</span><span class="en">Let’s start with your goals</span></h3><label for="package"><span class="ru">Какой сайт интересует</span><span class="en">Website type</span></label><select id="package" name="package"><option value="unsure" data-ru="Пока не определился" data-en="Help me choose">Пока не определился</option><option value="landing" data-ru="Лендинг" data-en="Landing page">Лендинг</option><option value="corporate" data-ru="Корпоративный сайт" data-en="Corporate website">Корпоративный сайт</option><option value="store" data-ru="Интернет-магазин" data-en="Online store">Интернет-магазин</option><option value="other" data-ru="Другое решение" data-en="Another solution">Другое решение</option></select><label for="name"><span class="ru">Ваше имя</span><span class="en">Your name</span></label><input id="name" name="name" type="text" autocomplete="name" maxlength="100" required placeholder="Как к вам обращаться">
          <label for="enquiry-contact"><span class="ru">Телефон или e-mail</span><span class="en">Phone or email</span></label>
          <input id="enquiry-contact" name="contact" type="text" maxlength="254" required>
          <label for="task"><span class="ru">О бизнесе и задаче (необязательно)</span><span class="en">Your business and goals (optional)</span></label><textarea id="task" name="message" rows="4" maxlength="4000" placeholder="Что предлагаете, кому и что должен делать сайт?"></textarea>
          <fieldset class="contact-consents">
            <legend><span class="ru">Согласие и политика</span><span class="en">Consent and privacy</span></legend>
            <label><input type="checkbox" name="agree-personal-data" value="1" required>
              <span class="ru">Даю <a class="legal-document-link" href="#legal-consent" aria-haspopup="dialog">согласие на обработку персональных данных</a>.</span>
              <span class="en">I give my <a class="legal-document-link" href="#legal-consent" aria-haspopup="dialog">consent to the processing of personal data</a>.</span>
            </label>
            <label><input type="checkbox" name="agree-privacy-policy" value="1" required>
              <span class="ru">Подтверждаю, что ознакомился с <a class="legal-document-link" href="#legal-policy" aria-haspopup="dialog">положением об обработке персональных данных</a>.</span>
              <span class="en">I confirm that I have read the <a class="legal-document-link" href="#legal-policy" aria-haspopup="dialog">Personal Data Processing Regulations</a>.</span>
            </label>
          </fieldset>
          <div data-contact-captcha>
            <div data-captcha-widget></div>
            <p data-captcha-status role="status" aria-live="polite"></p>
            <button type="button" data-captcha-retry hidden>
              <span class="ru">Загрузить проверку ещё раз</span><span class="en">Reload verification</span>
            </button>
          </div>
          <p role="status" aria-live="polite" data-contact-status></p>
          <button class="btn btn-fill" type="submit"><span class="ru">Отправить заявку</span><span class="en">Send enquiry</span> <span aria-hidden="true">↗</span></button><button class="copy-button" id="copy" type="button"><span class="ru">Скопировать запрос для мессенджера</span><span class="en">Copy enquiry for a messenger</span></button><p class="form-status" id="form-status" role="status" aria-live="polite"></p><textarea id="copy-fallback" class="copy-fallback" rows="6" readonly hidden aria-label="Текст запроса / Enquiry text"></textarea><noscript><p><span class="ru">Для отправки включите JavaScript или напишите по контактам рядом.</span>
            <span class="en">Enable JavaScript to send your enquiry, or use the contact links.</span></p></noscript></form></div></section>
  </main>
  <footer class="footer"><div class="wrap"><span>© <span class="ru">Михаил Труфанов · портфолио сайтов</span><span class="en">Mikhail Trufanov · website portfolio</span></span><span class="mono">+7 924 234 02 77 · m.trufanov@hmedia.pro</span></div>
    <div class="wrap legal-footer">
      <div class="legal-footer-links">
        <a class="legal-document-link" href="#legal-consent" aria-haspopup="dialog"><span class="ru">Согласие на обработку персональных данных</span><span class="en">Consent to the Processing of Personal Data</span></a>
        <a class="legal-document-link" href="#legal-policy" aria-haspopup="dialog"><span class="ru">Положение об обработке персональных данных</span><span class="en">Personal Data Processing Regulations</span></a>
        <a class="legal-document-link" href="#legal-cookies" aria-haspopup="dialog"><span class="ru">Файлы cookie</span><span class="en">Cookies</span></a>
      </div>
    </div>
  </footer>
  <dialog class="dialog" id="work-dialog" aria-labelledby="dialog-title"><div class="dialog-top"><span class="eyebrow"><span class="ru">Проект</span><span class="en">Project</span></span><button class="dialog-close" type="button" aria-label="Закрыть">×</button></div><div class="dialog-inner"><h2 id="dialog-title"></h2><div class="dialog-meta" id="dialog-meta"></div><div class="dialog-gallery" id="dialog-gallery"></div><div class="dialog-text" id="dialog-text"></div><a class="btn btn-fill" href="#contact" id="dialog-cta"><span class="ru">Обсудить проект</span><span class="en">Discuss a project</span> ↗</a></div></dialog>
  <script id="works-data" type="application/json">__WORKS_JSON__</script>
  <script>
  (()=>{'use strict';
    const works=JSON.parse(document.getElementById('works-data').textContent),root=document.documentElement,grid=document.getElementById('works-grid'),dialog=document.getElementById('work-dialog');
    const lang=()=>root.dataset.lang||'ru',tr=(ru,en)=>lang()==='ru'?ru:en,t=(o)=>o[lang()]||o.ru||'';
    const el=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt!==undefined)n.textContent=txt;return n};
    const action=(label,cls,handler)=>{const b=el('button',cls,label);b.type='button';b.addEventListener('click',handler);return b};
    let active=null,lastFocus=null;
    function renderWorkText(work) {
      const container = document.getElementById('dialog-text');
      const copy = t(work.body);
      const label = work.caseLink ? t(work.caseLink.label) : '';
      const hasCaseLink = label && copy.endsWith(label);
      container.replaceChildren();
      if (work.bodyIntro) container.append(el('p', '', t(work.bodyIntro)));
      if (work.bodyHeading) container.append(el('h3', '', t(work.bodyHeading)));
      container.append(hasCaseLink ? copy.slice(0, -label.length) : copy);
      if (!hasCaseLink) return;
      const link = el('a', '', label);
      link.href = work.caseLink.href;
      container.append(link);
    }
    function openWork(work){active=work;if(!dialog.open)lastFocus=document.activeElement;document.getElementById('dialog-title').textContent=t(work.detailTitle || work.title);document.getElementById('dialog-meta').textContent=[t(work.type),t(work.time)].filter(Boolean).join(' · ');renderWorkText(work);const gallery=document.getElementById('dialog-gallery');gallery.replaceChildren();work.images.forEach((src,i)=>{const img=el('img');img.src=src;img.alt=t(work.title)+' — '+tr('изображение ','image ')+(i+1);img.loading='lazy';gallery.append(img)});if(!dialog.open)dialog.showModal();document.body.classList.add('modal-open');dialog.scrollTop=0}
    function closeWork(){dialog.close();document.body.classList.remove('modal-open');active=null;if(lastFocus)lastFocus.focus()}
    dialog.querySelector('.dialog-close').addEventListener('click',closeWork);dialog.addEventListener('close',()=>{document.body.classList.remove('modal-open');active=null;if(lastFocus)lastFocus.focus()});dialog.addEventListener('click',e=>{if(e.target===dialog)closeWork()});document.getElementById('dialog-cta').addEventListener('click',closeWork);
    function renderWorks(){grid.replaceChildren();works.forEach((work,i)=>{const card=el('article','work-card'),browser=el('div','browser'),bar=el('div','browser-bar');for(let j=0;j<3;j++)bar.append(el('i'));bar.append(el('small','',work.slug));const view=el('div','browser-view'),img=el('img');img.src=work.cover || work.images[0];img.alt=t(work.title);img.loading=i<3?'eager':'lazy';view.append(img);browser.append(bar,view);const body=el('div','card-body'),h=el('h3','',t(work.title)),meta=el('div','card-meta',[t(work.type),t(work.time)].filter(Boolean).join(' · ')),summary=el('p','card-summary',t(work.summary)),actions=el('div','card-actions');actions.append(action(tr('Подробнее','View project'),'btn',()=>openWork(work)));const link=el('a','text-link',tr('Обсудить проект →','Discuss a project →'));link.href='#contact';actions.append(link);body.append(h,meta,summary,actions);card.append(browser,body);grid.append(card);if((i+1)%6===0 && i<works.length-1){const cta=el('div','grid-cta'),title=el('strong','',tr('Узнали свою задачу? Расскажите — подскажу решение','See a familiar challenge? Tell me about it'));const a=el('a','btn',tr('Обсудить →','Let’s talk →'));a.href='#contact';cta.append(title,a);grid.append(cta)}})}
    function renderReel(){const reel=document.getElementById('hero-reel');reel.replaceChildren();const selected=works.filter(x=>x.images.length);[...selected,...selected].forEach((work,i)=>{const img=el('img');img.src=work.cover || work.images[0];img.alt=i<selected.length?t(work.title):'';img.loading=i<4?'eager':'lazy';if(i>=selected.length)img.setAttribute('aria-hidden','true');reel.append(img)})}
    const steps=[{ru:['Задача','Выясняем, какую задачу должен решить сайт.'],en:['Brief','Define what the website needs to achieve.']},{ru:['Проработка проекта','Собираем структуру, содержание и сценарии.'],en:['Project planning','Shape the structure, content and user journeys.']},{ru:['Дизайн','Создаём визуальный язык и макеты страниц.'],en:['Design','Create the visual direction and page layouts.']},{ru:['Разработка','Превращаем макеты в работающий сайт.'],en:['Development','Build the working website.']},{ru:['Тестирование','Проверяем страницы, устройства и формы.'],en:['Testing','Check pages, devices and forms.']},{ru:['Запуск','Публикуем сайт и проверяем его после выхода.'],en:['Launch','Publish and verify the live website.']}];
    function renderSteps(){const wrap=document.getElementById('steps');wrap.replaceChildren();steps.forEach((step,i)=>{const box=el('div','step');box.append(el('div','step-num mono',String(i+1).padStart(2,'0')),el('h3','',step[lang()][0]),el('p','',step[lang()][1]));wrap.append(box)})}
    function updateLanguageContent() {
      document.querySelectorAll('option[data-' + lang() + ']').forEach(option => {
        option.textContent = option.dataset[lang()];
      });
      document.getElementById('name').placeholder = tr('Как к вам обращаться', 'What should I call you?');
      document.getElementById('task').placeholder = tr('Что предлагаете, кому и что должен делать сайт?', 'What do you offer, who is it for, and what should the website do?');
      renderWorks();
      renderReel();
      renderSteps();
      if (active) openWork(active);
    }
    new MutationObserver(updateLanguageContent).observe(root, { attributeFilter: ['lang'] });
    updateLanguageContent();
    const header=document.querySelector('header'),burger=header.querySelector('.burger');function menu(open){header.classList.toggle('menu-open',open);burger.setAttribute('aria-expanded',String(open))}burger.addEventListener('click',()=>menu(!header.classList.contains('menu-open')));header.querySelectorAll('.menu a').forEach(a=>a.addEventListener('click',()=>menu(false)));document.addEventListener('keydown',e=>{if(e.key==='Escape')menu(false)});
    const status=document.getElementById('form-status'),fallback=document.getElementById('copy-fallback');function draft(){const name=document.getElementById('name').value.trim(),contact=document.getElementById('enquiry-contact').value.trim(),task=document.getElementById('task').value.trim(),type=document.getElementById('package').selectedOptions[0].textContent;return [tr('Здравствуйте, Михаил!','Hello Mikhail!'),name?tr('Меня зовут ','My name is ')+name+'.':'',tr('Интересует: ','Website type: ')+type,contact?tr('Контакт: ','Contact: ')+contact:'',task?tr('Задача: ','Goal: ')+task:''].filter(Boolean).join('\n\n')}
    document.getElementById('copy').addEventListener('click',async()=>{const value=draft();try{if(!navigator.clipboard||!isSecureContext)throw Error();await navigator.clipboard.writeText(value);fallback.hidden=true;status.textContent=tr('Запрос скопирован. Вставьте его в сообщение.','Enquiry copied. Paste it into a message.')}catch(_){fallback.hidden=false;fallback.value=value;fallback.focus();fallback.select();status.textContent=tr('Текст выделен ниже. Скопируйте его и отправьте удобным способом.','The text below is selected. Copy and send it.')}});
  })();
  </script>
</body>
</html>'''


def css_rules(css: str):
    """Read balanced CSS rules, retaining media-query nesting and source order."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    start = 0
    while start < len(css):
        opening = css.find("{", start)
        if opening < 0:
            break
        depth, end, quote = 1, opening + 1, None
        while end < len(css) and depth:
            char = css[end]
            if quote:
                if char == quote and css[end - 1] != "\\":
                    quote = None
            elif char in ("'", '"'):
                quote = char
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
            end += 1
        yield css[start:opening].strip(), css[opening + 1:end - 1]
        start = end


def header_styles(css: str) -> str:
    result = []
    for selector, body in css_rules(css):
        if selector.startswith("@media") or selector.startswith("@supports"):
            nested = header_styles(body)
            if nested:
                result.append(selector + " {\n" + nested + "\n}")
            continue
        selected = []
        for part in selector.split(","):
            part = part.strip()
            if part in (":root", "body"):
                selected.append("header")
            elif part == "*":
                selected.extend(("header", "header *"))
            elif part.startswith("header"):
                selected.append(part)
            elif re.match(r"\.(?:wrap|nav|brand|menu|nav-right|lang|btn|btn-fill|burger)(?![\w-])", part):
                selected.append("header " + part)
            elif part in ("a", "button", "svg", "img", ":focus-visible", "button:disabled", "*:before", "*:after"):
                selected.append("header " + part)
        if selected:
            result.append(",\n".join(selected) + " {" + body + "}")
    return "\n".join(result)


def sync_header(page: str, source: str) -> str:
    """Use the pricing page as the single source for navigation markup/styles."""
    original_header = re.search(r"<header>.*?</header>", source, re.S).group()
    page = re.sub(r"<header>.*?</header>", lambda _: original_header, page, count=1, flags=re.S)
    # Keep portfolio styles in a lower cascade layer so their shared .btn/.wrap
    # rules cannot change the copied header, including unspecified properties.
    page = page.replace("<style>", "<style>\n@layer portfolio {", 1)
    page = page.replace("</style>", "}\n</style>", 1)
    styles = "\n".join(header_styles(css) for css in re.findall(r"<style[^>]*>(.*?)</style>", source, re.S))
    isolated = '<style id="portfolio-shared-header">\nheader, header :not(svg, svg *) { all: revert; }\n' + styles + "\n</style>\n"
    page = page.replace("</head>", isolated + "</head>", 1)
    # Replace the older portfolio burger handlers with the exact source script.
    page = re.sub(r"    const header=document\.querySelector\('header'\).*?\n", "", page, count=1)
    navigation = re.search(r'<script id="mobile-layout-js">.*?</script>', source, re.S).group()
    faq_route = """<script>
    document.querySelector('header a[href="#faq"]').addEventListener('click', function(event) {
      if (!document.getElementById('faq')) {
        event.preventDefault();
        window.location.href = 'sites_prises.html#faq';
      }
    });
    </script>"""
    page = page.replace("</body>", navigation + "\n" + faq_route + "\n</body>")
    page = page.replace("b.classList.toggle('active',b.dataset.setLang===next)", "{b.classList.toggle('active',b.dataset.setLang===next);b.setAttribute('aria-pressed',String(b.dataset.setLang===next))}")
    return page


def main() -> None:
    works = build_works()
    data = json.dumps(works, ensure_ascii=False).replace("</", "<\\/")
    source = (ROOT / "sites_prises.html").read_text(encoding="utf-8")
    brand = re.search(r'<a class="brand".*?(<svg.*?</svg>)', source, re.S)
    if not brand:
        raise ValueError("Brand logo was not found in sites_prises.html")
    page = PAGE.replace("__WORKS_JSON__", data).replace("__BRAND_SVG__", brand.group(1))
    OUTPUT.write_text(sync_header(page, source), encoding="utf-8")
    print(f"Built {OUTPUT.name} with {len(works)} works")


if __name__ == "__main__":
    main()
