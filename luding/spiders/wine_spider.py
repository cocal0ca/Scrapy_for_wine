"""
Scrapy-паук для сбора карточек вин с сайта luding.ru.

Стратегия:
1. Читает все 21 sitemap-файла → извлекает URL карточек товаров
   по шаблону /collection/item/
2. Для каждой карточки определяет «это вино» через JSON-LD:
   - additionalProperty["Тип вина"] присутствует → вино
   - BreadcrumbList содержит /collection/wine/ → вино
   Если ни одно условие не выполнено — пропускаем
3. Все данные берёт из JSON-LD schema.org/Product, встроенного в HTML
"""

import json
import re
import xml.etree.ElementTree as ET

import scrapy

from luding.items import WineItem

# Количество sitemap-файлов (sitemap-1.xml ... sitemap-21.xml)
SITEMAP_COUNT = 21
SITEMAP_BASE = "https://luding.ru/sitemap-{}.xml"

# Паттерн URL карточки товара
ITEM_URL_RE = re.compile(r"/collection/item/", re.IGNORECASE)

# Паттерн для извлечения объёма из h1 / title
VOLUME_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*[лl]\b", re.IGNORECASE)

# Namespace для sitemap XML
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class LudingWineSpider(scrapy.Spider):
    name = "luding_wine"
    allowed_domains = ["luding.ru"]

    async def start(self):
        """Генерируем запросы ко всем sitemap-файлам."""
        for i in range(1, SITEMAP_COUNT + 1):
            url = SITEMAP_BASE.format(i)
            yield scrapy.Request(
                url,
                callback=self.parse_sitemap,
                meta={"sitemap_index": i},
            )

    # ------------------------------------------------------------------
    # Шаг 1: Парсинг sitemap-файла
    # ------------------------------------------------------------------
    def parse_sitemap(self, response):
        """Извлекает URL товаров из sitemap XML и запускает parse_product."""
        try:
            root = ET.fromstring(response.text)
        except ET.ParseError as e:
            self.logger.error(f"XML parse error in {response.url}: {e}")
            return

        urls_found = 0
        for loc_el in root.findall(".//sm:loc", SITEMAP_NS):
            url = (loc_el.text or "").strip()
            if ITEM_URL_RE.search(url):
                urls_found += 1
                yield scrapy.Request(url, callback=self.parse_product)

        self.logger.info(
            f"Sitemap {response.meta['sitemap_index']}: найдено {urls_found} карточек товаров"
        )

    # ------------------------------------------------------------------
    # Шаг 2: Парсинг карточки товара
    # ------------------------------------------------------------------
    def parse_product(self, response):
        """
        Парсит карточку товара:
        - Через JSON-LD определяет, является ли товар вином
        - Извлекает данные из JSON-LD schema.org/Product
        """
        # --- Парсинг JSON-LD Product ---
        product_data = self._extract_jsonld_product(response)
        if product_data is None:
            self.logger.warning(f"JSON-LD Product не найден: {response.url}")
            return

        # --- Фильтр: только вина ---
        # Метод 1: additionalProperty содержит «Тип вина» → это вино
        props = self._parse_additional_properties(
            product_data.get("additionalProperty", [])
        )
        wine_type = props.get("Тип вина", "").lower()
        is_wine = bool(wine_type)  # «тихое», «игристое», «крепленое» и т.д.

        # Метод 2 (fallback): BreadcrumbList JSON-LD содержит /collection/wine/
        if not is_wine:
            is_wine = self._check_breadcrumb_jsonld(response)

        if not is_wine:
            self.logger.debug(f"Пропуск (не вино): {response.url}")
            return

        # --- Название ---
        name = product_data.get("name", "").strip()

        # --- Картинка ---
        image = product_data.get("image", {})
        if isinstance(image, dict):
            image_url = image.get("contentUrl") or image.get("url", "")
        elif isinstance(image, str):
            image_url = image
        else:
            image_url = ""

        # --- Предложение (цена, наличие) ---
        offers = product_data.get("offers", [])
        if isinstance(offers, dict):
            offers = [offers]
        offer = offers[0] if offers else {}

        price = offer.get("price")
        currency = offer.get("priceCurrency", "RUB")
        availability = offer.get("availability", "")

        # (props уже разобраны выше при фильтрации)

        # --- Винтаж ---
        vintage = props.get("Винтаж") or props.get("vintag") or props.get("Vintage")
        if not vintage:
            # Попробуем вытащить год из заголовка h1
            h1 = response.css("h1::text").get("") or response.css("h1 *::text").get("")
            m = re.search(r"\b(19\d{2}|20\d{2})\b", h1)
            vintage = m.group(1) if m else None

        # --- Объём ---
        volume = props.get("Объём") or props.get("Объем")
        if not volume:
            # Ищем в заголовке h1 или title
            h1 = " ".join(response.css("h1 *::text").getall())
            mv = VOLUME_RE.search(h1)
            if mv:
                volume = mv.group(0).strip()
            else:
                # Ищем ссылку вида /collection/wine/volume-0.75/
                vol_link = response.css(
                    "a[href*='/collection/wine/volume-']::attr(href)"
                ).get("")
                m2 = re.search(r"volume-([\d.]+)", vol_link)
                if m2:
                    volume = m2.group(1)

        # --- Количество бутылок в упаковке ---
        quantity = (
            props.get("Количество в упаковке")
            or props.get("Количество бутылок")
            or offer.get("quantity")
        )

        item = WineItem(
            name=name,
            vintage=vintage,
            availability=availability,
            image_url=image_url,
            price=price,
            currency=currency,
            volume=volume,
            quantity=quantity,
            url=response.url,
        )
        yield item

    # ------------------------------------------------------------------
    # Вспомогательные методы
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_jsonld_product(response) -> dict | None:
        """
        Ищет в HTML блоки <script type="application/ld+json"> и возвращает
        первый блок с @type == «Product».
        """
        scripts = response.css('script[type="application/ld+json"]::text').getall()
        for script in scripts:
            try:
                data = json.loads(script)
            except (json.JSONDecodeError, ValueError):
                continue
            if isinstance(data, dict) and data.get("@type") == "Product":
                return data
        return None

    @staticmethod
    def _check_breadcrumb_jsonld(response) -> bool:
        """
        Fallback: проверяет BreadcrumbList JSON-LD на наличие /collection/wine/.
        """
        scripts = response.css('script[type="application/ld+json"]::text').getall()
        for script in scripts:
            try:
                data = json.loads(script)
            except (json.JSONDecodeError, ValueError):
                continue
            if isinstance(data, dict) and data.get("@type") == "BreadcrumbList":
                for element in data.get("itemListElement", []):
                    item_url = element.get("item", "")
                    if "/collection/wine/" in item_url:
                        return True
        return False

    @staticmethod
    def _parse_additional_properties(props: list) -> dict:
        """
        Преобразует список additionalProperty из JSON-LD в словарь.
        [{"@type": "PropertyValue", "name": "Винтаж", "value": "2017"}, ...]
        → {"Винтаж": "2017", ...}
        """
        result = {}
        if not isinstance(props, list):
            return result
        for p in props:
            name = p.get("name", "").strip()
            value = p.get("value", "")
            if name:
                result[name] = value
        return result
