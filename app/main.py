import os
import sys
import random
import time
import logging
import json
import threading
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from .database import SessionLocal, engine
from .models import Base, Order
from .generator import generate_order, fill_database
from .metrics import (
    orders_by_category,
    order_total_histogram,
    total_orders_gauge,
    average_order_value,
    active_requests,
    http_errors_total,
    crash_calls_total,
    health_check_total,      # <-- новый импорт
    health_check_duration    # <-- новый импорт
)
from sqlalchemy import func
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# ---------- НАСТРОЙКА JSON-ЛОГИРОВАНИЯ ----------
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "module": record.module,
            "message": record.getMessage(),
            "pathname": record.pathname,
            "lineno": record.lineno,
        }
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data)

# Настройка корневого логгера
logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

if logger.hasHandlers():
    logger.handlers.clear()

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(JSONFormatter())
logger.addHandler(console_handler)

log_file = os.getenv("LOG_FILE")
if log_file:
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)
    logger.info(f"Logging to file: {log_file}")

app_logger = logging.getLogger(__name__)

# ---------- ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ ДЛЯ СБОЕВ ----------
ERROR_RATE = float(os.getenv("ERROR_RATE", "0.1"))
SLOW_RATE = float(os.getenv("SLOW_RATE", "0.3"))
SLOW_MIN = float(os.getenv("SLOW_MIN", "5"))
SLOW_MAX = float(os.getenv("SLOW_MAX", "10"))

# Новые переменные для healthcheck
HEALTH_SLOW_RATE = float(os.getenv("HEALTH_SLOW_RATE", "0.3"))
HEALTH_SLOW_MIN = float(os.getenv("HEALTH_SLOW_MIN", "2"))
HEALTH_SLOW_MAX = float(os.getenv("HEALTH_SLOW_MAX", "5"))
HEALTH_ERROR_RATE = float(os.getenv("HEALTH_ERROR_RATE", "0.1"))

app = FastAPI(title="E-Commerce Order System", version="1.0.0")

# ---------- MIDDLEWARE ----------
@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    active_requests.inc()
    try:
        response = await call_next(request)
        if response.status_code >= 400:
            http_errors_total.labels(status_code=str(response.status_code)).inc()
            app_logger.warning(f"HTTP error {response.status_code} on {request.url.path}")
        return response
    except Exception as e:
        http_errors_total.labels(status_code="500").inc()
        app_logger.error(f"Unhandled exception: {e}", exc_info=True)
        raise
    finally:
        active_requests.dec()

Instrumentator().instrument(app).expose(app)
Base.metadata.create_all(bind=engine)

# ---------- КОРНЕВОЙ ЭНДПОИНТ ----------
@app.get("/")
async def root():
    app_logger.info("Root endpoint called")
    return {"message": "E-Commerce Order System. See /docs for API, /metrics for Prometheus."}

# ---------- ГЕНЕРАЦИЯ ЗАКАЗА ----------
@app.post("/orders/generate")
async def generate_random_order():
    if random.random() < ERROR_RATE:
        app_logger.warning("Random error triggered in /orders/generate")
        raise HTTPException(status_code=500, detail="Random internal error (simulated)")

    order_data = generate_order()
    db = SessionLocal()
    order = Order(**order_data)
    db.add(order)
    db.commit()
    db.refresh(order)
    db.close()

    orders_by_category.labels(category=order_data["category"]).inc()
    order_total_histogram.observe(order_data["total"])

    db = SessionLocal()
    total = db.query(Order).count()
    avg = db.query(func.avg(Order.total)).scalar() or 0
    db.close()
    total_orders_gauge.set(total)
    average_order_value.set(avg)

    app_logger.info(f"Order created: {order.id} - {order.item} (${order.total})")
    return {"status": "order created", "order": order_data}

# ---------- СТАТИСТИКА ----------
@app.get("/orders/stats")
async def stats():
    db = SessionLocal()
    total = db.query(Order).count()
    avg = db.query(func.avg(Order.total)).scalar() or 0
    db.close()
    app_logger.info(f"Stats requested: total={total}, avg={avg:.2f}")
    return {"total_orders": total, "average_order_value": avg}

# ---------- ПАКЕТНАЯ ГЕНЕРАЦИЯ ----------
@app.post("/orders/fill/{n}")
async def fill_orders(n: int):
    if n > 1000:
        raise HTTPException(status_code=400, detail="Max 1000 orders at once")
    app_logger.info(f"Filling database with {n} orders")
    fill_database(n)
    db = SessionLocal()
    total = db.query(Order).count()
    avg = db.query(func.avg(Order.total)).scalar() or 0
    db.close()
    total_orders_gauge.set(total)
    average_order_value.set(avg)
    app_logger.info(f"Database filled: total={total}, avg={avg:.2f}")
    return {"filled": n}

# ---------- ТОП ТОВАРОВ ----------
@app.get("/orders/top")
async def top_items():
    db = SessionLocal()
    try:
        top = db.query(
            Order.item,
            func.sum(Order.quantity).label('total_quantity')
        ).group_by(Order.item).order_by(func.sum(Order.quantity).desc()).limit(5).all()
        result = [{"item": row[0], "total_quantity": row[1]} for row in top]
        app_logger.info(f"Top items requested: {len(result)} items")
        return {"top_items": result}
    finally:
        db.close()

# ---------- ИМИТАЦИЯ СБОЕВ ----------
@app.get("/simulate/crash")
async def simulate_crash():
    crash_calls_total.inc()
    app_logger.critical("Crash endpoint called, exiting process...")
    sys.exit(1)

@app.get("/simulate/slow")
async def simulate_slow():
    if random.random() < SLOW_RATE:
        delay = random.uniform(SLOW_MIN, SLOW_MAX)
        app_logger.warning(f"Slow response triggered, sleeping for {delay:.2f}s")
        time.sleep(delay)
        return {"status": "slow response completed", "delay": delay}
    app_logger.info("Fast response to /simulate/slow")
    return {"status": "fast response", "delay": 0}

# ---------- НОВЫЙ ЭНДПОИНТ HEALTHCHECK ----------
@app.get("/health")
async def health_check():
    """Эндпоинт для liveness/readiness probes. Может задерживаться или возвращать 503."""
    # Замеряем время выполнения
    start_time = time.time()
    
    # Случайная задержка (если сработает)
    if random.random() < HEALTH_SLOW_RATE:
        delay = random.uniform(HEALTH_SLOW_MIN, HEALTH_SLOW_MAX)
        app_logger.warning(f"Healthcheck slow response, sleeping for {delay:.2f}s")
        time.sleep(delay)
    
    # Случайная ошибка (503)
    if random.random() < HEALTH_ERROR_RATE:
        app_logger.warning("Healthcheck returning 503 (unhealthy)")
        duration = time.time() - start_time
        health_check_total.labels(status="503").inc()
        health_check_duration.observe(duration)
        raise HTTPException(status_code=503, detail="Service temporarily unavailable")

    # Всё хорошо
    duration = time.time() - start_time
    health_check_total.labels(status="200").inc()
    health_check_duration.observe(duration)
    app_logger.info(f"Healthcheck OK, duration={duration:.3f}s")
    return {"status": "healthy", "duration": duration}

# ---------- ГЕНЕРАТОР НАГРУЗКИ (ФОНОВЫЙ) ----------
def load_generator():
    while True:
        try:
            for _ in range(random.randint(1, 3)):
                order_data = generate_order()
                db = SessionLocal()
                order = Order(**order_data)
                db.add(order)
                db.commit()
                db.refresh(order)
                db.close()
                orders_by_category.labels(category=order_data["category"]).inc()
                order_total_histogram.observe(order_data["total"])
                db = SessionLocal()
                total = db.query(Order).count()
                avg = db.query(func.avg(Order.total)).scalar() or 0
                db.close()
                total_orders_gauge.set(total)
                average_order_value.set(avg)
                app_logger.info(f"Auto-generated order {order.id} - {order.item} (${order.total})")
            time.sleep(5)
        except Exception as e:
            app_logger.error(f"Load generator error: {e}", exc_info=True)
            time.sleep(5)

if os.getenv("ENABLE_LOAD_GENERATOR", "false").lower() == "true":
    thread = threading.Thread(target=load_generator, daemon=True)
    thread.start()
    app_logger.info("Load generator started, creating orders every 5 seconds")
else:
    app_logger.info("Load generator disabled (set ENABLE_LOAD_GENERATOR=true to enable)")