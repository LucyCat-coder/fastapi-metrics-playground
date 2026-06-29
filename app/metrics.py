from prometheus_client import Counter, Histogram, Gauge

# Бизнес-метрики
orders_by_category = Counter('orders_by_category', 'Orders by category', ['category'])
order_total_histogram = Histogram('order_total_histogram', 'Order total value', buckets=[50, 100, 200, 500, 1000])
total_orders_gauge = Gauge('total_orders_gauge', 'Total number of orders in DB')
average_order_value = Gauge('average_order_value', 'Average order value')

# Золотые сигналы
active_requests = Gauge('active_requests', 'Number of currently processing HTTP requests')
http_errors_total = Counter('http_errors_total', 'Total number of HTTP errors', ['status_code'])
crash_calls_total = Counter('crash_calls_total', 'Number of calls to /simulate/crash')

# Healthcheck
health_check_total = Counter('health_check_total', 'Total number of health checks', ['status'])
health_check_duration = Histogram('health_check_duration_seconds', 'Health check duration', buckets=[0.1, 0.5, 1, 2, 5, 10])