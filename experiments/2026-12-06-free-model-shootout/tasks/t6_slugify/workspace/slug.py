def slugify(text, max_length=None, separator="-"):
    """Turn arbitrary text into a URL slug."""
    return text.lower().replace(" ", separator)
