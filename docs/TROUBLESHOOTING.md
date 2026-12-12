# Troubleshooting

## Backend does not start

- Confirm Python 3.12 is used.
- Confirm `DATABASE_URL` points to a reachable database.
- Confirm `.env` values do not contain quotes around secrets.
- Run `alembic upgrade head`.

## Frontend cannot reach backend

- Confirm `API_BASE_URL` does not end with an extra slash.
- Confirm the backend is running on the configured host and port.
- Check Windows Firewall rules.
- Use the Settings "Test Connection" button.

## 401 Unauthorized

- Login again and confirm the JWT access token is stored.
- Confirm the backend JWT secret did not change between token creation and validation.
- Confirm the account role is active.

## 403 Forbidden

- The operation requires a super administrator or assigned permission.

## Database migration conflict

- Never mix Alembic migration upgrades with `create_all()` on an unmanaged database.
- Back up the database first.
- Run `alembic upgrade head` against the intended database URL.

## Native DLL or package policy errors

- Use Python 3.12 64-bit.
- Run in an allowed, standard virtual environment.
- Reinstall packages instead of copying system DLLs.
