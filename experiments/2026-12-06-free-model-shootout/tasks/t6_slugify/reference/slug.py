import re
import unicodedata

_SPECIAL = {"ß": "ss", "æ": "ae", "Æ": "AE", "ø": "o", "Ø": "O",
            "đ": "d", "Đ": "D", "ł": "l", "Ł": "L"}


def slugify(text, max_length=None, separator="-"):
    for k, v in _SPECIAL.items():
        text = text.replace(k, v)
    text = text.replace("'", "").replace("\u2019", "")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", separator, text).strip(separator)
    if max_length is not None and len(slug) > max_length:
        if slug[max_length] == separator:
            return slug[:max_length]
        cut = slug[:max_length]
        idx = cut.rfind(separator)
        if idx > 0:
            cut = cut[:idx]
        slug = cut.strip(separator)
    return slug
