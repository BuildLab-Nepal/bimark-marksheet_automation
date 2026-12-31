# Security

## Reporting a vulnerability

Please report it privately through
[GitHub security advisories](https://github.com/BuildLab-Nepal/bimark-marksheet_automation/security/advisories/new),
not in a public issue. Include the steps to reproduce it and what an attacker could
gain. Do not attach real student data.

Fixes are made on `main`; there are no maintained older versions yet.

## Before you go live

- Set your own `DJANGO_SECRET_KEY`. The built-in default is public.
- Set `DJANGO_DEBUG=0` and list your domain in `DJANGO_ALLOWED_HOSTS`.
- Serve the site over HTTPS. Staff type their Gmail App Password into it.
- Do not let the web server publish `backend/media/`. Prepared marksheets are stored
  there as ordinary, unencrypted PDF files.
- Restrict access to the database and its backups. They hold students' names, email
  addresses and marks.
- Keep your real signature image outside the repository.
