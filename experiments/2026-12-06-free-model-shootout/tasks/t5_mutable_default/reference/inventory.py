class Basket:
    def __init__(self, owner, items=None):
        self.owner = owner
        self.items = list(items) if items is not None else []

    def add(self, item, qty=1):
        self.items.append((item, qty))
        return self

    def total_qty(self):
        return sum(q for _, q in self.items)


def tag(record, tags=None):
    new_tags = list(tags) if tags is not None else []
    new_tags.append(record["id"])
    return {"record": record, "tags": new_tags}


class Registry:
    def __init__(self):
        self.entries = {}

    def register(self, name, value):
        self.entries[name] = value

    def get(self, name):
        return self.entries.get(name)
