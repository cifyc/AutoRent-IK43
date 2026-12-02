# AutoRent — лабораторні роботи №5–6

**Смакота Іван, Перець Єгор, ІК-43.** Навчальний вебсервіс оренди авто, модульний моноліт: React/TypeScript → Django REST Framework → PostgreSQL. Версія 0.2.0. Історія попередніх лабораторних збережена в Git.

## Запуск

Docker Desktop / Docker Engine + Compose. У корені:

```bash
docker compose up --build -d
docker compose ps
docker compose exec backend python manage.py createsuperuser
```

Міграції та демонстраційні авто завантажуються під час старту. Вебінтерфейс: http://localhost:5173/ ; API: http://localhost:8000/api/cars/ ; адмінпанель: http://localhost:8000/admin/ . Для виходу `docker compose down` (не додавайте -v, якщо треба зберегти дані). Налаштування Compose призначені виключно для локальної демонстрації.

Без Docker: Python 3.12, Node 22; у backend створити venv, встановити `pip install -r requirements.txt`, виконати `python manage.py migrate`, `python manage.py seed_demo`, `python manage.py runserver`. У frontend: `npm install`, `npm run dev`. SQLite за відсутності DB_HOST використовується лише для ознайомлення; конкурентність перевіряється на PostgreSQL.

## Компоненти

- backend/autorent_core — чисті правила періодів, ціни, переходів станів.
- backend/apps/catalog — картки, пошук, фільтри, автопарк.
- backend/apps/bookings — транзакції, історія, обране, оцінки, аудит і outbox.
- backend/config — налаштування, HTTP/JSON, сесія та CSRF.
- frontend — React UI, Vite proxy та API-клієнт.
- tests — незалежні тести, системні сценарії; backend/apps/bookings/tests*.py — компонентні тести.
- docs — трасування вимог, документація та тестування.

## Сценарій демонстрації

Зареєструватися; вибрати авто та майбутній період; перевірити ціну; погодитись з умовами; створити бронювання; перевірити його в історії. Повторне бронювання на ті самі дати має отримати 409. За 24 години або більше клієнт може скасувати бронювання. Менеджер працює зі статусами, ТО та каталогом; суперкористувач управляє доступом у Django admin. Неповна доба округлюється вгору (49 год → 3 доби; 1200 × 3 = 3600 грн). Застава окремо.

## API

GET /api/session/ (CSRF cookie), POST /api/register/, /api/login/, /api/logout/; GET /api/cars/ (city, category, search, min_price, max_price, starts_at, ends_at); GET /api/cars/{id}/quote/ (starts_at, ends_at); POST /api/bookings/ (car_id, starts_at, ends_at, terms_accepted); GET /api/bookings/my/; POST /api/bookings/{id}/cancel/, /activate/, /complete/, /manager-cancel/, /review/; GET /api/favorites/, POST/DELETE /api/favorites/{id}/; POST /api/maintenance/; GET /api/health/. Для змін потрібні cookie сесії та X-CSRFToken; дати — ISO 8601 з часовим поясом.

## Перевірки

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend python manage.py test apps --verbosity 2
docker compose exec frontend npm run build
```

Автоматичні прогони: [GitHub Actions](https://github.com/cifyc/AutoRent-IK43/actions). Матриця: [docs/REQUIREMENTS_TRACE.md](docs/REQUIREMENTS_TRACE.md). Результати та відсоток покриття слід брати з фактичного прогону, а не з очікуваних значень.

## Email та аудит

`docker compose exec backend python manage.py send_outbox` друкує email у консоль локально. Для реальної доставки налаштувати EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend, EMAIL_HOST/PORT/HOST_USER/HOST_PASSWORD/USE_TLS та DEFAULT_FROM_EMAIL у середовищі backend. Запуск за розкладом потребує окремої конфігурації. `python manage.py prune_audit` видаляє записи старші 90 днів; запускати щодня. Не передавати паролі чи секрети в Git.

## Межі

Функціональні сценарії реалізовані на рівні навчального коду; повнота перевіряється тестами. Місячну доступність, p95 під 100 сесіями, 1000 авто/10 000 акаунтів, production HTTPS, повну WCAG 2.2 AA, відновлення з резервної копії та останні дві версії кожного браузера не можна вважати підтвердженими без окремих вимірювань. SQLite не гарантує row locking. Реальна доставка email та production deployment потребують зовнішньої конфігурації.
