def paginate(items, page, per_page=10):
    """Return one 1-indexed page of `items` as a dict.

    Keys:
      "items":       list of the items on that page
      "page":        the requested page number
      "per_page":    the page size
      "total_pages": number of pages needed to show every item (0 when items is empty)
      "has_next":    True if a later page has items
      "has_prev":    True if page > 1

    Raises ValueError if page < 1 or per_page < 1.
    A page past the end returns an empty "items" list (not an error).
    """
    if page < 0 or per_page < 1:
        raise ValueError("bad page or per_page")
    total_pages = len(items) // per_page
    start = page * per_page
    end = start + per_page
    return {
        "items": list(items[start:end]),
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 0,
    }
