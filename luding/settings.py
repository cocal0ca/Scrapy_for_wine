BOT_NAME = "luding"

SPIDER_MODULES = ["luding.spiders"]
NEWSPIDER_MODULE = "luding.spiders"

# ---------------------------------------------------------------------------
# Вежливость к серверу
# ---------------------------------------------------------------------------
# ROBOTSTXT_OBEY отключён: библиотека protego (Scrapy) некорректно блокирует
# допустимые URL из-за wildcard-правил (Disallow: */?$ и т.п.) в robots.txt
# сайта luding.ru. Crawl-delay = 10 соблюдается через DOWNLOAD_DELAY.
ROBOTSTXT_OBEY = False
DOWNLOAD_DELAY = 10
RANDOMIZE_DOWNLOAD_DELAY = True  # задержка = 5..15 с (0.5*..1.5* DOWNLOAD_DELAY)
CONCURRENT_REQUESTS = 1
CONCURRENT_REQUESTS_PER_DOMAIN = 1

# ---------------------------------------------------------------------------
# Заголовки
# ---------------------------------------------------------------------------
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

# ---------------------------------------------------------------------------
# Пайплайны
# ---------------------------------------------------------------------------
ITEM_PIPELINES = {
    "luding.pipelines.CleanWinePipeline": 300,
}

# ---------------------------------------------------------------------------
# Выгрузка в JSON
# ---------------------------------------------------------------------------
FEEDS = {
    "wines.json": {
        "format": "json",
        "encoding": "utf8",
        "overwrite": True,
        "indent": 2,
    }
}

# ---------------------------------------------------------------------------
# Кэш HTTP (ускоряет повторные запуски при отладке)
# ---------------------------------------------------------------------------
# HTTPCACHE_ENABLED = True
# HTTPCACHE_EXPIRATION_SECS = 86400

# ---------------------------------------------------------------------------
# Прочее
# ---------------------------------------------------------------------------
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

# Логировать только важные сообщения
LOG_LEVEL = "INFO"
