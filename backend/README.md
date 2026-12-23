# Country Club — backend

Django + Django REST Framework API for the Country Club property platform.
Session authentication (cookies + CSRF), SQLite by default.

## Setup

```bash
poetry install
cp .env.example .env
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
poetry run python manage.py runserver
poetry run python manage.py test
```

## Apps

| App | Responsibility |
| --- | --- |
| `accounts` | Custom email-based user, registration, session login, profile |
| `properties` | Properties, amenities, gallery images, public catalogue |
| `bookings` | Reservations, availability, booking lifecycle (`services.py` holds the rules) |
| `reviews` | Verified guest reviews with staff moderation |
| `common` | Shared base model, validators, permissions, upload helpers |

## API

`GET` endpoints marked **public** need no login. Anonymous access to anything
else returns `403`. Lists are paginated (`?page=`, 20 per page).

### Accounts — `/api/accounts/`

| Method | Path | Access | Notes |
| --- | --- | --- | --- |
| GET | `csrf/` | public | Returns `{"csrfToken": ...}` and sets the CSRF cookie |
| POST | `register/` | public | Throttled; email unique case-insensitively |
| POST | `login/` | public | CSRF required; throttled; generic error message |
| POST | `logout/` | user | |
| GET, PATCH | `profile/` | user | Multipart accepted for `profile_image` |
| POST | `change-password/` | user | Keeps the current session; other sessions are signed out |

### Properties — `/api/properties/`

| Method | Path | Access | Notes |
| --- | --- | --- | --- |
| GET | `` | public | Filters: `property_type`, `min_price`, `max_price`, `guests`, `featured=true\|false`, `search`, `check_in`+`check_out` (only free properties), `ordering` |
| GET | `<slug>/` | public | Includes amenities, gallery, `average_rating`, `review_count` |
| POST, PATCH, DELETE | `` / `<slug>/` | staff | `slug` is generated and stays stable; deleting a booked property returns 409 |
| GET / POST / PATCH / DELETE | `amenities/` | read public, write staff | |
| GET / POST / PATCH / DELETE | `<slug>/images/` | read public, write staff | One primary image per property; limited by `MAX_GALLERY_IMAGES` |

Non-staff users only see properties with `is_available=True`.

### Bookings — `/api/bookings/`

| Method | Path | Access | Notes |
| --- | --- | --- | --- |
| GET | `availability/?property=<slug>&check_in=&check_out=&guests=` | public | Availability + price quote (advisory) |
| POST | `` | user | Body: `property` (slug), `check_in`, `check_out`, `guests`, `special_requests`. Price and owner are computed server-side |
| GET | `` / `<id>/` | user | Own bookings only; staff see all. `?status=` filter |
| POST | `<id>/cancel/` | owner (before check-in) or staff | |
| POST | `<id>/confirm/` | staff | pending → confirmed |
| POST | `<id>/complete/` | staff | confirmed → completed, on/after check-out |

Rules: a stay occupies the nights `[check_in, check_out)`; same-day turnover is
allowed; pending and confirmed bookings block dates; maximum stay is
`BOOKING_MAX_NIGHTS`. Bookings are never edited — cancel and rebook.
Errors: `400` invalid input, `409` dates taken / action not allowed in the
current state.

### Reviews — `/api/reviews/`

| Method | Path | Access | Notes |
| --- | --- | --- | --- |
| GET | `` / `<id>/` | public | Approved reviews; `?property=<slug>`. Owners also see their own pending ones, staff see all |
| GET | `mine/` | user | Own reviews in every state |
| POST | `` | user | Requires a **completed stay** at that property; one review per property. Starts unapproved |
| PATCH | `<id>/` | owner | Editing resets approval |
| DELETE | `<id>/` | owner or staff | |
| POST | `<id>/approve/`, `<id>/reject/` | staff | |

Reviews never expose the reviewer's email; the author appears as e.g. `Mina G.`.

## Frontend (React) integration

Authentication is cookie-based, and the CSRF cookie is `HttpOnly`, so
JavaScript cannot read it. Instead:

1. `GET /api/accounts/csrf/` once on app start; keep `csrfToken` in memory.
2. Send it as the `X-CSRFToken` header on every `POST`/`PATCH`/`DELETE`
   (including login), with `credentials: "include"`.
3. For local development use a Vite proxy so the browser stays on one origin:

```js
// vite.config.js
export default { server: { proxy: { "/api": "http://localhost:8000", "/media": "http://localhost:8000" } } }
```

`CSRF_TRUSTED_ORIGINS` already lists the Vite dev origin. If you would rather
call the API cross-origin, add `django-cors-headers` with exact origins and
`CORS_ALLOW_CREDENTIALS = True` (never a wildcard).

## Production checklist

- `DJANGO_DEBUG=False`, real `DJANGO_ALLOWED_HOSTS`, a fresh `DJANGO_SECRET_KEY`.
- Serve over HTTPS, then enable `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`,
  `SECURE_SSL_REDIRECT`, and (once every hostname is on HTTPS) `SECURE_HSTS_SECONDS`.
  Update `CSRF_TRUSTED_ORIGINS` to your real `https://` origins.
- Use a **shared cache** (e.g. Redis) so throttle counters work across workers.
- Prefer PostgreSQL for production. The booking service locks the property row
  with `select_for_update()` there; on SQLite it relies on `transaction_mode = IMMEDIATE`.
- Serve `/media/` from your web server or object storage (Django only serves it when `DEBUG=True`).
- Run `python manage.py check --deploy`.
- Never commit `.env`, `db.sqlite3` or uploaded media.

## Deployment (security)

- Run Caddy (`config/Caddyfile`) in front, with Next.js on 3000 and Django on
  127.0.0.1:8000. Never expose ports 3000 or 8000 publicly.
- Copy the settings from `.env.production.example`. Without `DJANGO_NUM_PROXIES=1` all
  visitors share one rate-limit bucket. With it set and no proxy in front,
  rate limits can be spoofed.
- Set `HSTS=true` for the Next.js app once HTTPS works.
- Rate-limit counters use the per-process cache. Use a shared cache (Redis) when
  running more than one worker.
