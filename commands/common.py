class CommandError(Exception):
    pass


def format_rows(rows):
    if not rows:
        return "No records found."
    headers = list(rows[0].keys())
    table = [[("" if row.get(h) is None else str(row.get(h))) for h in headers] for row in rows]
    widths = [len(h) for h in headers]
    for record in table:
        for index, value in enumerate(record):
            widths[index] = max(widths[index], len(value))
    separator = "  "
    lines = [separator.join(h.ljust(widths[i]) for i, h in enumerate(headers))]
    lines.append(separator.join("-" * widths[i] for i in range(len(headers))))
    for record in table:
        lines.append(separator.join(record[i].ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(lines)


def ensure_exists(row, entity, field, identifier):
    if not row:
        raise CommandError("{} with {} {} was not found.".format(entity, field, identifier))
    return row


def require(value, field):
    if value is None or not str(value).strip():
        raise CommandError("{} is required.".format(field))
    return str(value).strip()
