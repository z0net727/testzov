# ДелоЗнаний — Backend (SQLite + Python)

## Структура файлов

```
backend/
├── database.py      — работа с SQLite (пользователи, сессии)
├── server.py        — HTTP API сервер (без зависимостей)
├── index.html       — фронтенд (подключён к API)
└── deloknany.db     — файл базы данных (создаётся автоматически)
```

## Запуск

### 1. Запустить сервер

```bash
cd backend
python server.py
```

Сервер запустится на `http://localhost:8000`

### 2. Открыть сайт

Откройте `index.html` в браузере (двойной клик по файлу).

> ⚠️ Важно: сервер должен быть запущен, иначе вход/регистрация не будут работать.

---

## API эндпоинты

| Метод | Путь            | Описание                        |
|-------|-----------------|---------------------------------|
| POST  | /api/register   | Регистрация нового пользователя |
| POST  | /api/login      | Вход (возвращает токен)         |
| POST  | /api/logout     | Выход (удаляет сессию из БД)    |
| GET   | /api/me         | Текущий пользователь по токену  |
| GET   | /api/users      | Все пользователи (без паролей)  |
| GET   | /api/stats      | Статистика базы данных          |

---

## Примеры запросов (curl)

```bash
# Регистрация
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Арсений","email":"a@test.ru","password":"1234"}'

# Вход
curl -X POST http://localhost:8000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"a@test.ru","password":"1234"}'

# Текущий пользователь (вставьте токен из ответа login)
curl http://localhost:8000/api/me \
  -H "Authorization: Bearer ВАШ_ТОКЕН"

# Статистика
curl http://localhost:8000/api/stats
```

---

## База данных

SQLite-файл `deloknany.db` создаётся автоматически при первом запуске.

**Таблицы:**

- `users` — id, name, email, password (SHA-256), created_at
- `sessions` — token, user_id, created_at

Посмотреть содержимое можно через [DB Browser for SQLite](https://sqlitebrowser.org/) или командой:
```bash
sqlite3 deloknany.db "SELECT id, name, email, created_at FROM users;"
```
