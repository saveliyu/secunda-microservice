# Payment Processing Service

Асинхронный микросервис обработки платежей: принимает запрос на оплату, эмулирует обработку через внешний платёжный шлюз и уведомляет клиента о результате через webhook.

## Стек

- **FastAPI** + Pydantic v2
- **SQLAlchemy 2.0** (async)
- **PostgreSQL**
- **RabbitMQ** (FastStream) + плагин [rabbitmq-delayed-message-exchange](https://github.com/rabbitmq/rabbitmq-delayed-message-exchange)
- **Alembic** — миграции
- **Docker / docker-compose**
- **StructLog** - все стандартные логи заменены

### Почему delayed-message exchange, а не classic TTL+DLX

Изначальный вариант держал retry-очередь на комбинации `x-message-ttl` + `x-dead-letter-exchange`. У классических очередей RabbitMQ истечение TTL сообщения в голове очереди — это best-effort механизм: без активности (публикаций/чтения) в очереди истёкшее сообщение может пролежать заметно дольше номинального TTL. На практике задержка "2 секунды" превращалась в 40–60 секунд.

Решение — `x-delayed-message` exchange (плагин `rabbitmq_delayed_message_exchange`): задержка считается сразу в момент публикации через заголовок `x-delay`, независимо от активности очереди. Задержки в тестах получились ровно 2000мс / 4000мс / 8000мс, как и требовалось.

> Используется готовый образ `heidiks/rabbitmq-delayed-message-exchange:3.13.3-management`, который уже включает совместимую сборку плагина — без ручной сборки Dockerfile.

## Запуск

```bash
git clone <repo>
cd <repo>
cp .env.example .env   # при необходимости поправить значения
docker compose up --build
docker compose logs -f api consumer
```

## API

Все эндпоинты требуют заголовок `X-API-Key`, ключ указывается в `.env`

### Создать платёж
![img.png](img.png)

**Ответ `202 Accepted`:**
```json
{
  "payment_id": 380,
  "status": "PENDING",
  "created_at": "2026-08-25T13:17:49.293119"
}
```

Повторный запрос с тем же `Idempotency-Key` возвращает уже существующий платёж без создания нового — проверено под конкурентной нагрузкой (несколько параллельных запросов с одинаковым ключом создают ровно одну запись).

### Получить платёж
![img_1.png](img_1.png)

```json
{
  "id": 380,
  "amount": "1.00",
  "currency": "RUB",
  "description": "string",
  "meta_data": {
    "additionalProp1": {}
  },
  "status": "SUCCEEDED",
  "webhook_url": "http://host.docker.internal:8080/privet",
  "created_at": "2026-08-25T13:17:49.293119",
  "processed_at": null
}
```

## Гарантии доставки

- **Outbox pattern.** Создание платежа и запись события в `outbox` происходят в одной БД-транзакции. Фоновый relay-loop вычитывает `PENDING`-события пачками по 50 с `SELECT ... FOR UPDATE SKIP LOCKED` (защита от повторной публикации при нескольких инстансах consumer) и публикует их в RabbitMQ.
- **Idempotency key.** Уникальный индекс на `idempotency_key` в таблице `payments`; повторный запрос с тем же ключом возвращает существующий платёж, дублей не создаётся.
- **Retry с экспоненциальным backoff.** 3 попытки обработки, задержки 2с / 4с / 8с — через delayed-message exchange.
- **Webhook retry.** Отдельная retry-логика при отправке webhook-уведомления (независима от retry обработки самого платежа).
- **DLQ.** Сообщения, не обработанные за 3 попытки, публикуются в `payments.new.dlq`, платёж помечается `status=failed`.

## Тестирование вручную

Быстрая проверка happy-path:
```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "X-API-Key: <ключ>" \
  -H "Idempotency-Key: test-key-1" \
  -H "Content-Type: application/json" \
  -d '{"amount": "100.00", "currency": "RUB", "description": "test", "webhook_url": "https://webhook.site/<uuid>"}'
```

Проверка идемпотентности (тот же запрос второй раз — payment_id должен совпасть):
```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "X-API-Key: <ключ>" \
  -H "Idempotency-Key: test-key-1" \
  -H "Content-Type: application/json" \
  -d '{"amount": "100.00", "currency": "RUB", "description": "test", "webhook_url": "https://webhook.site/<uuid>"}'
```

Проверка статуса:
```bash
curl http://localhost:8000/api/v1/payments/1 -H "X-API-Key: <ключ>"
```

Логи по сервисам:
```bash
docker compose logs -f consumer
docker compose logs -f api
```

```bash
api-1       | 2026-08-25 13:21:37 [info     ] request                        duration_ms=33 method=POST operation_id=a60953fa path=/api/v1/payment/ status=202
consumer-1  | 2026-08-25 13:21:37 [info     ] Outbox published 1 events     
consumer-1  | 2026-08-25 13:21:40 [info     ] Payment processed              duration_ms=2299 operation_id=a60953fa payment_id=381 success=True
```

Management UI RabbitMQ (очереди, exchange'ы, счётчики сообщений): `http://localhost:15672` (guest/guest по умолчанию).