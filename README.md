# REST API для сайта объявлений (aiohttp)

Учебный проект: сервис объявлений, переписанный с Flask на aiohttp.
Асинхронная работа с БД через SQLAlchemy (aiosqlite), база SQLite.

## Поля объявления

| Поле | Описание |
|------|----------|
| id | идентификатор |
| title | заголовок (обязательное) |
| description | описание |
| owner | владелец (обязательное) |
| created_at | дата создания, ставится автоматически |

## Установка и запуск

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Сервер запускается на http://localhost:8080.
Таблицы создаются автоматически при старте, файл базы `ads.db` появится в папке проекта.

## Эндпоинты

| Метод | URL | Описание | Успешный ответ |
|-------|-----|----------|----------------|
| POST | /ads | создать объявление | 201 |
| GET | /ads | список объявлений | 200 |
| GET | /ads/{id} | получить объявление | 200 |
| PATCH | /ads/{id} | изменить объявление (частично) | 200 |
| DELETE | /ads/{id} | удалить объявление | 200 |

Ошибки возвращаются в формате `{"error": "..."}`:
400 — неверный JSON, не хватает обязательных полей или есть лишние поля; 404 — объявление не найдено.

## Примеры запросов

Создание:

```bash
curl -X POST localhost:8080/ads -H "Content-Type: application/json" \
  -d '{"title":"Продам велосипед","description":"Почти новый","owner":"ivan"}'
```

Получение:

```bash
curl localhost:8080/ads/1
```

Редактирование:

```bash
curl -X PATCH localhost:8080/ads/1 -H "Content-Type: application/json" \
  -d '{"title":"Велосипед, скидка"}'
```

Удаление:

```bash
curl -X DELETE localhost:8080/ads/1
```

## Структура проекта

```text
.
├── app.py
├── requirements.txt
└── README.md
```
