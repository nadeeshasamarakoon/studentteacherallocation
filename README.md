# Student Teacher Allocation & Evaluation System - CLI

A Python CLI that performs CRUD operations against a MariaDB/MySQL database for
lecturers, schools, student teachers, assignments, and school requisitions.

Business rules enforced by the program:

- A group `(school, block, lecturer, academic year)` may hold at most **10** student teachers.
- A student teacher must not be supervised by the **same lecturer in more than one block** (B1-B4).
- A student teacher may be assigned **once per block per academic year**.
- A lecturer may have at most **4** preferred cities/zones.
- Deletes are refused when records are still referenced (hard delete with FK guard).

## Requirements

- Python 3.8+
- MariaDB / MySQL server
- `PyMySQL`

## Setup

```bash
pip3 install --user -r requirements.txt
cp .env.example .env
```

Edit `.env` if your connection details differ:

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root123
DB_NAME=student_teacher_alloc
```

Create the database, tables, and reference data (blocks B1-B4 and subject streams):

```bash
python3 app.py init-db
```

`init-db` is idempotent; re-running it keeps existing data.

## Commands

Run `python3 app.py <command> --help` for the full flag list.

### Lecturers

```bash
python3 app.py list-lecturers [--department X] [--status active] [--search TEXT]
python3 app.py add-lecturer --employee-no E001 --name "Name" \
    [--email --phone --department --specialization --preferred-city CITY ...]
python3 app.py update-lecturer --id 1 [--employee-no --name --email --phone \
    --department --specialization --status --preferred-city CITY ...]
python3 app.py delete-lecturer --id 1
```

### Schools

```bash
python3 app.py list-schools [--city X] [--zone Z] [--status active] [--search TEXT]
python3 app.py add-school --name "Name" \
    [--address --city --zone --contact-person --contact-phone --contact-email]
python3 app.py update-school --id 1 [--name --address --city --zone \
    --contact-person --contact-phone --contact-email --status]
python3 app.py delete-school --id 1
```

### Student teachers

```bash
python3 app.py list-student-teachers [--stream-id N] [--cohort 2026] [--status active] [--search TEXT]
python3 app.py add-student-teacher --registration-no FGS/... --name "Name" \
    [--nic --email --phone --cohort --stream-id --secondary-specialization]
python3 app.py update-student-teacher --id 1 [--registration-no --name --nic --email \
    --phone --cohort --stream-id --secondary-specialization --status]
python3 app.py delete-student-teacher --id 1
```

### Assignments

```bash
python3 app.py list-assignments [--lecturer-id --student-teacher-id --school-id \
    --block-id --academic-year]
python3 app.py add-assignment --student-teacher-id 1 --lecturer-id 1 \
    --school-id 1 --block-id 1 --academic-year 2026
python3 app.py update-assignment --id 1 [--lecturer-id --school-id --block-id \
    --status assigned|completed|cancelled]
python3 app.py delete-assignment --id 1
```

### School requisitions

```bash
python3 app.py list-requisitions [--school-id --block-id --level primary|secondary \
    --stream-id --academic-year --status]
python3 app.py add-requisition --school-id 1 --block-id 1 --level secondary \
    --subject-stream-id 1 --required-count 5 --academic-year 2026
python3 app.py update-requisition --id 1 [--level --subject-stream-id \
    --required-count --status open|filled|closed]
python3 app.py delete-requisition --id 1
```

### Lookups

```bash
python3 app.py list-blocks
python3 app.py list-streams
```

Use `list-streams` to find valid `--stream-id` / `--subject-stream-id` values and
`list-blocks` to find valid `--block-id` values.

## Project layout

```
app.py        CLI entry point (argparse subcommands)
db.py         Connection handling, config, init-db
schema.sql    Table definitions and seed data
commands/     One module per entity plus shared formatting helpers
```
