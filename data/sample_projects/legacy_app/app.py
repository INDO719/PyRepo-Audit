"""Legacy sample app with intentional anti-patterns for PyRepo Audit demo."""


def process_orders(items, cache=[], tax=0.1, discount=0.0, region="US", dry_run=False, verbose=False):
    results = []
    for item in items:
        if item.get("active") and not item.get("archived"):
            price = item.get("price", 0)
            if region == "EU" or region == "UK":
                price *= 1.2
            elif region == "US":
                price *= 1 + tax
            if discount > 0 and price > 100:
                price -= discount
            try:
                if dry_run:
                    results.append(round(price, 2))
                else:
                    cache.append(item.get("id"))
                    results.append(round(price, 2))
            except:
                if verbose:
                    print("error")
    return results
