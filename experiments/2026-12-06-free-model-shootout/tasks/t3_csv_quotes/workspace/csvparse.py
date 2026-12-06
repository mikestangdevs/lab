def parse_csv(text):
    """Parse CSV text into a list of rows (each row a list of str fields)."""
    rows = []
    for line in text.splitlines():
        rows.append(line.split(","))
    return rows
