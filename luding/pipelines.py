class CleanWinePipeline:
    """
    Пайплайн для нормализации данных карточки вина:
    - Availability: schema.org URI → «в наличии» / «нет в наличии»
    - Volume: объём в мл (int), строка вида «750 ml»
    - Price: округление до 2 знаков
    - Vintage: приведение к int (или None)
    """

    AVAILABILITY_MAP = {
        "instock": "в наличии",
        "outofstock": "нет в наличии",
        "preorder": "предзаказ",
        "discontinued": "снят с продажи",
    }

    def process_item(self, item):
        # --- Наличие ---
        raw_avail = item.get("availability", "")
        # schema.org URL → берём последнюю часть пути
        if "/" in raw_avail:
            raw_avail = raw_avail.rstrip("/").rsplit("/", 1)[-1]
        item["availability"] = self.AVAILABILITY_MAP.get(raw_avail.lower(), raw_avail)

        # --- Цена ---
        try:
            item["price"] = round(float(item["price"]), 2)
        except (TypeError, ValueError):
            item["price"] = None

        # --- Винтаж ---
        try:
            v = int(item["vintage"])
            item["vintage"] = v if 1800 <= v <= 2100 else None
        except (TypeError, ValueError):
            item["vintage"] = None

        # --- Объём → ml ---
        vol = item.get("volume")
        if vol:
            item["volume"] = self._normalize_volume(vol)

        # --- Количество ---
        try:
            item["quantity"] = int(item["quantity"])
        except (TypeError, ValueError):
            item["quantity"] = None

        return item

    @staticmethod
    def _normalize_volume(raw: str) -> str:
        """Приводит «0.75», «0,75», «750» → «750 ml»; «1.5» → «1500 ml»."""
        import re

        raw = str(raw).replace(",", ".").strip()
        m = re.search(r"(\d+(?:\.\d+)?)", raw)
        if not m:
            return raw
        val = float(m.group(1))
        # Если число < 10 — считаем, что это литры
        if val < 10:
            val = val * 1000
        return f"{int(val)} ml"
