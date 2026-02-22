import scrapy


class WineItem(scrapy.Item):
    """Карточка вина с luding.ru."""

    # Название вина (без года и объёма, например «Вино Dono della Natura Puglia»)
    name = scrapy.Field()

    # Винтаж — год урожая (int или None)
    vintage = scrapy.Field()

    # Наличие: «в наличии» или «нет в наличии»
    availability = scrapy.Field()

    # URL главной картинки товара
    image_url = scrapy.Field()

    # Цена (float)
    price = scrapy.Field()

    # Валюта (например «RUB»)
    currency = scrapy.Field()

    # Объём бутылки (например «750 ml», «375 ml», «1500 ml»)
    volume = scrapy.Field()

    # Количество бутылок в упаковке / минимальный заказ (int или None)
    quantity = scrapy.Field()

    # URL страницы товара
    url = scrapy.Field()
