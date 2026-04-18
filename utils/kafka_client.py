import json
from kafka import KafkaProducer, KafkaConsumer
from utils.logger import get_logger, log_error, log_info
from utils.config import KAFKA_HOST

logger = get_logger("KafkaClient")

# Адрес нашей Kafka из docker-compose
KAFKA_BOOTSTRAP = KAFKA_HOST

# Названия топиков — как папки для сообщений
TOPICS = {
    "APPLICATION_CREATED": "credit.application.created",
    "SCORING_COMPLETED":   "credit.scoring.completed",
    "AML_COMPLETED":       "credit.aml.completed",
    "DECISION_MADE":       "credit.decision.made",
}


def get_producer():
    """
    Producer — отправляет сообщения в Kafka.

    value_serializer — конвертирует Python словарь в JSON байты.
    Kafka работает с байтами, не со строками.
    """
    return KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP,
        value_serializer=lambda v: json.dumps(
            v, ensure_ascii=False
        ).encode("utf-8"),
    )


def publish(topic_key, message):
    """
    Публикуем событие в топик.

    topic_key  — ключ из словаря TOPICS
    message    — Python словарь с данными события
    """
    topic = TOPICS.get(topic_key)
    if not topic:
        logger.error(f"Неизвестный топик: {topic_key}")
        return False

    try:
        producer = get_producer()
        producer.send(topic, value=message)
        producer.flush()   # ждём пока сообщение точно отправится
        producer.close()

        log_info(logger, "KafkaClient", "MESSAGE_PUBLISHED", {
            "topic":   topic,
            "message": message,
        })
        print(f"  📨 Kafka → [{topic}]: {message}")
        return True

    except Exception as e:
        log_error(logger, "KafkaClient", e, {
            "topic":   topic,
            "message": message,
        })
        print(f"  ❌ Kafka ошибка: {e}")
        return False


def consume(topic_key, timeout_ms=5000):
    """
    Читаем сообщения из топика.

    timeout_ms — сколько миллисекунд ждать сообщений.
    Если за это время ничего не пришло — возвращаем пустой список.
    """
    topic = TOPICS.get(topic_key)
    if not topic:
        return []

    messages = []
    try:
        consumer = KafkaConsumer(
            topic,
            bootstrap_servers=KAFKA_BOOTSTRAP,
            auto_offset_reset="earliest",  # читаем с самого начала
            enable_auto_commit=True,
            group_id="credit-pipeline-group",
            value_deserializer=lambda v: json.loads(v.decode("utf-8")),
            consumer_timeout_ms=timeout_ms,
        )

        for msg in consumer:
            messages.append(msg.value)
            log_info(logger, "KafkaClient", "MESSAGE_CONSUMED", {
                "topic":   topic,
                "message": msg.value,
            })

        consumer.close()

    except Exception as e:
        log_error(logger, "KafkaClient", e, {"topic": topic})

    return messages