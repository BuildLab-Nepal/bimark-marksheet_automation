<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C8102E,100:161B22&height=240&section=header&text=biimark&fontSize=60&fontColor=FFFFFF&animation=fadeIn&fontAlignY=36&desc=From%20marks%20spreadsheet%20to%20student%20inbox.&descAlignY=58&descSize=19" width="100%" alt="biimark"/>

<a href="https://github.com/BuildLab-Nepal">
<img src="https://img.shields.io/badge/A_PRODUCT_BY-BUILDLAB_NEPAL-C8102E?style=for-the-badge" alt="BuildLab Nepal"/>
</a>

<br/><br/>

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=500&size=22&pause=1800&color=C8102E&center=true&vCenter=true&width=650&lines=Upload.+Check.+Send.;One+PDF+marksheet+per+student.;Open+Source.+Self-Hosted." alt="Upload. Check. Send."/>

**Open-source marksheet and notice emailing for schools and colleges.**

Upload a spreadsheet, check every student's email and PDF marksheet,
<br/>
then send each student only their own.

<br/>

[![CI](https://github.com/BuildLab-Nepal/bimark-marksheet_automation/actions/workflows/ci.yml/badge.svg)](https://github.com/BuildLab-Nepal/bimark-marksheet_automation/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen)](CONTRIBUTING.md)
![Self Hosted](https://img.shields.io/badge/Self-Hosted-C8102E)
![Gmail SMTP](https://img.shields.io/badge/Gmail-SMTP-161B22)

<br/>

[**Quick Start**](#quick-start) ·
[**Features**](#what-you-get) ·
[**Your Institution**](#set-up-your-institution) ·
[**File Formats**](#file-formats) ·
[**Architecture**](#architecture) ·
[**Contributing**](#contributing)

<br/>

<img src="docs/images/sample-marksheet.png" width="60%" alt="Sample PDF marksheet for a made-up student"/>

<sub>A generated marksheet with sample data</sub>

<br/><br/>

<table>
<tr>
<td align="center" width="33%">
<h1>02</h1>
<b>Mail Workflows</b>
</td>
<td align="center" width="33%">
<h1>500</h1>
<b>Rows per Upload</b>
</td>
<td align="center" width="33%">
<h1>5 MB</h1>
<b>Upload Limit</b>
</td>
</tr>
</table>

</div>

---

## Why biimark

Results and notices go out from one place, and each student sees only their own.

<table>
<tr>
<td width="50%" valign="top">

<h3>01 / Run It Yourself</h3>

![Self Hosted](https://img.shields.io/badge/SELF_HOSTED-C8102E?style=flat-square)

Student data stays in your own database. Emails go
out through your own Gmail account.

</td>
<td width="50%" valign="top">

<h3>02 / Use Your Spreadsheets</h3>

![Excel And Csv](https://img.shields.io/badge/EXCEL_AND_CSV-2563EB?style=flat-square)

Work from the files you already keep. Sample files
are one click away on both screens.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<h3>03 / Make It Yours</h3>

![Configurable](https://img.shields.io/badge/CONFIGURABLE-7952B3?style=flat-square)

Set your own logo, signature, subjects and pass mark
in one settings file.

</td>
<td width="50%" valign="top">

<h3>04 / Know What Was Sent</h3>

![Delivery Log](https://img.shields.io/badge/DELIVERY_LOG-238636?style=flat-square)

See the status of every recipient, and download
the log as CSV.

</td>
</tr>
</table>

---

## What You Get

### From spreadsheet to inbox, in one platform.

<table>
<tr>
<td width="33%" valign="top">

<h3>📄 Marksheet Mail</h3>

![Marksheets](https://img.shields.io/badge/MARKSHEETS-C8102E?style=flat-square)

Emails each student their own marksheet from
a marks workbook.

</td>
<td width="33%" valign="top">

<h3>📢 Notice Mail</h3>

![Notices](https://img.shields.io/badge/NOTICES-2563EB?style=flat-square)

Sends a personalized notice to everyone in
an Excel or CSV file.

</td>
<td width="33%" valign="top">

<h3>🖨️ PDF Marksheets</h3>

![Pdf](https://img.shields.io/badge/PDF-7952B3?style=flat-square)

One A4 PDF per student, with totals and
results worked out. Download all as a ZIP.

</td>
</tr>
<tr>
<td width="33%" valign="top">

<h3>✍️ Personalization</h3>

![Templates](https://img.shields.io/badge/TEMPLATES-E59A16?style=flat-square)

Use any column in the subject, message or
signature, such as `{{ name }}`.

</td>
<td width="33%" valign="top">

<h3>🔍 Preview</h3>

![Check First](https://img.shields.io/badge/CHECK_FIRST-0891B2?style=flat-square)

Preview the email for each student before
anything is sent.

</td>
<td width="33%" valign="top">

<h3>✅ Address Checks</h3>

![Validation](https://img.shields.io/badge/VALIDATION-238636?style=flat-square)

Rows with an invalid or repeated email address
are marked and never sent.

</td>
</tr>
<tr>
<td width="33%" valign="top">

<h3>📊 Delivery Log</h3>

![Tracking](https://img.shields.io/badge/TRACKING-6366F1?style=flat-square)

Every batch has a log you can download as CSV.
If one email fails, the rest still go out.

</td>
<td width="33%" valign="top">

<h3>🔐 Privacy</h3>

![One Recipient](https://img.shields.io/badge/ONE_RECIPIENT-DB2777?style=flat-square)

One recipient per email, with no CC or BCC.
Gmail App Passwords are never stored.

</td>
<td width="33%" valign="top">

<h3>👥 Staff Access</h3>

![Access Control](https://img.shields.io/badge/ACCESS_CONTROL-475569?style=flat-square)

Only active staff accounts can sign in, and
staff can open only the batches they created.

</td>
</tr>
</table>

---

## Quick Start

### Prerequisites

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-22+-339933?style=flat-square&logo=node.js&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)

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

> [!TIP]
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

## Technology Stack

<div align="center">

### Frontend

![React](https://img.shields.io/badge/React-087EA4?style=for-the-badge&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)

### Backend

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![Django Rest Framework](https://img.shields.io/badge/Django_REST_Framework-A30000?style=for-the-badge)
![Pandas](https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Weasyprint](https://img.shields.io/badge/WeasyPrint-161B22?style=for-the-badge)

### Database and Email

![Sqlite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Postgresql](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Gmail Smtp](https://img.shields.io/badge/Gmail_SMTP-EA4335?style=for-the-badge&logo=gmail&logoColor=white)

</div>

| Layer | Technology |
| :--- | :--- |
| Frontend | React 18, Vite |
| Backend | Python, Django 5.2, Django REST Framework |
| Spreadsheets and PDF | pandas, openpyxl, WeasyPrint |
| Database | SQLite or PostgreSQL |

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

<div align="center">

<a href="https://github.com/BuildLab-Nepal/bimark-marksheet_automation/issues">
<img src="https://img.shields.io/badge/REPORT_AN_ISSUE-C8102E?style=for-the-badge&logo=github&logoColor=white" alt="Report an issue"/>
</a>

<a href="CONTRIBUTING.md">
<img src="https://img.shields.io/badge/CONTRIBUTION_GUIDE-238636?style=for-the-badge&logo=git&logoColor=white" alt="Contribution guide"/>
</a>

<a href="SECURITY.md">
<img src="https://img.shields.io/badge/SECURITY_POLICY-161B22?style=for-the-badge&logo=github&logoColor=white" alt="Security policy"/>
</a>

</div>

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md),
and please follow the [code of conduct](CODE_OF_CONDUCT.md). Report security problems
privately, as described in [SECURITY.md](SECURITY.md).

---

## License

biimark is released under the [Apache License 2.0](LICENSE).

---

<div align="center">

## Part of the BuildLab Nepal Ecosystem

### Building the Digital Ecosystem.

Developing practical software that connects
people, processes and technology.

<br/>

<a href="https://github.com/BuildLab-Nepal">
<img src="https://img.shields.io/badge/EXPLORE_BUILDLAB_NEPAL-C8102E?style=for-the-badge&logo=github&logoColor=white" alt="Explore BuildLab Nepal"/>
</a>

<a href="mailto:buildlab.np@gmail.com">
<img src="https://img.shields.io/badge/CONTACT_US-161B22?style=for-the-badge&logo=gmail&logoColor=white" alt="Contact BuildLab Nepal"/>
</a>

<br/><br/>

**Built in Nepal. Designed for the World.**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C8102E,100:161B22&height=110&section=footer" width="100%" alt=""/>

</div>
