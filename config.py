from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"
EXPORT_DIR = BASE_DIR / "exports"
CSV_PATH = BASE_DIR / "builders.csv"
XLSX_PATH = BASE_DIR / "builders.xlsx"
CHROME_PROFILE_DIR = BASE_DIR / "chrome_profile"

CITIES = [
    # Казахстан
    {"name": "Алматы", "country": "KZ", "domain": "2gis.kz", "slug": "almaty"},
    {"name": "Астана", "country": "KZ", "domain": "2gis.kz", "slug": "astana"},
    {"name": "Шымкент", "country": "KZ", "domain": "2gis.kz", "slug": "shymkent"},
    {"name": "Караганда", "country": "KZ", "domain": "2gis.kz", "slug": "karaganda"},
    {"name": "Актобе", "country": "KZ", "domain": "2gis.kz", "slug": "aktobe"},
    {"name": "Тараз", "country": "KZ", "domain": "2gis.kz", "slug": "taraz"},
    {"name": "Павлодар", "country": "KZ", "domain": "2gis.kz", "slug": "pavlodar"},
    {"name": "Усть-Каменогорск", "country": "KZ", "domain": "2gis.kz", "slug": "ust-kamenogorsk"},
    {"name": "Семей", "country": "KZ", "domain": "2gis.kz", "slug": "semey"},
    {"name": "Атырау", "country": "KZ", "domain": "2gis.kz", "slug": "atyrau"},
    {"name": "Костанай", "country": "KZ", "domain": "2gis.kz", "slug": "kostanay"},
    {"name": "Кызылорда", "country": "KZ", "domain": "2gis.kz", "slug": "kyzylorda"},
    {"name": "Уральск", "country": "KZ", "domain": "2gis.kz", "slug": "uralsk"},
    {"name": "Петропавловск", "country": "KZ", "domain": "2gis.kz", "slug": "petropavlovsk"},
    {"name": "Актау", "country": "KZ", "domain": "2gis.kz", "slug": "aktau"},

    # Узбекистан (рабочий домен 2gis.ru)
    {"name": "Ташкент", "country": "UZ", "domain": "2gis.ru", "slug": "tashkent"},
    {"name": "Самарканд", "country": "UZ", "domain": "2gis.ru", "slug": "samarkand"},
    {"name": "Бухара", "country": "UZ", "domain": "2gis.ru", "slug": "bukhara"},
    {"name": "Наманган", "country": "UZ", "domain": "2gis.ru", "slug": "namangan"},
    {"name": "Андижан", "country": "UZ", "domain": "2gis.ru", "slug": "andijan"},
    {"name": "Фергана", "country": "UZ", "domain": "2gis.ru", "slug": "fergana"},

    # Киргизия
    {"name": "Бишкек", "country": "KG", "domain": "2gis.kg", "slug": "bishkek"},
    {"name": "Ош", "country": "KG", "domain": "2gis.kg", "slug": "osh"},

    # Татарстан
    {"name": "Казань", "country": "RU", "domain": "2gis.ru", "slug": "kazan"},
    {"name": "Набережные Челны", "country": "RU", "domain": "2gis.ru", "slug": "naberezhnye_chelny"},

    # Дальний Восток
    {"name": "Хабаровск", "country": "RU", "domain": "2gis.ru", "slug": "khabarovsk"},
    {"name": "Владивосток", "country": "RU", "domain": "2gis.ru", "slug": "vladivostok"},
    {"name": "Южно-Сахалинск", "country": "RU", "domain": "2gis.ru", "slug": "yuzhno-sakhalinsk"},
    {"name": "Благовещенск", "country": "RU", "domain": "2gis.ru", "slug": "blagoveshchensk"},

    # Сибирь
    {"name": "Новосибирск", "country": "RU", "domain": "2gis.ru", "slug": "novosibirsk"},
    {"name": "Красноярск", "country": "RU", "domain": "2gis.ru", "slug": "krasnoyarsk"},
    {"name": "Иркутск", "country": "RU", "domain": "2gis.ru", "slug": "irkutsk"},
]

SEARCH_QUERIES = [
    "строительная компания",
    "застройщик",
    "генподрядчик",
    "фасадные работы",
    "вентилируемые фасады",
    "навесные фасады",
]

SEARCH_TAGS = SEARCH_QUERIES

_PREFIXES = {"KZ": "+7", "RU": "+7", "UZ": "+998", "KG": "+996"}
TARGETS_2GIS = {}
for _c in CITIES:
    _key = f"{_c['country']}_{_c['domain']}"
    if _key not in TARGETS_2GIS:
        TARGETS_2GIS[_key] = {
            "domain": _c["domain"],
            "phone_prefix": _PREFIXES.get(_c["country"], "+7"),
            "cities": [],
        }
    TARGETS_2GIS[_key]["cities"].append(_c["name"])

TARGETS_YANDEX = {
    "Крым": ["Симферополь", "Севастополь", "Ялта", "Евпатория", "Керчь"],
    "ДНР": ["Донецк", "Мариуполь", "Макеевка"],
    "ЛНР": ["Луганск"],
    "Запорожская обл.": ["Мелитополь", "Бердянск"],
}

STOP_CATEGORY_WORDS = [
    "магазин", "супермаркет", "продукты", "аптека", "кафе", "ресторан",
    "парикмахерская", "салон красоты", "автомойка", "шиномонтаж", "одежда",
]

MIN_DELAY_SEC = 1.5
MAX_DELAY_SEC = 3.5
REQUEST_DELAY_MIN = MIN_DELAY_SEC
REQUEST_DELAY_MAX = MAX_DELAY_SEC
MAX_PAGES_PER_QUERY = 25

SESSION_BATCH_SIZE = 150
SESSION_BREAK_SEC = (120, 240)
