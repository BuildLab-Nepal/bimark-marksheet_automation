<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:C8102E,100:161B22&height=240&section=header&text=biimark&fontSize=60&fontColor=FFFFFF&animation=fadeIn&fontAlignY=36&desc=Marksheets%20and%20notices%2C%20from%20spreadsheet%20to%20inbox.&descAlignY=58&descSize=19" width="100%" alt="biimark"/>

<a href="https://github.com/BuildLab-Nepal">
<img src="https://img.shields.io/badge/A_PRODUCT_BY-BUILDLAB_NEPAL-C8102E?style=for-the-badge" alt="BuildLab Nepal"/>
</a>

<br/><br/>

**Marksheet and notice automation for schools and colleges.**

Turn result spreadsheets into PDF marksheets,
<br/>
and send notices by email in controlled batches.

<br/>

![Status](https://img.shields.io/badge/Status-Preparing_first_release-E59A16)
![Self Hosted](https://img.shields.io/badge/Self-Hosted-C8102E)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![React](https://img.shields.io/badge/React-18-20232A?logo=react)

[**Features**](#what-it-does) ·
[**Architecture**](#architecture) ·
[**API**](#api-overview) ·
[**Tech Stack**](#tech-stack)

</div>

---

> [!IMPORTANT]
> **The source code is not in this repository yet.**
> This page describes the project while its first public release is being
> prepared. Installation steps will be added together with the code.

---

## What It Does

<table>
<tr>
<td width="50%" valign="top">

<h3>📄 Marksheets</h3>

Read student results from Excel files and
generate PDF marksheets from an HTML template.

</td>
<td width="50%" valign="top">

<h3>📢 Notices</h3>

Preview a notice before sending it, follow the
progress of each batch and download its log.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<h3>📬 Email Campaigns</h3>

Plan larger mailings within batch sizes and a
daily sending limit, and resume a campaign later.

</td>
<td width="50%" valign="top">

<h3>🔐 Staff Access</h3>

Users sign in, and only active staff
accounts are allowed to send notices.

</td>
</tr>
</table>

---

## Architecture

```mermaid
flowchart LR
    B["Browser"] --> W["Nginx<br/>React interface and proxy"]
    W --> A["Django REST API"]
    A --> P[("PostgreSQL")]
    A --> R[("Redis")]
    R --> C["Celery<br/>Background jobs"]
    C --> P
    C --> M["SMTP server"]

    classDef frontend fill:#C8102E,stroke:#E94365,color:#fff
    classDef backend fill:#164E3A,stroke:#238636,color:#fff
    class B,W frontend
    class A,C backend
```

| Module | Responsibility |
| :--- | :--- |
| `accounts` | Sign-in, sign-out and the current user |
| `marksheets` | Excel input, PDF generation and marksheet email |
| `notices` | Notices, email campaigns, sending limits and logs |

---

## API Overview

| Endpoint | Purpose |
| :--- | :--- |
| `/api/auth/login/`, `/logout/`, `/me/` | Session and current user |
| `/api/marksheets/` | Marksheet processing |
| `/api/notices/preview/` | Preview a notice |
| `/api/notices/send/` | Send a notice |
| `/api/notices/<id>/status/` | Progress of a notice batch |
| `/api/notices/<id>/download-log/` | Log of a notice batch |
| `/api/campaigns/` | Create an email campaign |
| `/api/campaigns/<id>/status/` | Progress of a campaign |
| `/api/campaigns/<id>/resume/` | Resume a campaign |
| `/api/campaigns/<id>/download-log/` | Log of a campaign |

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| Frontend | React 18, Vite 7 |
| Backend | Python 3.12, Django 5.2, Django REST Framework |
| Background jobs | Celery, Redis |
| Database | PostgreSQL |
| Excel and PDF | pandas, openpyxl, WeasyPrint |
| Tests | pytest configuration (backend), Vitest (frontend) |
| Deployment | Docker, Nginx, Gunicorn |

---

## Privacy

Marksheets contain personal data about students. When reporting an issue,
please don't post real names, results, email addresses, spreadsheets,
marksheets or passwords. Use made-up examples instead.

---

<div align="center">

Built by [**BuildLab Nepal**](https://github.com/BuildLab-Nepal)

</div>
