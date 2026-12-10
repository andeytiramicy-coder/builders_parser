from config import DB_PATH
from storage import _connect, init_db


def reset_city(city: str = "Ташкент") -> int:
    init_db(DB_PATH)
    with _connect(DB_PATH) as conn:
        cur = conn.execute(
            "DELETE FROM search_progress WHERE city = ?",
            (city,),
        )
        return cur.rowcount


if __name__ == "__main__":
    deleted = reset_city("Ташкент")
    print(f"Сброшено записей прогресса для города Ташкент: {deleted}")
