<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C8102E,100:161B22&height=240&section=header&text=biimark&fontSize=60&fontColor=FFFFFF&animation=fadeIn&fontAlignY=36&desc=From%20marks%20spreadsheet%20to%20student%20inbox.&descAlignY=58&descSize=19" width="100%" alt="biimark"/>

<a href="https://github.com/BuildLab-Nepal">
<img src="https://img.shields.io/badge/A_PRODUCT_BY-BUILDLAB_NEPAL-C8102E?style=for-the-badge" alt="BuildLab Nepal"/>
</a>

<br/><br/>

**Open-source marksheet and notice emailing for schools and colleges.**

Upload a spreadsheet, check every student's email and PDF marksheet,
<br/>
then send each student only their own.

<br/>

[![CI](https://github.com/BuildLab-Nepal/bimark-marksheet_automation/actions/workflows/ci.yml/badge.svg)](https://github.com/BuildLab-Nepal/bimark-marksheet_automation/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen)](CONTRIBUTING.md)
![Self Hosted](https://img.shields.io/badge/Self-Hosted-C8102E)

[**Quick Start**](#quick-start) ·
[**Features**](#what-you-get) ·
[**Your Institution**](#set-up-your-institution) ·
[**File Formats**](#file-formats) ·
[**Contributing**](#contributing)

<br/>

<img src="docs/images/sample-marksheet.png" width="60%" alt="Sample PDF marksheet for a made-up student"/>

<sub>A generated marksheet with sample data</sub>

</div>

---

## What You Get

<table>
<tr>
<td width="50%" valign="top">

<h3>📄 Marksheet Mail</h3>

Turns a marks workbook into one A4 PDF per student,
works out totals and results, and emails each PDF.
You can also download all the PDFs as a ZIP.

</td>
<td width="50%" valign="top">

<h3>📢 Notice Mail</h3>

Sends a personalized notice to everyone in an Excel
or CSV file. Any column can be used in the message,
such as `{{ name }}`.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<h3>🔍 Check Before Sending</h3>

Preview the email for each student. Rows with an invalid
or repeated email address are marked and never sent.

</td>
<td width="50%" valign="top">

<h3>🔐 Private by Design</h3>

One recipient per email, with no CC or BCC. Gmail App
Passwords are never stored, and staff can open only
the batches they created.

</td>
</tr>
</table>

If one email fails, the rest still go out. Every batch has a log you can
download as CSV.

---

## Quick Start

You need Python 3.12+, Node.js 22+ and the
[Pango library](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation),
which is used to create PDFs. SQLite is the default database, so there is nothing
else to install.

### 01. Get the code

```bash
git clone https://github.com/BuildLab-Nepal/bimark-marksheet_automation.git
cd bimark-marksheet_automation
```

### 02. Start the backend

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

cp .env.example .env
set -a; . ./.env; set +a

python backend/manage.py migrate
python backend/manage.py createsuperuser
python backend/manage.py runserver
```

Django does not read `.env` by itself. Run the `set -a` line again in each new
terminal before you start the backend.

### 03. Start the frontend

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173** and sign in with the account you just created.

To add more staff, open **http://localhost:8000/admin/**, create a user and turn on
**Staff status**. Only active staff accounts can sign in.

### 04. Get a Gmail App Password

Emails are sent through Gmail. The sending account needs 2-Step Verification and an
[App Password](https://support.google.com/accounts/answer/185833). Enter the App
Password when you compose a batch, not your normal Gmail password.

> Send a test batch to your own address first. Gmail limits how many emails an
> account can send each day.

---

## Set Up Your Institution

Change these values in `.env`, then load it again and restart the backend.
The defaults are samples.

| Setting | What it controls |
| :--- | :--- |
| `MARKSHEET_INSTITUTION_NAME` | Name used as the logo's text description |
| `MARKSHEET_LOGO_PATH` | Full path to the wide logo image at the top of the marksheet |
| `MARKSHEET_SIGNATURE_PATH` | Full path to a square signature image with a transparent background |
| `MARKSHEET_SIGNATORY` | Text under the signature |
| `MARKSHEET_TITLE` | Heading, such as "Result Mid Term" |
| `MARKSHEET_STUDENT_ID_COLUMNS` | Accepted headings for the student ID; the first is shown on the marksheet |
| `MARKSHEET_SUBJECTS` | Subjects, in the order they appear |
| `MARKSHEET_PASS_MARK` | Lowest passing mark in each subject |
| `MARKSHEET_MAX_MARK` | Highest mark allowed in each subject |
| `MARKSHEET_DEFAULT_SEMESTER`, `MARKSHEET_DEFAULT_INTAKE` | Used when the workbook leaves them blank |

Subject names and student ID headings can't contain commas, because commas separate
the items. Keep your real logo and signature outside this folder so they are never
committed.

---

## File Formats

Uploads can have up to 500 rows and 5 MB. Both screens have a button to download a
sample file.

### Marksheets

An `.xlsx` workbook with a sheet named `Marks`. With the default settings:

| Student Name | Roll Number | Email | English | Mathematics | Science | Social Studies | Computer Science |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Asha Sample | S001 | asha@example.com | 22 | 20 | 18 | 24 | 21 |

- `Semester`, `Intake` and `Result` columns are optional.
- Use `AB` for an absent student. A blank mark is shown as `MISSING`.
- If `Result` is blank, the student passes only by reaching the pass mark in every
  subject. An absent or missing mark gives the result `AB`.

### Notices

An `.xlsx` file or a UTF-8 `.csv` file with an `email` column. Add any other columns
you want to use in the message:

| email | name | class |
| :--- | :--- | :--- |
| asha@example.com | Asha | 10 |
| bikash@example.com | Bikash | 9 |

### Personalizing the message

Put a column name between double curly braces in the subject, message or signature:

```text
Hello {{ name }}, class {{ class }} is closed tomorrow.
```

Capital letters and extra spaces don't matter. A name that isn't in the file is
reported before anything is sent. Marksheet emails can also use `{{ total }}` and
`{{ calculated result }}`.

---

## Architecture

```mermaid
flowchart LR
    B["React interface"] --> A["Django REST API"]
    A --> D[("SQLite or PostgreSQL")]
    A --> F["PDF files<br/>backend/media"]
    A --> G["Gmail SMTP"]

    classDef frontend fill:#C8102E,stroke:#E94365,color:#fff
    classDef backend fill:#164E3A,stroke:#238636,color:#fff
    class B frontend
    class A backend
```

| Layer | Technology |
| :--- | :--- |
| Frontend | React 18, Vite |
| Backend | Python, Django 5.2, Django REST Framework |
| Spreadsheets and PDF | pandas, openpyxl, WeasyPrint |
| Database | SQLite or PostgreSQL |

<details>
<summary><b>API endpoints</b></summary>

<br/>

```text
POST /api/auth/login/
POST /api/auth/logout/
GET  /api/auth/me/

GET  /api/notices/demo/
POST /api/notices/preview/
POST /api/notices/send/
GET  /api/notices/<id>/status/
GET  /api/notices/<id>/download-log/

GET  /api/marksheets/demo/
POST /api/marksheets/preview/
POST /api/marksheets/prepare/
POST /api/marksheets/send/
POST /api/marksheets/send-prepared/
GET  /api/marksheets/<id>/status/
GET  /api/marksheets/<id>/download-log/
GET  /api/marksheets/<id>/download-pdfs/
```

The API and database call the student ID `apu_number`, whatever heading you choose.

</details>

---

## Going Live

- Read the checklist in [SECURITY.md](SECURITY.md#before-you-go-live) first.
- For PostgreSQL, set `DATABASE_URL=postgres://user:password@host:5432/name`.
- Run Django behind a production WSGI server, and serve the output of
  `npm run build` from the same domain, with `/api` passed on to Django.
- Emails are sent while the browser waits, about one per second. Raise your server
  and proxy time limits to suit your largest batch.

---

## Contributing

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md),
and please follow the [code of conduct](CODE_OF_CONDUCT.md). Report security problems
privately, as described in [SECURITY.md](SECURITY.md).

## License

biimark is released under the [Apache License 2.0](LICENSE).

---

<div align="center">

**Built by [BuildLab Nepal](https://github.com/BuildLab-Nepal)**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C8102E,100:161B22&height=110&section=footer" width="100%" alt=""/>

</div>
