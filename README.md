<div align="center">

# Aegis

**Find the security flaws in an online store's code, fix them, then prove the fix works.**

A free, hands-on secure coding lab. One small Flask store runs on your computer with seven real mistakes built into its code. You find each one, repair the code, and reload to check it is gone.

Listed in the [OWASP Vulnerable Web Applications Directory](https://vwad.owasp.org/app/aegis/).

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![OWASP Top 10](https://img.shields.io/badge/OWASP-Top%2010-black?logo=owasp)](https://owasp.org/www-project-top-ten/)
[![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Docker Compose](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)](#quick-start)

[Quick start](#quick-start) · [What you fix](#what-you-fix) · [Walkthroughs](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme&utm_content=top)

</div>

> [!WARNING]
> Aegis is insecure by design. Run it only on a computer and network you trust, never on a public server. The lab binds its ports to `127.0.0.1`, so only your own machine can reach it.

## Why this lab

Most security labs ask you to *attack* an app. Aegis asks you to *fix* it. You see the flaw, you find the few lines that cause it, you change them, and you reload the page to confirm the flaw is gone. That is the loop a developer lives in, and it is the one that sticks.

- **One short app.** Each flaw is a handful of lines you can read and change yourself.
- **Find, fix, verify.** The store reloads your code change instantly, so you see the result at once.
- **Beginner friendly.** Sample accounts and data are seeded for you. No sign-up, no cloud, no fee.

## Quick start

You need [Docker](https://docs.docker.com/get-started/get-docker/) with Docker Compose.

```bash
git clone https://github.com/secretguard/aegis.git
cd aegis
docker compose up --build -d
```

Then open the store and the tools in your browser:

| Service | Address | What it is |
|---|---|---|
| The store | http://localhost:5002 | The app you work on |
| Adminer | http://localhost:5003 | Browse the database (server `mariadb`, user `aegis`, password `aegis123`) |

Two accounts are seeded for you:

| Email | Password | Role |
|---|---|---|
| `test@aegistest.com` | `Password123!` | admin |
| `customer@aegistest.com` | `Password123!` | customer |

To stop the lab and wipe its data, run `docker compose down -v`.

## What you fix

Each goal points you at a flaw to find. When you are stuck, or want to check your fix, the walkthrough explains the flaw, shows the exact code change, and tells you how to confirm it worked.

| # | The flaw to find and fix | OWASP Top 10 | Walkthrough |
|:---:|---|---|---|
| 1 | A signed-in customer can open the admin pages | A01 Broken Access Control | [Guide 1](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-access) |
| 2 | The product search trusts whatever the user types | A03 Injection | [Guide 2](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-sqli) |
| 3 | An order note runs as code in the viewer's browser | A03 Injection (XSS) | [Guide 3](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-xss) |
| 4 | Any one-character password is accepted | A07 Identification & Authentication Failures | [Guide 4](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-password) |
| 5 | Passwords are stored and compared as plain text | A02 Cryptographic Failures | [Guide 5](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-plaintext) |
| 6 | Importing a saved cart can run arbitrary code | A08 Software & Data Integrity Failures | [Guide 6](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-deser) |
| 7 | Error pages leak a full stack trace to the browser | A05 Security Misconfiguration | [Guide 7](https://sarathg.me/aegis.html?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme#f-debug) |

The walkthroughs live on the site, not in this repository, so working through them is a real exercise rather than a copy-and-paste. Finish them all and the same store becomes one you would be comfortable shipping.

## What's inside

```text
.
├── docker-compose.yml     Starts the store, the database and Adminer
├── aegis.env              Lab settings (safe to read; never reuse these values)
├── docker/                Container setup for the web server and the app
└── app/                   The Flask store you work on
    ├── __init__.py        Every route in one file, so flaws are easy to find
    ├── models/            The database tables
    └── templates/         The pages
```

The store uses Flask, SQLAlchemy and MariaDB. When you edit a file in `app/`, the store reloads it automatically, so your fix is live as soon as you save.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot connect to the Docker daemon` | Start Docker Desktop, or run `sudo systemctl start docker` on Linux. |
| Port 5002 or 5003 already in use | Change the left-hand number in `docker-compose.yml` (for example `127.0.0.1:5012:80`) and use that port. |
| The store shows a database error on first load | The database is still starting. Wait a few seconds and reload. |

## Contributing

Found a bug, or a step that confused you? [Open an issue](https://github.com/secretguard/aegis/issues). If you add a new flaw, please add its fix to the walkthrough too.

## Responsible use

Use these techniques only on this lab, or on systems you have written permission to test.

## Author and licence

Built by [Sarath G](https://sarathg.me/?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme&utm_content=author) for anyone learning to write secure code. Want feedback on your work, or a guide alongside it? [See a reviewed finding](https://sarathg.me/sample-review/?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme&utm_content=author) or [learn with Sarath one to one](https://folio.sarathg.me/?utm_source=github&utm_medium=referral&utm_campaign=aegis-readme&utm_content=author).

Released under the [MIT License](LICENSE).
