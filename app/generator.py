import random
from .models import Order
from .database import SessionLocal

ITEMS = {
    "electronics": ["Laptop", "Phone", "Tablet", "Headphones", "Charger"],
    "clothing": ["T-shirt", "Jeans", "Jacket", "Shoes", "Hat"],
    "books": ["Python Book", "History Book", "Novel", "Cookbook"],
}

PRICES = {
    "Laptop": 800, "Phone": 500, "Tablet": 300, "Headphones": 100, "Charger": 25,
    "T-shirt": 20, "Jeans": 50, "Jacket": 80, "Shoes": 60, "Hat": 15,
    "Python Book": 45, "History Book": 30, "Novel": 25, "Cookbook": 35,
}

def generate_order():
    category = random.choice(list(ITEMS.keys()))
    item = random.choice(ITEMS[category])
    price = PRICES[item]
    quantity = random.randint(1, 5)
    total = price * quantity
    return {
        "customer_name": random.choice(["Alice", "Bob", "Charlie", "Diana", "Eve"]),
        "item": item,
        "category": category,
        "price": price,
        "quantity": quantity,
        "total": total,
    }

def fill_database(n=100):
    db = SessionLocal()
    for _ in range(n):
        order_data = generate_order()
        order = Order(**order_data)
        db.add(order)
    db.commit()
    db.close()