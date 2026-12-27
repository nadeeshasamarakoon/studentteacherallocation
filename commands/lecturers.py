from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def _sync_preferences(cur, lecturer_code, cities):
    cleaned = []
    for city in cities:
        city = city.strip()
        if city and city not in cleaned:
            cleaned.append(city)
    if len(cleaned) > 4:
        raise CommandError("A lecturer may have at most 4 preferred cities or zones.")

    cur.execute("DELETE FROM lecturer_preferred_cities WHERE lecturer_code = %s", (lecturer_code))

    for priority, city in enumerate(cleaned, start=1):
        cur.execute(
            "INSERT INTO lecturer_preferred_cities (lecturer_code, city, priority) "
            "VALUES (%s, %s, %s)",
            (lecturer_code, city, priority),
        )


def list_lecturers(args):
    sql = (
        "SELECT l.lecturer_code, l.full_name, l.email, l.phone, l.status, "
        "(SELECT GROUP_CONCAT(p.city ORDER BY p.priority SEPARATOR ', ') "
        " FROM lecturer_preferred_cities p WHERE p.lecturer_code = l.lecturer_code) AS preferred_cities "
        "FROM lecturers l WHERE 1 = 1"
    )
    params = []
    if args.search:
        sql += " AND (l.full_name LIKE %s OR l.lecturer_code LIKE %s OR l.email LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term, term])
    sql += " ORDER BY l.lecturer_code"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def add_lecturer(args):
    lecturer_code = require(args.code, "lecturer code").strip()
    name = require(args.name, "name").strip()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lecturer_code FROM lecturers WHERE lecturer_code = %s", (lecturer_code))
            if cur.fetchone():
                raise CommandError("A lecturer with code '{}' already exists.".format(lecturer_code))
            if args.email:
                cur.execute("SELECT lecturer_code FROM lecturers WHERE email = %s", (args.email))
                if cur.fetchone():
                    raise CommandError("A lecturer with email '{}' already exists.".format(args.email))

            cur.execute(
                "INSERT INTO lecturers (lecturer_code, full_name, email, phone, status) "
                "VALUES (%s, %s, %s, %s, %s)",
                (lecturer_code, name, args.email, args.phone, args.status),
            )

            if args.preferred_city:
                _sync_preferences(cur, lecturer_code, args.preferred_city)
    print("Lecturer added with code {}.".format(lecturer_code))


def update_lecturer(args):
    lecturer_code = require(args.code, "code").strip()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM lecturers WHERE lecturer_code = %s", (lecturer_code))
            ensure_exists(cur.fetchone(), "Lecturer", "code", lecturer_code)

            if args.email is not None:
                cur.execute(
                    "SELECT lecturer_code FROM lecturers WHERE email = %s AND lecturer_code <> %s",
                    (args.email, lecturer_code),
                )
                if cur.fetchone():
                    raise CommandError("Email '{}' is already used.".format(args.email))

            fields = []
            params = []
            for attribute, column in (
                ("lecturer_code", "lecturer_code"),
                ("name", "full_name"),
                ("email", "email"),
                ("phone", "phone"),
                ("status", "status"),
            ):
                value = getattr(args, attribute)
                if value is not None:
                    fields.append(column + " = %s")
                    params.append(value)
            if fields:
                params.append(lecturer_code)
                cur.execute(
                    "UPDATE lecturers SET {} WHERE lecturer_code = %s".format(", ".join(fields)), params
                )
            if args.preferred_city is not None:
                _sync_preferences(cur, lecturer_code, args.preferred_city)
    print("Lecturer {} updated.".format(lecturer_code))


def delete_lecturer(args):
    lecturer_code = require(args.code, "code").strip()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lecturer_code FROM lecturers WHERE lecturer_code = %s", (lecturer_code))
            ensure_exists(cur.fetchone(), "Lecturer", "code", lecturer_code)
            cur.execute(
                "SELECT COUNT(*) AS total FROM block_allocations WHERE lecturer_code = %s",
                (lecturer_code),
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete lecturer {}: {} block_allocation(s) reference it.".format(lecturer_code, total)
                )
            cur.execute("DELETE FROM lecturers WHERE lecturer_code = %s", (lecturer_code))
    print("Lecturer {} deleted.".format(lecturer_code))

