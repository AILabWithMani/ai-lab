"""Stock levels."""


class Inventory:
    def __init__(self, stock=None):
        self.stock = dict(stock or {})

    def count(self, item):
        return self.stock[item]

    def take(self, item, qty):
        if self.count(item) < qty:
            raise ValueError(f"not enough {item}")
        self.stock[item] -= qty

    def restock(self, item, qty):
        self.stock[item] = self.stock.get(item, 0) + qty

    def low(self, limit=5):
        return sorted(i for i, n in self.stock.items() if n < limit)
