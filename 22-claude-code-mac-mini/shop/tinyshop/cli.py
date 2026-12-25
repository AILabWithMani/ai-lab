"""Command line: python -m tinyshop.cli total apple=3 bread=1"""
import argparse

from .cart import Cart


def parse_items(pairs):
    cart = Cart()
    for pair in pairs:
        name, _, qty = pair.partition("=")
        cart.add(name, int(qty or 1))
    return cart


def main(argv=None):
    p = argparse.ArgumentParser(prog="tinyshop")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("total", help="print the cart total")
    t.add_argument("items", nargs="+", help="item=qty")
    args = p.parse_args(argv)
    cart = parse_items(args.items)
    if args.cmd == "total":
        print(f"${cart.total():.2f}")


if __name__ == "__main__":
    main()
