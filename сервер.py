"""
server.py — HTTP API сервер на стандартной библиотеке Python (без зависимостей).
Имитирует REST API в стиле FastAPI.

Запуск:  python server.py
По умолчанию: http://localhost:8000

Эндпоинты:
  POST /api/register   — регистрация
  POST /api/login      — вход
  POST /api/logout     — выход
  GET  /api/me         — текущий пользователь
  GET  /api/users      — все пользователи (для отладки)
  GET  /api/stats      — статистика БД
"""

import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

import database as db


# ─────────────────────────────────────────────
#  ХЕЛПЕРЫ
# ─────────────────────────────────────────────

def json_response(handler, status: int, data: dict):
    body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    # CORS — разрешаем запросы с фронтенда (открытый HTML-файл)
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.end_headers()
    handler.wfile.write(body)


def read_body(handler) -> dict:
    """Читает JSON тело запроса."""
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return {}


def get_token(handler) -> str:
    """Извлекает Bearer-токен из заголовка Authorization."""
    auth = handler.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    return ""


def validate(data: dict, rules: dict) -> list[str]:
    """
    Простая валидация полей.
    rules = { "field": ("min_len", "label") }
    Возвращает список ошибок.
    """
    errors = []
    for field, (min_len, label) in rules.items():
        val = str(data.get(field, "")).strip()
        if len(val) < min_len:
            errors.append(f'Поле «{label}» слишком короткое (минимум {min_len} символа).')
    if "email" in data:
        email = str(data.get("email", "")).strip()
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Некорректный формат e-mail.")
    return errors


# ─────────────────────────────────────────────
#  РОУТЕР
# ─────────────────────────────────────────────

class APIHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Красивый лог вместо стандартного
        print(f"  {self.command} {self.path}  →  {args[0]}")

    # ── OPTIONS (preflight CORS) ──────────────
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    # ── GET ───────────────────────────────────
    def do_GET(self):
        path = urlparse(self.path).path

        # GET /api/me — текущий пользователь по токену
        if path == "/api/me":
            token = get_token(self)
            user = db.get_user_by_token(token)
            if not user:
                return json_response(self, 401, {"error": "Не авторизован. Войдите в аккаунт."})
            return json_response(self, 200, {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "created_at": user["created_at"]
            })

        # GET /api/users — список всех пользователей (без паролей)
        elif path == "/api/users":
            users = db.get_all_users()
            return json_response(self, 200, {"users": users, "total": len(users)})

        # GET /api/stats — статистика базы
        elif path == "/api/stats":
            return json_response(self, 200, db.db_stats())

        else:
            json_response(self, 404, {"error": f"Маршрут {path} не найден."})

    # ── POST ──────────────────────────────────
    def do_POST(self):
        path = urlparse(self.path).path
        body = read_body(self)

        # ── POST /api/register ────────────────
        if path == "/api/register":
            errors = validate(body, {
                "name":     (2,  "Имя"),
                "email":    (5,  "E-mail"),
                "password": (4,  "Пароль"),
            })
            if errors:
                return json_response(self, 400, {"error": errors[0]})

            user = db.create_user(
                name=body["name"],
                email=body["email"],
                password=body["password"]
            )
            if user is None:
                return json_response(self, 409, {
                    "error": "Этот e-mail уже зарегистрирован. Войдите через вкладку «Вход»."
                })

            token = db.create_session(user["id"])
            print(f"  [+] Новый пользователь: {user['email']}")
            return json_response(self, 201, {
                "message": "Регистрация прошла успешно!",
                "token": token,
                "user": user
            })

        # ── POST /api/login ───────────────────
        elif path == "/api/login":
            email = str(body.get("email", "")).strip().lower()
            password = str(body.get("password", ""))

            if not email or not password:
                return json_response(self, 400, {"error": "Введите e-mail и пароль."})

            row = db.get_user_by_email(email)
            if not row or not db.verify_password(password, row["password"]):
                return json_response(self, 401, {
                    "error": "Неверный e-mail или пароль."
                })

            token = db.create_session(row["id"])
            print(f"  [→] Вход: {email}")
            return json_response(self, 200, {
                "message": "Вход выполнен.",
                "token": token,
                "user": {
                    "id": row["id"],
                    "name": row["name"],
                    "email": row["email"]
                }
            })

        # ── POST /api/logout ──────────────────
        elif path == "/api/logout":
            token = get_token(self)
            if token:
                db.delete_session(token)
            return json_response(self, 200, {"message": "Вы вышли из аккаунта."})

        else:
            json_response(self, 404, {"error": f"Маршрут {path} не найден."})


# ─────────────────────────────────────────────
#  ЗАПУСК
# ─────────────────────────────────────────────

def main():
    host = "localhost"
    port = 8000

    print("=" * 50)
    print("  ДелоЗнаний — API сервер")
    print("=" * 50)

    db.init_db()

    server = HTTPServer((host, port), APIHandler)
    print(f"\n  Сервер запущен: http://{host}:{port}")
    print("  Нажмите Ctrl+C для остановки.\n")
    print("  Доступные эндпоинты:")
    print("    POST  /api/register  — регистрация")
    print("    POST  /api/login     — вход")
    print("    POST  /api/logout    — выход")
    print("    GET   /api/me        — текущий пользователь")
    print("    GET   /api/users     — все пользователи")
    print("    GET   /api/stats     — статистика БД")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Сервер остановлен.")
        sys.exit(0)


if __name__ == "__main__":
    main()
