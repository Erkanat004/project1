import os
import sys

# Определяем корень проекта (папка на уровень выше backend)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_PATH = os.path.join(PROJECT_ROOT, 'antidrug_vko.db')


def main():
    # Переходим в корень проекта, чтобы относительный URL в database.py указывал на правильный путь
    os.chdir(PROJECT_ROOT)

    # Удаляем файл БД, если существует
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Удалён файл БД: {DB_PATH}")
    else:
        print("Файл БД отсутствует, пропускаю удаление.")

    # Создаём заново пустые таблицы
    try:
        from backend.database import init_db
        init_db()
        print("Пустые таблицы успешно созданы.")
    except Exception as exc:
        print("Ошибка при создании таблиц:", exc)
        sys.exit(1)

    print("Готово. База данных очищена и инициализирована заново.")


if __name__ == '__main__':
    main()
