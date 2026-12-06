def parse_csv(text):
    rows = []
    if text == "":
        return rows
    row, field = [], []
    i, n = 0, len(text)
    in_quotes = False
    quoted_field = False
    after_quote = False
    while i < n:
        c = text[i]
        if in_quotes:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                in_quotes = False
                after_quote = True
                i += 1
                continue
            field.append(c)
            i += 1
            continue
        if c == ",":
            row.append("".join(field))
            field, quoted_field, after_quote = [], False, False
            i += 1
            continue
        if c == "\r" and i + 1 < n and text[i + 1] == "\n":
            i += 1
            c = "\n"
        if c == "\n":
            row.append("".join(field))
            rows.append(row)
            row, field, quoted_field, after_quote = [], [], False, False
            i += 1
            continue
        if after_quote:
            raise ValueError("text after closing quote")
        if c == '"' and not field and not quoted_field:
            in_quotes = True
            quoted_field = True
            i += 1
            continue
        field.append(c)
        i += 1
    if in_quotes:
        raise ValueError("unterminated quote")
    if field or row or quoted_field:
        row.append("".join(field))
        rows.append(row)
    return rows
