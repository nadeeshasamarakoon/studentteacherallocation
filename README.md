# Student Teacher Allocation & Evaluation System - CLI

A Python command-line tool that performs CRUD (Create, Read, Update, Delete)
operations against a MariaDB/MySQL database for a teacher college that allocates
lecturers to partnership schools, manages student-teacher placements, and records
school requisitions.

The CLI is built with `argparse` subcommands and uses `PyMySQL` for database
access. Every command can be inspected with `--help`.

---

## Table of Contents

1. [Business rules](#business-rules)
2. [Requirements](#requirements)
3. [Project structure](#project-structure)
4. [Setup on Windows + Git Bash](#setup-on-windows--git-bash)
5. [Configuration](#configuration)
6. [Database schema](#database-schema)
7. [Command reference](#command-reference)
8. [End-to-end walkthrough](#end-to-end-walkthrough)
9. [Business rule validation examples](#business-rule-validation-examples)
10. [Troubleshooting](#troubleshooting)
11. [Notes and limitations](#notes-and-limitations)

---

## Business rules

The program enforces these rules in application logic (not all can be expressed
as simple SQL constraints):

- A group defined by `(school, block, lecturer, academic year)` may contain at
  most **10** student teachers.
- A student teacher must not be supervised by the **same lecturer in more than
  one block** (B1-B4).
- A student teacher may be assigned only **once per block per academic year**.
- A lecturer may have at most **4** preferred cities or zones.
- Deletes are hard deletes with foreign-key guards; a record that is still
  referenced is refused with a clear error.
- A school requisition is unique per
  `(school, block, level, subject, academic year)`.

---

## Requirements

- Python 3.8 or newer
- MariaDB or MySQL server (tested with MariaDB 11.x and MySQL 8.x)
- `PyMySQL` Python package
- Git

---

## Project structure

```
studentteacherallocation/
|-- app.py            # CLI entry point (argparse subcommands)
|-- db.py             # Connection handling, config, init-db
|-- schema.sql        # Table definitions and seed data
|-- requirements.txt  # Python dependencies (PyMySQL)
|-- .env.example      # Template for local configuration
|-- README.md
`-- commands/
    |-- __init__.py
    |-- common.py             # Shared formatting and error helpers
    |-- subjects.py
    |-- classes.py
    |-- lecturers.py
    |-- schools.py
    |-- student_teachers.py
    |-- assignments.py
    |-- requisitions.py
    `-- lookups.py
```

`db.py` loads configuration from a `.env` file **in the current working
directory**. Always run commands from the repository root.

---

## Setup on Windows + Git Bash

### 1. Install prerequisites

- **Git for Windows** (provides Git Bash).
- **Python 3.8+** from <https://www.python.org/downloads/windows/>. During
  installation, enable **"Add python.exe to PATH"**. Avoid the Microsoft Store
  build, which can break virtual environments.
- **MySQL Community Server** or **MariaDB** from the official installer. Note the
  root password and the Windows service name.

Verify:

```bash
git --version
python --version        # if this opens the Store, use: py -3 --version
```

### 2. Start the database service

Run Git Bash **as Administrator**, or start the service from `services.msc`:

```bash
net start MySQL80       # MySQL 8 default service name
# or
net start MariaDB
```

Find the service name if unsure:

```bash
sc.exe query state= all | grep -iE "mysql|maria"
```

### 3. Clone the repository

```bash
cd ~/source             # any folder you prefer
git clone https://github.com/nadeeshasamarakoon/studentteacherallocation.git
cd studentteacherallocation
```

### 4. Create the Python environment

Windows virtual environments use `Scripts`, not `bin`:

```bash
py -3 -m venv .venv          # or: python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Verify:

```bash
python -c "import pymysql, sys; print(sys.executable); print(pymysql.__version__)"
```

### 5. Prepare the database

Open the database client. If `mysql` is not on `PATH`, use the full path:

```bash
mysql -u root -p
# or, MySQL 8:
"/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe" -u root -p
# or, MariaDB (version may differ):
"/c/Program Files/MariaDB 11.4/bin/mariadb.exe" -u root -p
```

Create the database (the app also creates it, but doing it here is harmless):

```sql
CREATE DATABASE IF NOT EXISTS student_teacher_alloc
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```

MySQL 8 may require `pip install cryptography` inside the venv for the default
`caching_sha2_password` authentication plugin.

### 6. Configure `.env`

```bash
cp .env.example .env
notepad .env
```

Set the values from [Configuration](#configuration), using the root password you
chose during the database installation.

### 7. Initialize the database and verify

```bash
python app.py init-db
python app.py list-blocks
```

---

## Configuration

The application reads these variables from `.env` (all optional, with defaults):

| Variable      | Default                 | Description                         |
|---------------|-------------------------|-------------------------------------|
| `DB_HOST`     | `127.0.0.1`             | Database host                       |
| `DB_PORT`     | `3306`                  | Database port                       |
| `DB_USER`     | `root`                  | Database user                       |
| `DB_PASSWORD` | `root123`               | Database password                   |
| `DB_NAME`     | `student_teacher_alloc` | Database/schema name                |

Example `.env`:

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=YourRootPassword
DB_NAME=student_teacher_alloc
```

Notes:

- `.env` is **gitignored**; never commit real credentials.
- The README uses `root` for simplicity. For anything beyond local coursework,
  create a dedicated database user with privileges only on
  `student_teacher_alloc`.
- Because `db.py` loads `.env` relative to the current directory, run all
  commands from the repository root.

---

## Database schema

`init-db` creates the following tables and seeds the reference data.

| Table | Purpose | Key constraints |
|-------|---------|-----------------|
| `blocks` | Block-teaching sessions B1-B4 | unique `name`, unique `sequence_no` |
| `subjects` | Primary/secondary subjects | unique `name`, `level` enum |
| `lecturers` | College lecturers | unique `employee_no`, unique `email` |
| `lecturer_preferred_cities` | Up to 4 preferred cities/zones per lecturer | unique `(lecturer_id, city_or_zone)`, cascades on lecturer delete |
| `schools` | Partnership schools | `status` enum |
| `student_teachers` | Intern student teachers | unique `registration_no`, unique `nic` |
| `student_teacher_assignments` | Student teacher placed with a lecturer at a school for a block | unique `(student_teacher_id, block_id, academic_year)` |
| `school_requisitions` | School vacancies by level/subject/block | unique `(school_id, block_id, level, subject_id, academic_year)` |
| `observations` | Lesson-observation marks (reserved for a future phase) | cascades on assignment delete |

Seeded reference data:

- **Blocks:** `B1` (1), `B2` (2), `B3` (3), `B4` (4), each 10 days.
- **Subjects:**
  - `1` Catholism (secondary)
  - `2` Mathematics (secondary)
  - `3` Science (secondary)
  - `4` English (secondary)
  - `5` Primary Education (primary)

---

## Command reference

Examples below use `python app.py` in Git Bash. On Windows you can also use
`py -3 app.py`.

Every subcommand supports `--help`, for example:

```bash
python app.py add-assignment --help
```

### Reference and setup

#### `init-db`

Creates the database, tables, and seed data. It is idempotent and safe to run
again; existing data is preserved.

```bash
python app.py init-db
```

#### `list-blocks`

Lists the four block-teaching sessions with their sequence and duration.

```bash
python app.py list-blocks
```

---

### Lecturers

#### `list-lecturers`

Lists lecturers, including their preferred cities.

```bash
python app.py list-lecturers
python app.py list-lecturers --department Education
python app.py list-lecturers --status active
python app.py list-lecturers --search Silva
```

Flags: `--department`, `--status {active,inactive}`, `--search`.

#### `add-lecturer`

Adds a lecturer and optionally up to four preferred cities.

```bash
python app.py add-lecturer \
  --employee-no E001 \
  --name "Dr. Alice Silva" \
  --email alice@wncoe.edu \
  --phone 0112345678 \
  --department Education \
  --specialization Mathematics \
  --preferred-city Colombo \
  --preferred-city Gampaha
```

Flags:

| Flag | Required | Notes |
|------|----------|-------|
| `--employee-no` | yes | unique |
| `--name` | yes | |
| `--email` | no | unique if provided |
| `--phone` | no | |
| `--department` | no | |
| `--specialization` | no | |
| `--preferred-city` | no | repeatable, maximum 4 |

#### `update-lecturer`

Updates provided fields. Supplying `--preferred-city` replaces the entire list.

```bash
python app.py update-lecturer --id 1 --phone 0771234567 --status inactive
python app.py update-lecturer --id 1 --preferred-city Colombo --preferred-city Negombo
```

Flags: `--id` (required), `--employee-no`, `--name`, `--email`, `--phone`,
`--department`, `--specialization`, `--status {active,inactive}`,
`--preferred-city` (repeatable).

#### `delete-lecturer`

Deletes a lecturer. Refused if any assignment still references the lecturer.

```bash
python app.py delete-lecturer --id 1
```

Flags: `--id` (required).

---

### Subjects

#### `list-subjects`

Lists subjects.

```bash
python app.py list-subjects
python app.py list-subjects --search Maths
```

Flags: `--search`.

#### `add-subject`

Adds a subject.

```bash
python app.py add-subject \
  --name "Catholism" \
  --level Secondary
```

Flags:

| Flag | Required | Notes |
|------|----------|-------|
| `--name` | yes | unique |
| `--level` | yes | |

#### `delete-subject`

Deletes a subject. Refused if any student_teacher still references the subject.

```bash
python app.py delete-subject --id 1
```

Flags: `--id` (required).

---

### Classes

#### `list-classes`

Lists classes.

```bash
python app.py list-classes
python app.py list-classes --search Art
```

Flags: `--search`.

#### `add-class`

Adds a class.

```bash
python app.py add-class \
  --code "CLS001" \
  --primary-subject Art \
  --secondary-subject Sinhala
```

Flags:

| Flag | Required | Notes |
|------|----------|-------|
| `--code` | yes | unique |
| `--primary-subject` | yes | |
| `--secondary-subject` | no | |

#### `delete-class`

Deletes a class. Refused if any student_teacher still references the class.

```bash
python app.py delete-class --code CLS001
```

Flags: `--code` (required).

---

### Schools

#### `list-schools`

```bash
python app.py list-schools
python app.py list-schools --city Colombo
python app.py list-schools --zone Western --status active
python app.py list-schools --search Ananda
```

Flags: `--city`, `--zone`, `--status {active,inactive}`, `--search`.

#### `add-school`

```bash
python app.py add-school \
  --name "Ananda College" \
  --address "Colombo 10" \
  --city Colombo \
  --zone Western \
  --contact-person "Mr. Principal" \
  --contact-phone 0112345678 \
  --contact-email ananda@school.edu
```

Flags: `--name` (required), `--address`, `--city`, `--zone`,
`--contact-person`, `--contact-phone`, `--contact-email`.

#### `update-school`

```bash
python app.py update-school --id 1 --city "Colombo 10" --status inactive
```

Flags: `--id` (required), `--name`, `--address`, `--city`, `--zone`,
`--contact-person`, `--contact-phone`, `--contact-email`,
`--status {active,inactive}`.

#### `delete-school`

Deletes a school. Refused if any assignment or requisition references it.

```bash
python app.py delete-school --id 1
```

Flags: `--id` (required).

---

### Student teachers

#### `list-student-teachers`

```bash
python app.py list-student-teachers
python app.py list-student-teachers --subject-id 1
python app.py list-student-teachers --cohort 2026 --status active
python app.py list-student-teachers --search Nimanthi
```

Flags: `--subject-id`, `--cohort`, `--status {active,inactive}`, `--search`.

#### `add-student-teacher`

```bash
python app.py add-student-teacher \
  --registration-no FGS/MIT/2026/061 \
  --name "J K I Nimanthi" \
  --nic 200012345678 \
  --email nimanthi@example.com \
  --phone 0771234567 \
  --cohort 2026 \
  --subject-id 1 \
  --secondary-specialization "Web Development"
```

Flags:

| Flag | Required | Notes |
|------|----------|-------|
| `--registration-no` | yes | unique |
| `--name` | yes | |
| `--nic` | no | unique if provided |
| `--email` | no | |
| `--phone` | no | |
| `--cohort` | no | |
| `--subject-id` | no | must exist in `subjects` |
| `--secondary-specialization` | no | |

#### `update-student-teacher`

```bash
python app.py update-student-teacher --id 1 --email student@example.com
python app.py update-student-teacher --id 1 --subject-id 2 --status inactive
```

Flags: `--id` (required), `--registration-no`, `--name`, `--nic`, `--email`,
`--phone`, `--cohort`, `--subject-id`, `--secondary-specialization`,
`--status {active,inactive}`.

#### `delete-student-teacher`

Deletes a student teacher. Refused if any assignment references them.

```bash
python app.py delete-student-teacher --id 1
```

Flags: `--id` (required).

---

### Assignments

An assignment places one student teacher with one lecturer at one school for one
block in an academic year.

#### `list-assignments`

```bash
python app.py list-assignments
python app.py list-assignments --lecturer-id 1
python app.py list-assignments --school-id 1 --block-id 1
python app.py list-assignments --academic-year 2026
```

Flags: `--lecturer-id`, `--student-teacher-id`, `--school-id`, `--block-id`,
`--academic-year`.

#### `add-assignment`

```bash
python app.py add-assignment \
  --student-teacher-id 1 \
  --lecturer-id 1 \
  --school-id 1 \
  --block-id 1 \
  --academic-year 2026
```

Flags: all of `--student-teacher-id`, `--lecturer-id`, `--school-id`,
`--block-id`, `--academic-year` are required.

On insert the program validates:

1. The student teacher, lecturer, school, and block exist.
2. The student teacher is not already assigned in that block/year.
3. The student teacher has not been supervised by the same lecturer in another
   block.
4. The `(school, block, lecturer, year)` group has fewer than 10 members.

#### `update-assignment`

Updates the lecturer, school, block, or status. Rules are re-validated when the
lecturer, school, or block changes.

```bash
python app.py update-assignment --id 1 --status completed
python app.py update-assignment --id 1 --lecturer-id 2 --school-id 1
```

Flags: `--id` (required), `--lecturer-id`, `--school-id`, `--block-id`,
`--status {assigned,completed,cancelled}`.

#### `delete-assignment`

Deletes an assignment. Refused if observations reference it.

```bash
python app.py delete-assignment --id 1
```

Flags: `--id` (required).

---

### School requisitions

A requisition records a school's vacancy demand for a level, subject,
block, and academic year.

#### `list-requisitions`

```bash
python app.py list-requisitions
python app.py list-requisitions --school-id 1 --block-id 1
python app.py list-requisitions --level secondary --subject-id 1
python app.py list-requisitions --academic-year 2026 --status open
```

Flags: `--school-id`, `--block-id`, `--level {primary,secondary}`,
`--subject-id`, `--academic-year`, `--status {open,filled,closed}`.

#### `add-requisition`

```bash
python app.py add-requisition \
  --school-id 1 \
  --block-id 1 \
  --level secondary \
  --subject-id 1 \
  --required-count 5 \
  --academic-year 2026
```

Flags: `--school-id`, `--block-id`, `--level`, `--subject-id`,
`--required-count`, `--academic-year` are all required.

#### `update-requisition`

```bash
python app.py update-requisition --id 1 --required-count 8
python app.py update-requisition --id 1 --status filled
```

Flags: `--id` (required), `--level {primary,secondary}`,
`--subject-id`, `--required-count`,
`--status {open,filled,closed}`.

#### `delete-requisition`

```bash
python app.py delete-requisition --id 1
```

Flags: `--id` (required).

---

## End-to-end walkthrough

Run these from the repository root after completing setup. They demonstrate every
subcommand in a safe order.

```bash
# 1. Create the database, tables, and seed data
python app.py init-db

# 2. Inspect reference data
python app.py list-blocks

# 3. Create a subject
python app.py add-subject \
  --name Sinhala \
  --level secondary

# 4. Create a class
python app.py add-class \
  --code CLS001 \
  --primary-subject Art
  --secondary-subject Sinhala

# 5. Create a lecturer
python app.py add-lecturer \
  --employee-no E100 \
  --name "Dr. Alice Silva" \
  --email alice@wncoe.edu \
  --department Education \
  --specialization Mathematics \
  --preferred-city Colombo \
  --preferred-city Gampaha

# 6. Create a school
python app.py add-school \
  --name "Ananda College" \
  --address "Colombo 10" \
  --city Colombo \
  --zone Western \
  --contact-person "Mr. Principal" \
  --contact-phone 0112345678 \
  --contact-email ananda@school.edu

# 7. Create a student teacher
python app.py add-student-teacher \
  --registration-no FGS/MIT/2026/061 \
  --name "J K I Nimanthi" \
  --nic 200012345678 \
  --cohort 2026 \
  --subject-id 1

# 8. Record a school requisition
python app.py add-requisition \
  --school-id 1 \
  --block-id 1 \
  --level secondary \
  --subject-id 1 \
  --required-count 5 \
  --academic-year 2026

# 9. Assign the student teacher
python app.py add-assignment \
  --student-teacher-id 1 \
  --lecturer-id 1 \
  --school-id 1 \
  --block-id 1 \
  --academic-year 2026

# 10. Read everything back
python app.py list-subjects
python app.py list-classes
python app.py list-lecturers
python app.py list-schools
python app.py list-student-teachers
python app.py list-requisitions
python app.py list-assignments

# 9. Update records
python app.py update-lecturer --id 1 --phone 0771234567
python app.py update-school --id 1 --contact-person "Mrs. Principal"
python app.py update-student-teacher --id 1 --email student@example.com
python app.py update-requisition --id 1 --required-count 6
python app.py update-assignment --id 1 --status completed

# 10. Delete in dependency order
python app.py delete-subject --id 1
python app.py delete-class --code CLS001
python app.py delete-lecturer --id 1
python app.py delete-student-teacher --id 1
python app.py delete-school --id 1
python app.py delete-assignment --id 1
python app.py delete-requisition --id 1
```

If you only want to reset everything, drop the database and re-run `init-db`:

```bash
mysql -u root -p -e "DROP DATABASE student_teacher_alloc;"
python app.py init-db
```

---

## Business rule validation examples

These show the errors enforced by the program.

**Group capacity (maximum 10):** after ten student teachers are assigned to the
same school, block, lecturer, and year, the eleventh is rejected:

```text
Error: Group capacity exceeded: a group (school, block, lecturer, academic year)
may contain at most 10 student teachers.
```

**Supervisor non-repetition:** assigning the same student to the same lecturer in
another block is rejected:

```text
Error: Supervisor non-repetition rule: this student teacher is already
supervised by this lecturer in B1.
```

**One placement per block:** assigning the same student twice in the same block
and year is rejected:

```text
Error: Student teacher 1 is already assigned in this block and academic year.
```

**Delete guard:** deleting a lecturer with assignments is refused:

```text
Error: Cannot delete lecturer 1: 10 assignment(s) reference it.
```

**Preferred-city limit:** adding more than four preferred cities is refused:

```text
Error: A lecturer may have at most 4 preferred cities or zones.
```

---

## Troubleshooting

### Windows + Git Bash

- `ModuleNotFoundError: No module named 'pymysql'` - activate the virtual
  environment and run `pip install -r requirements.txt`.
- `(1045, "Access denied for user 'root'@'localhost'")` - the root password in
  `.env` is wrong, or the account is not valid for the host you connect from
  (`localhost` vs `127.0.0.1`).
- `(2003, "Can't connect to MySQL server on '127.0.0.1'")` - the database service
  is not running; start it with `net start MySQL80` or `net start MariaDB`.
- `(1049, "Unknown database")` - run `python app.py init-db`.
- `cryptography package is required` (MySQL 8) - `pip install cryptography`.
- `python` opens the Microsoft Store - use `py -3`, or disable the app execution
  alias and install from python.org.
- `source .venv/bin/activate` fails - Windows uses `source .venv/Scripts/activate`.
- `mysql: command not found` - use the full path such as
  `"/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe"`, or add the `bin`
  directory to `PATH` and reopen Git Bash.
- Service will not start - run Git Bash as Administrator or start it from
  `services.msc`.
- Port 3306 in use - do not run MySQL and MariaDB simultaneously; change one
  port and set `DB_PORT` accordingly.
- Password prompt does not appear - prefix the client with `winpty`, for example
  `winpty mysql -u root -p`.

### General

- `.env` appears to be ignored - confirm you are in the repository root.
- Use `python app.py` or `py -3 app.py`; there is no `python3` on Windows.
- `init-db` can be re-run safely; it uses `CREATE TABLE IF NOT EXISTS` and
  `INSERT IGNORE` for seed data.

---

## Notes and limitations

- `.env` is ignored by Git. Never commit real database credentials.
- The setup examples use the `root` account for simplicity. Use a dedicated
  least-privilege database user for shared or production deployments.
- Deletes are hard deletes. Referenced records must be removed in dependency
  order (assignments before student teachers, schools, or lecturers).
- The `observations` table is created for a future evaluation phase but has no
  CLI commands yet; best-four mark averaging is not implemented.
- Authentication and role-based access (admin/lecturer/school) from the project
  proposal are not part of this CLI.
- The default branch of the GitHub repository is `master`.
