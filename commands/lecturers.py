from db import connection
from .common import CommandError, ensure_exists, format_rows, require


def _sync_preferences(cur, lecturer_id, cities):
    cleaned = []
    for city in cities:
        city = city.strip()
        if city and city not in cleaned:
            cleaned.append(city)
    if len(cleaned) > 4:
        raise CommandError("A lecturer may have at most 4 preferred cities or zones.")
    cur.execute("DELETE FROM lecturer_preferred_cities WHERE lecturer_id = %s", (lecturer_id,))
    for priority, city in enumerate(cleaned, start=1):
        cur.execute(
            "INSERT INTO lecturer_preferred_cities (lecturer_id, city_or_zone, priority) "
            "VALUES (%s, %s, %s)",
            (lecturer_id, city, priority),
        )


def list_lecturers(args):
    sql = (
        "SELECT l.lecturer_id, l.employee_no, l.full_name, l.email, l.phone, "
        "l.department, l.specialization, l.status, "
        "(SELECT GROUP_CONCAT(p.city_or_zone ORDER BY p.priority SEPARATOR ', ') "
        " FROM lecturer_preferred_cities p WHERE p.lecturer_id = l.lecturer_id) AS preferred_cities "
        "FROM lecturers l WHERE 1 = 1"
    )
    params = []
    if args.department:
        sql += " AND l.department LIKE %s"
        params.append("%" + args.department + "%")
    if args.status:
        sql += " AND l.status = %s"
        params.append(args.status)
    if args.search:
        sql += " AND (l.full_name LIKE %s OR l.employee_no LIKE %s OR l.email LIKE %s)"
        term = "%" + args.search + "%"
        params.extend([term, term, term])
    sql += " ORDER BY l.full_name"
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def add_lecturer(args):
    employee_no = require(args.employee_no, "employee no")
    name = require(args.name, "name")
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lecturer_id FROM lecturers WHERE employee_no = %s", (employee_no,))
            if cur.fetchone():
                raise CommandError("A lecturer with employee no '{}' already exists.".format(employee_no))
            if args.email:
                cur.execute("SELECT lecturer_id FROM lecturers WHERE email = %s", (args.email,))
                if cur.fetchone():
                    raise CommandError("A lecturer with email '{}' already exists.".format(args.email))
            cur.execute(
                "INSERT INTO lecturers (employee_no, full_name, email, phone, department, specialization) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (employee_no, name, args.email, args.phone, args.department, args.specialization),
            )
            lecturer_id = cur.lastrowid
            if args.preferred_city:
                _sync_preferences(cur, lecturer_id, args.preferred_city)
    print("Lecturer added with id {}.".format(lecturer_id))


def update_lecturer(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM lecturers WHERE lecturer_id = %s", (args.id,))
            ensure_exists(cur.fetchone(), "Lecturer", "id", args.id)
            if args.employee_no is not None:
                cur.execute(
                    "SELECT lecturer_id FROM lecturers WHERE employee_no = %s AND lecturer_id <> %s",
                    (args.employee_no, args.id),
                )
                if cur.fetchone():
                    raise CommandError("Employee no '{}' is already used.".format(args.employee_no))
            if args.email is not None:
                cur.execute(
                    "SELECT lecturer_id FROM lecturers WHERE email = %s AND lecturer_id <> %s",
                    (args.email, args.id),
                )
                if cur.fetchone():
                    raise CommandError("Email '{}' is already used.".format(args.email))
            fields = []
            params = []
            for attribute, column in (
                ("employee_no", "employee_no"),
                ("name", "full_name"),
                ("email", "email"),
                ("phone", "phone"),
                ("department", "department"),
                ("specialization", "specialization"),
                ("status", "status"),
            ):
                value = getattr(args, attribute)
                if value is not None:
                    fields.append(column + " = %s")
                    params.append(value)
            if fields:
                params.append(args.id)
                cur.execute(
                    "UPDATE lecturers SET {} WHERE lecturer_id = %s".format(", ".join(fields)), params
                )
            if args.preferred_city is not None:
                _sync_preferences(cur, args.id, args.preferred_city)
    print("Lecturer {} updated.".format(args.id))


def delete_lecturer(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lecturer_id FROM lecturers WHERE lecturer_id = %s", (args.id,))
            ensure_exists(cur.fetchone(), "Lecturer", "id", args.id)
            cur.execute(
                "SELECT COUNT(*) AS total FROM student_teacher_assignments WHERE lecturer_id = %s",
                (args.id,),
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete lecturer {}: {} assignment(s) reference it.".format(args.id, total)
                )
            cur.execute("DELETE FROM lecturers WHERE lecturer_id = %s", (args.id,))
    print("Lecturer {} deleted.".format(args.id))
