# E-Commerce Order System with Metrics

Учебный проект для тренинга. Представляет собой бэкенд интернет-магазина с генерацией заказов, бизнес-метриками, структурированным логированием и имитацией сбоев.

---

## Быстрый старт

1. Склонируйте или распакуйте архив.
2. Перейдите в папку проекта.
3. Запустите:
   ```bash
   docker-compose up -d --build
4. Откройте http://localhost:8000/docs для Swagger-документации.

## Эндпоинты
| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/` | Приветствие |
| `POST` | `/orders/generate` | Создать случайный заказ (может вернуть 500) |
| `POST` | `/orders/fill/{n}` | Создать n заказов (макс. 1000) |
| `GET` | `/orders/stats` | Получить общее количество заказов и средний чек |
| `GET` | `/orders/top` | Топ-5 товаров по количеству продаж |
| `GET` | `/health` | Healthcheck (может задерживаться или возвращать 503) |
| `GET` | `/simulate/slow` | Имитация медленного ответа |
| `GET` | `/simulate/crash` | Имитация падения контейнера |
| `GET` | `/metrics` | Метрики в формате Prometheus |

## Метрики Prometheus
| Метрика | Тип | Описание |
|---------|-----|----------|
| `orders_by_category_total` | `Counter` | Количество заказов по категориям (electronics, clothing, books) |
| `order_total_histogram` | `Histogram` | Распределение сумм заказов |
| `total_orders_gauge` | `Gauge` | Текущее количество заказов в БД |
| `average_order_value` | `Gauge` | Средняя стоимость заказа |
| `active_requests` | `Gauge` | Текущее количество обрабатываемых запросов |
| `http_errors_total` | `Counter` | Количество HTTP-ошибок по коду |
| `crash_calls_total` | `Counter` | Количество вызовов `/simulate/crash` |
| `health_check_total` | `Counter` | Количество проверок здоровья по статусу |
| `health_check_duration_seconds` | `Histogram` | Время ответа healthcheck |

## Переменные окружения
| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `LOG_LEVEL` | `INFO` | Уровень логирования (DEBUG, INFO, WARNING, ERROR) |
| `LOG_FILE` | (не задан) | Путь к файлу логов (если не задан – только stdout) |
| `ERROR_RATE` | `0.1` | Вероятность ошибки в `/orders/generate` |
| `SLOW_RATE` | `0.3` | Вероятность медленного ответа в `/simulate/slow` |
| `SLOW_MIN` | `5` | Минимальная задержка в секундах |
| `SLOW_MAX` | `10` | Максимальная задержка в секундах |
| `HEALTH_SLOW_RATE` | `0.3` | Вероятность задержки в `/health` |
| `HEALTH_SLOW_MIN` | `2` | Минимальная задержка healthcheck |
| `HEALTH_SLOW_MAX` | `5` | Максимальная задержка healthcheck |
| `HEALTH_ERROR_RATE` | `0.1` | Вероятность ошибки 503 в `/health` |
| `ENABLE_LOAD_GENERATOR` | `true` | Включить автоматическую генерацию заказов (фон) |
| `DATABASE_URL` | `sqlite:///./data/orders.db` | URL подключения к БД (можно заменить на PostgreSQL) |

## Дополнительно
* Prometheus доступен по адресу http://localhost:9090.

* Grafana доступна по адресу http://localhost:3001 (логин admin, пароль admin).

* Swagger – http://localhost:8000/docs.

## Лицензия
Проект создан для учебных целей. Свободно используется и модифицируется.

## Как упаковать архив

1. Создайте папку `fastapi-metrics-playground`.
2. Скопируйте все файлы по структуре выше.
3. Убедитесь, что файл `entrypoint.sh` имеет права на выполнение (в Linux: `chmod +x entrypoint.sh`).
4. Заархивируйте папку (ZIP или TAR.GZ) и отправьте команде.

## Задания для изучения материала
* Настройка алертов
Создайте правило в Prometheus: если http_errors_total превышает 5 за минуту – отправить уведомление в Slack.

* Дашборд в Grafana
Постройте дашборд с графиками: orders_by_category_total (столбчатая диаграмма), total_orders_gauge (линия), average_order_value (линия). Добавьте панель с последними ошибками.

* Настройка probes в Kubernetes
Используя эндпоинт /health, напишите livenessProbe и readinessProbe с правильными timeoutSeconds и failureThreshold, учитывая возможные задержки.

* Миграции базы данных
Добавьте новое поле customer_email в модель Order, создайте миграцию с Alembic и примените её без остановки приложения.

* Деплой в облако
Разверните проект в любом облаке (AWS, GCP, Yandex Cloud) с использованием Docker Compose или Kubernetes.

* Кастомизация метрик
Добавьте новую метрику – количество заказов за последние 5 минут (скользящее окно) и выведите её в Grafana.

## Удачи в освоении мониторинга и DevOps-практик!
