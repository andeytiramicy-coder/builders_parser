from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"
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

REQUEST_DELAY_MIN = 1.5
REQUEST_DELAY_MAX = 3.5
MAX_PAGES_PER_QUERY = 25
