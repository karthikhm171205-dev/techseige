# CareBridge — Authentication and JWT Design (DB-02, DB-03)

> Owner: Vivek. Scope: password hashing, registration/login/current-user
> endpoints, JWT creation and verification, and environment-based secrets.
> Role-based access control and patient resource authorization follow in
> DB-04 through DB-06.

## 1. Components

| Module | Purpose |
| :--- | :--- |
| `backend/auth/passwords.py` | Salted password hashing and verification using Werkzeug's maintained implementation. |
| `backend/auth/tokens.py` | JWT access-token creation, signature/expiry verification and claim validation. |
| `backend/auth/repository.py` | MongoDB `users` collection access (create, find by e-mail, find by ID). |
| `backend/auth/service.py` | Registration validation, login credential checks and active-user lookup. |
| `backend/api/auth.py` | `/api/auth/register`, `/api/auth/login` and `/api/auth/me` HTTP handlers. |

The `users` collection and its unique e-mail index were defined in DB-01.

## 2. Password hashing (DB-02)

- Passwords are hashed with `werkzeug.security.generate_password_hash`, which
  uses a salted, slow key-derivation function. Plain-text passwords are never
  stored or logged.
- `verify_password` uses `check_password_hash` and returns `False` for wrong
  passwords or malformed stored hashes.
- Passwords must be strings between 8 and 1024 characters.
- The stored field is `password_hash`; the users JSON Schema requires at least
  20 characters, which all generated hashes satisfy.

## 3. Authentication endpoints (DB-02)

### POST `/api/auth/register`

Request: `{ "name", "email", "password", "role" }` where `role` is `patient`,
`caregiver`, or `doctor`. Unknown fields are rejected. E-mail is normalized to lowercase.

- `201 Created`: `{ "message", "user_id", "role" }`
- `400 bad_request`: missing/invalid fields, weak password, unknown fields
- `409 conflict`: e-mail already registered

### POST `/api/auth/login`

Request: `{ "email", "password" }`.

- `200 OK`: `{ "message", "token" }` with a signed JWT access token
- `400 bad_request`: missing credentials or JSON body
- `401 unauthorized`: unknown e-mail, wrong password or inactive account

Unknown e-mail and wrong password return the same generic message to avoid
account enumeration.

### GET `/api/auth/me`

Requires `Authorization: Bearer <token>`.

- `200 OK`: `{ "message", "user": { "id", "name", "email", "role" } }`
- `401 unauthorized`: missing, malformed, expired or wrongly signed token, or
  a token whose subject no longer maps to an active user

## 4. JWT lifecycle (DB-03)

- Algorithm: `HS256` (symmetric HMAC).
- Claims: `sub` (user id), `role`, `type` (`access`), `iat` (issued at) and
  `exp` (expiry), all timestamps in UTC seconds.
- Signing secret: `JWT_SECRET_KEY` environment variable. It has no committed
  real value; `.env.example` contains a placeholder only.
- Lifetime: `JWT_ACCESS_TOKEN_EXPIRES` seconds (default `3600`).
- `decode_access_token` verifies the signature, rejects expired tokens, requires
  `sub`, `role`, `type`, `iat` and `exp`, and rejects non-`access` tokens.
- All token failures raise `TokenError`, which the API maps to `401 unauthorized`.
- Tokens are never logged.

## 5. Configuration

| Variable | Required | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `JWT_SECRET_KEY` | Yes | — | JWT signing/verification secret. |
| `JWT_ACCESS_TOKEN_EXPIRES` | No | `3600` | Access-token lifetime in seconds. |

`create_app()` reads these into `app.config`, and the auth endpoints use the
configured values. Tests inject an `AUTH_SERVICE` so no live MongoDB is needed.

## 6. Verification

Environment: Windows, Python 3.14.6, Flask 3.1.3, flask-cors 6.0.5, PyJWT
2.15.1, Werkzeug 3.1.9, pymongo 4.20.2, pytest 9.2.0.

| Check | Command | Result |
| :--- | :--- | :--- |
| Password/JWT/API tests | `backend/.venv/Scripts/python.exe -m pytest -q tests/test_passwords.py tests/test_tokens.py tests/test_auth_api.py` | PASSED (34 tests) |
| Full backend suite | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (53 tests) |
| App factory smoke | `python -c "import sys; sys.path.insert(0, 'backend'); from backend.app import create_app; app = create_app()"` | PASSED |
| Live MongoDB register/login | `python -m database.setup` then call `/api/auth/*` | NOT RUN — no MongoDB server available locally |

## 7. Handoff

- DB-04 (RBAC) and DB-06 (resource guard) should reuse `decode_access_token`
  and the `sub`/`role` claims rather than re-implementing token parsing.
- DB-05 (caregiver authorization/revocation) still needs the
  `caregiver_links` repository and endpoint work.
- Live MongoDB integration for registration/login remains to be verified once
  a MongoDB instance is available.
