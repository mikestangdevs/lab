def paginate(items, page, per_page=10):
    if page < 1 or per_page < 1:
        raise ValueError("bad page or per_page")
    n = len(items)
    total_pages = (n + per_page - 1) // per_page
    start = (page - 1) * per_page
    end = start + per_page
    return {
        "items": list(items[start:end]),
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
    }
