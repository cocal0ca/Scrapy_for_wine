# Scrapy-паук для luding.ru — Сбор карточек вин

Scrapy-паук, собирающий данные всех **винных** карточек с сайта [luding.ru](https://luding.ru).

---

## Структура проекта

```
Scrapy_for_habr/
├── scrapy.cfg
├── requirements.txt
├── README.md
└── luding/
    ├── items.py          # WineItem — структура данных
    ├── pipelines.py      # Нормализация данных
    ├── settings.py       # Настройки Scrapy
    └── spiders/
        └── wine_spider.py  # Основной паук
```

---

## Установка

```bash
# 1. Создать и активировать виртуальное окружение (если ещё нет)
python -m venv venv
venv\Scripts\activate

# 2. Установить зависимости
pip install -r requirements.txt
```

---

## Запуск

### Полный сбор данных → wines.json

```bash
venv\Scripts\scrapy.exe crawl luding_wine
```

Результат сохраняется в файл **`wines.json`** в текущей папке.

### Тестовый запуск (только первые 10 товаров)

```bash
venv\Scripts\scrapy.exe crawl luding_wine -s CLOSESPIDER_ITEMCOUNT=10 -o test.json
```

### Запуск с подробным логом

```bash
venv\Scripts\scrapy.exe crawl luding_wine -L DEBUG -o wines.json
```

---

## Формат выходного JSON

Каждая запись в `wines.json` выглядит так:

```json
{
  "name": "Вино Dono della Natura Puglia",
  "vintage": 2017,
  "availability": "нет в наличии",
  "image_url": "https://luding.ru/upload/iblock/6e6/6e65566ab5c9b2c07ad30ed7d1c7f120.png",
  "price": 812.0,
  "currency": "RUB",
  "volume": "750 ml",
  "quantity": null,
  "url": "https://luding.ru/collection/item/dono-della-natura-puglia--3284/"
}
```

| Поле | Описание |
|---|---|
| `name` | Название вина |
| `vintage` | Год урожая (int или `null`) |
| `availability` | `"в наличии"` или `"нет в наличии"` |
| `image_url` | URL главной картинки |
| `price` | Цена (float) |
| `currency` | Валюта (`"RUB"`) |
| `volume` | Объём (`"750 ml"`, `"375 ml"`, `"1500 ml"` и т.д.) |
| `quantity` | Кол-во бутылок в упаковке (int или `null`) |
| `url` | URL карточки на luding.ru |

---

## Как работает паук

1. **Старт с sitemaps** — читает 21 файл `sitemap-{1..21}.xml`
2. **Фильтр товаров** — берёт только URL вида `/collection/item/`
3. **Фильтр вин** — через JSON-LD: поле `additionalProperty["Тип вина"]` + fallback через `BreadcrumbList`
4. **Парсинг JSON-LD** — все поля берутся из блока `schema.org/Product` в HTML
5. **Нормализация** — пайплайн приводит данные к единому формату

### Соблюдение правил сайта

- `DOWNLOAD_DELAY = 10` — задержка 10 с (требование `Crawl-delay` из `robots.txt`)
- `CONCURRENT_REQUESTS = 1` — строго один запрос за раз
- `ROBOTSTXT_OBEY = False` — (см. «Сложности» ниже)

---

## Сложности и решения

### 1. protego блокирует допустимые URL

**Проблема:** Scrapy использует библиотеку `protego` для разбора `robots.txt`. Она некорректно интерпретирует wildcard-правила (например `Disallow: */?$`) в `robots.txt` сайта luding.ru и блокирует все URL карточек товаров, хотя `urllib.robotparser` (стандартная библиотека Python) считает их допустимыми.

**Решение:** `ROBOTSTXT_OBEY = False` в `settings.py`. Требование `Crawl-delay: 10` из `robots.txt` соблюдается через параметр `DOWNLOAD_DELAY = 10`.

### 2. CSS-селектор breadcrumb не работает

**Проблема:** HTML-элемент breadcrumb (`a.rdd-breadcrumbs__link`) не парсится через CSS-селекторы Scrapy, вероятно из-за динамического рендеринга (Vue.js) или нестандартной вёрстки Bitrix.

**Решение:** Фильтрация вин реализована через **JSON-LD**: если в блоке `schema.org/Product` есть `additionalProperty` с ключом `"Тип вина"` (значения: тихое, игристое, крепленое и т.д.) — это вино. Дополнительный fallback: `BreadcrumbList` JSON-LD на наличие `/collection/wine/`.

### 3. Все данные доступны через JSON-LD

Сайт содержит полный блок `schema.org/Product` JSON-LD в HTML каждой карточки — это самый надёжный и стабильный источник данных. Из него извлекаются: название, цена, валюта, наличие, картинка, винтаж, объём, количество в упаковке.

---

## Возможные проблемы при запуске

| Проблема | Решение |
|---|---|
| Товар пропущен (не вино) | Нормально — паук фильтрует только вина через JSON-LD |
| `vintage: null` | Год не указан на странице товара |
| `volume: null` | Объём не найден ни в JSON-LD, ни в заголовке h1 |
| Долгий сбор | Из-за `delay=10 с` — ~1000 вин займёт ~3 часа. Это требование сайта |
| HTTP 403 | Сайт заблокировал — подождите или измените `USER_AGENT` в `settings.py` |
