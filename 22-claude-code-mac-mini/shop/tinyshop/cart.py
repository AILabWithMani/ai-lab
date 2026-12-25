"""A shopping cart."""
from .prices import price_of, calc_tax


class Cart:
    def __init__(self):
        self.items = {}

    def add(self, item, qty=1):
        self.items[item] = self.items.get(item, 0) + qty

    def remove(self, item):
        del self.items[item]

    def subtotal(self):
        return round(sum(price_of(item) for item in self.items), 2)

    def total(self):
        sub = self.subtotal()
        return round(sub + calc_tax(sub), 2)
