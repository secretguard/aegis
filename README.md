# Aegis

A Docker-based Secure Coding Laboratory for the CertNexus Cyber Secure Coder (CSC-210) course.

## Features

- Flask
- MariaDB
- Redis
- Docker
- Nginx
- MailHog
- Adminer

Status:

🚧 Under Development

## Setup Instructions

To provision the environment for the first time, simply run the setup script:

```bash
# On Linux/macOS or WSL:
chmod +x student-setup.sh
./student-setup.sh

# On Windows (Git Bash):
bash student-setup.sh
```

This will automatically build the containers, run all database migrations, and seed the test users and products.

## Seeded Accounts

The following test accounts are automatically seeded into the database:
- `test@aegistest.com` / `Password123!` (role: admin)
- `customer@aegistest.com` / `Password123!` (role: customer)

Use the customer account to demonstrate the CWE-862 (broken admin authorization) lab.