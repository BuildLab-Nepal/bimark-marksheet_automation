# Contributing

Bug reports, fixes, translations and documentation are all welcome. For a larger
change, open an issue first so we can agree on the approach.

## Set up

Follow the [Quick Start](README.md#quick-start), then run the checks from the
project root:

```bash
python backend/manage.py test accounts notices marksheets
python backend/manage.py makemigrations --check --dry-run
cd frontend && npm test && npm run build
```

CI runs the same checks, with the backend on both SQLite and PostgreSQL. The tests
replace Gmail with a mock, so they never send email.

## Where things go

| Path | Contents |
|------|----------|
| `backend/accounts/` | Sign-in, sign-out and the current user |
| `backend/notices/` | Notice files, templates and sending |
| `backend/marksheets/` | Marks workbook, PDF generation and sending |
| `backend/config/settings.py` | Settings, including all institution details |
| `frontend/src/pages/` | One component per screen |

## Three rules that matter most

1. **Never commit real student data.** Use made-up names and `example.com` addresses
   in tests, docs and screenshots.
2. **Never store or log a Gmail App Password.** It is used for one request only.
3. **Keep institution details in settings.** Names, logos, subjects and marks rules
   do not belong in the code.

## Pull requests

Work on a branch, keep one topic per pull request, and add a regression test for each
bug fix. If you change a model, include the migration.

By contributing you agree that your work is licensed under [Apache 2.0](LICENSE).
