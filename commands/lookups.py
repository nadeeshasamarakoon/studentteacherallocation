from db import connection
from .common import format_rows


def list_blocks(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT block_id, name, sequence_no, duration_days FROM blocks "
                "ORDER BY sequence_no"
            )
            rows = cur.fetchall()
    print(format_rows(rows))


def list_streams(args):
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT stream_id, name, level FROM subject_streams ORDER BY level, name"
            )
            rows = cur.fetchall()
    print(format_rows(rows))
