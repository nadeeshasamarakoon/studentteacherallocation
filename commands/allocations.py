from collections import defaultdict
from datetime import date
from db import connection
from .common import CommandError, ensure_exists, format_rows


def list_block_allocations(args):
    sql = (
        "SELECT a.teacher_registration_no, t.full_name AS student_teacher, "
        "a.lecturer_code, l.full_name AS lecturer, a.school_id, sc.name AS school, sb.name AS subject, a.academic_year, a.block "
        "FROM block_allocations a "
        "JOIN student_teachers t ON t.teacher_registration_no = a.teacher_registration_no "
        "JOIN lecturers l ON l.lecturer_code = a.lecturer_code "
        "JOIN schools sc ON sc.school_id = a.school_id "
        "JOIN subjects sb ON sb.subject_id = a.subject_id "
        "WHERE 1 = 1"
    )
    params = []
    if args.lecturer_code is not None:
        sql += " AND a.lecturer_code = %s"
        params.append(args.lecturer_code)
    if args.teacher_registration_no is not None:
        sql += " AND a.teacher_registration_no = %s"
        params.append(args.teacher_registration_no)
    if args.school_id is not None:
        sql += " AND a.school_id = %s"
        params.append(args.school_id)
    if args.block is not None:
        sql += " AND a.block = %s"
        params.append(args.block)
    if args.academic_year:
        sql += " AND a.academic_year = %s"
        params.append(args.academic_year)
    sql += " ORDER BY a.academic_year, sc.name, t.full_name"

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    print(format_rows(rows))


def _validate(cur, student_id, lecturer_code, school_id, block, academic_year, exclude_id=None):
    checks = (
        ("student_teachers", "teacher_registration_no", student_id, "Student teacher"),
        ("lecturers", "lecturer_code", lecturer_code, "Lecturer"),
        ("schools", "school_id", school_id, "School"),
    )
    for table, column, value, label in checks:
        cur.execute(
            "SELECT {} FROM {} WHERE {} = %s".format(column, table, column), (value,)
        )
        if not cur.fetchone():
            raise CommandError("{} with id {} was not found.".format(label, value))

    exclusion = ""
    if exclude_id is not None:
        exclusion = " AND block_allocation_id <> %s"

    duplicate_params = [student_id, block, academic_year]
    if exclude_id is not None:
        duplicate_params.append(exclude_id)
    cur.execute(
        "SELECT block_allocation_id FROM block_allocations "
        "WHERE teacher_registration_no = %s AND block = %s AND academic_year = %s " + exclusion,
        duplicate_params,
    )
    if cur.fetchone():
        raise CommandError(
            "Student teacher {} is already assigned in this block and academic year.".format(
                student_id
            )
        )

    repetition_params = [student_id, lecturer_code, academic_year, block]
    if exclude_id is not None:
        repetition_params.append(exclude_id)
    cur.execute(
        "SELECT a.block_allocation_id, b.name AS block "
        "FROM block_allocations a "
        "WHERE a.teacher_registration_no = %s AND a.lecturer_code = %s AND a.academic_year = %s AND a.block <> %s" + exclusion,
        repetition_params,
    )
    repeated = cur.fetchone()
    if repeated:
        raise CommandError(
            "Supervisor non-repetition rule: this student teacher is already supervised by "
            "this lecturer in {}.".format(repeated["block"])
        )

    capacity_params = [school_id, block, lecturer_code, academic_year]
    if exclude_id is not None:
        capacity_params.append(exclude_id)
    cur.execute(
        "SELECT COUNT(*) AS total FROM block_allocations "
        "WHERE school_id = %s AND block = %s AND lecturer_code = %s AND academic_year = %s " + exclusion,
        capacity_params,
    )
    if cur.fetchone()["total"] >= 10:
        raise CommandError(
            "Group capacity exceeded: a group (school, block, lecturer, academic year) may "
            "contain at most 10 student teachers."
        )


def _get_lecturer_city_preferences():
    with connection() as conn:
        with conn.cursor() as cur:
            lecturer_preferences = {}
            cur.execute(
                "SELECT city, priority, GROUP_CONCAT(lecturer_code) AS lecturers "
                "FROM lecturer_preferred_cities "
                "GROUP BY priority, city"
            )
            for row in cur.fetchall():
                city = row["city"]
                priority = row["priority"]
                lecturers = row["lecturers"].split(",")

                if city not in lecturer_preferences:
                    lecturer_preferences[city] = {}

                if priority not in lecturer_preferences[city]:
                    lecturer_preferences[city][priority] = (
                        lecturers
                    )

            return lecturer_preferences

def _remove_selected_lecturer_from_preferences(lecturer_code, lecturer_preferences):
    for city, priorities in lecturer_preferences.items():
        for priority, lecturers in priorities.items():
            if lecturer_code in lecturers:
                lecturers.remove(lecturer_code)

def create_block_allocations(args):
    batch = args.batch.strip()
    if batch != 'first' and batch != 'second':
        raise CommandError(
            "Batch should either be 'first' or 'second'"
        )

    block = args.block.strip()
    if block != 'first' and block != 'second':
        raise CommandError(
            "Block should either be 'first' or 'second'"
        )

    academic_year = str(date.today().year - 1 if batch == "second" else date.today().year)

    with connection() as conn:
        with conn.cursor() as cur:
            # _validate(cur, block)

            requisition_total_sql = (
                "SELECT SUM(required_count) AS total "
                "FROM school_requisitions "
                "WHERE academic_year = %s AND block = %s"
            )
            cur.execute(requisition_total_sql, [academic_year, block])
            requisition_total = cur.fetchone()["total"]

            teacher_sql = (
                "SELECT t.teacher_registration_no, c.primary_subject_id, c.secondary_subject_id "
                "FROM student_teachers t "
                "JOIN classes c ON t.class_code = c.class_code "
                "WHERE t.teacher_registration_no LIKE %s"
            )
            cur.execute(teacher_sql, (academic_year + "%"))
            teachers = cur.fetchall()
            teacher_count = len(teachers)

            if teacher_count != requisition_total:
                raise CommandError("Total requisition count ({}) should be matched with the total student teacher count ({})"
                    .format(requisition_total, teacher_count)
                )

            lecturer_preferences = _get_lecturer_city_preferences()

            # cur.execute(
            #     "SELECT l.lecturer_code, l.status, GROUP_CONCAT(c.city) AS cities "
            #     "FROM lecturers l "
            #     "JOIN lecturer_preferred_cities c ON l.lecturer_code = c.lecturer_code "
            #     "GROUP BY lecturer_code "
            #     "HAVING l.status = 'active' "
            #     "ORDER BY RAND()"
            # )
            # lecturers = cur.fetchall()
            # print(len(lecturers))

            requisition_sql = (
                "SELECT r.requisition_code, r.school_id, s.city AS school_city, r.subject_id, r.required_count "
                "FROM school_requisitions r "
                "JOIN schools s ON r.school_id = s.school_id "
                "WHERE academic_year = %s AND block = %s "
                "ORDER BY school_id, subject_id"
            )
            cur.execute(requisition_sql, [academic_year, block])
            requisitions = cur.fetchall()

            subject_teachers = defaultdict(list)
            for teacher in teachers:
                subject_teachers[teacher["primary_subject_id"]].append(teacher["teacher_registration_no"])

            # print(subject_teachers)
            # print(subject_teachers[7])
            # print(sliced)
            # print(subject_teachers[7])

            lecturer_allocations = {}

            allocations = []
            for requisition in requisitions:
                school_id = requisition["school_id"]
                subject_id = requisition["subject_id"]
                required_count = requisition["required_count"]
                school_city = requisition["school_city"]

                #========================================================
                if (
                    school_id not in lecturer_allocations
                    or (lecturer_allocations.get(school_id) and lecturer_allocations[school_id][-1]["allocated_count"] == 10)
                ):
                    if school_id not in lecturer_allocations:
                        lecturer_allocations[school_id] = []

                    if 1 in lecturer_preferences[school_city] and lecturer_preferences[school_city][1]:
                        lec = lecturer_preferences[school_city][1].pop(0)
                        lecturer_allocations[school_id].append({"code" : lec, "allocated_count": 0})
                        _remove_selected_lecturer_from_preferences(lec, lecturer_preferences)

                    elif 2 in lecturer_preferences[school_city] and lecturer_preferences[school_city][2]:
                        lec = lecturer_preferences[school_city][2].pop(0)
                        lecturer_allocations[school_id].append({"code" : lec, "allocated_count": 0})
                        _remove_selected_lecturer_from_preferences(lec, lecturer_preferences)

                    elif 3 in lecturer_preferences[school_city] and lecturer_preferences[school_city][3]:
                        lec = lecturer_preferences[school_city][3].pop(0)
                        lecturer_allocations[school_id].append({"code" : lec, "allocated_count": 0})
                        _remove_selected_lecturer_from_preferences(lec, lecturer_preferences)

                    elif 4 in lecturer_preferences[school_city] and lecturer_preferences[school_city][4]:
                        lec = lecturer_preferences[school_city][4].pop(0)
                        lecturer_allocations[school_id].append({"code" : lec, "allocated_count": 0})
                        _remove_selected_lecturer_from_preferences(lec, lecturer_preferences)

                print("School ID : {} | Lecturers {} ".format(school_id, lecturer_allocations[school_id]))
                #========================================================
                print(lecturer_allocations.get(school_id))

                selected = subject_teachers[subject_id][:required_count]
                del(subject_teachers[subject_id][:required_count])

                for teacher in selected:
                    if lecturer_allocations.get(school_id):
                        allocation = {
                            "teacher_registration_no": teacher,
                            "lecturer_code": lecturer_allocations[school_id][-1]["code"],
                            "school_id": school_id,
                            "subject_id": subject_id,
                            "academic_year": academic_year,
                            "block": block
                        }

                        print(allocation)
                        allocations.append(allocation)

                        lecturer_allocations[school_id][-1]["allocated_count"] += 1

            cur.executemany(
                "INSERT INTO block_allocations (teacher_registration_no, lecturer_code, school_id, subject_id, academic_year, block) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                [
                    (
                        a["teacher_registration_no"],
                        a["lecturer_code"],
                        a["school_id"],
                        a["subject_id"],
                        a["academic_year"],
                        a["block"],
                    )
                    for a in allocations
                ],
            )
    print("Block allocations are created for the given block {}.".format(block))

def delete_block_allocations(args):
    block = args.block.split()

    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS total FROM observations WHERE block_allocation_id = %s", (block)
            )
            total = cur.fetchone()["total"]
            if total:
                raise CommandError(
                    "Cannot delete block allocations {}: {} observation(s) reference it.".format(
                        args.block, total
                    )
                )
            cur.execute(
                "DELETE FROM block_allocations WHERE academic_year = 2026 AND block = %s", (block)
            )
    print("Block allocations for the given block {} are deleted.".format(block))
