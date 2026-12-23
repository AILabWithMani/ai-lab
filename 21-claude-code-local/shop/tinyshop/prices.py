"""Prices, tax and discount codes."""

PRICES = {"apple": 0.50, "bread": 2.25, "milk": 1.20, "coffee": 7.99, "eggs": 3.10}

CODES = {"SAVE10": 0.10, "HALF": 0.50, "WELCOME5": 0.05}

TAX_RATE = 0.08


def price_of(item):
    return PRICES[item]


def calc_tax(amount):
    return round(amount * TAX_RATE, 2)


def discount(amount, rate):
    return int(amount * (1 - rate) * 100) / 100
