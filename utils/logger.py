import logging
import json
from datetime import datetime

# Пробуем подключить Elasticsearch
# Если недоступен — просто не используем
try:
    from elasticsearch import Elasticsearch
    es = Elasticsearch("http://localhost:9200")
    ES_AVAILABLE = es.ping()
except Exception:
    es = None
    ES_AVAILABLE = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("pipeline.log"),
    ]
)


def get_logger(name):
    return logging.getLogger(name)


def _send_to_elasticsearch(level, service, event, context=None):
    """Отправляем лог в Elasticsearch для анализа."""
    if not ES_AVAILABLE:
        return
    try:
        doc = {
            "timestamp":  datetime.now().isoformat(),
            "level":      level,
            "service":    service,
            "event":      event,
            "context":    context or {},
        }
        es.index(index="credit-pipeline-logs", body=doc)
    except Exception:
        pass  # если ES недоступен — просто пропускаем


def log_info(logger, service, event, context=None):
    details = {
        "service":   service,
        "event":     event,
        "timestamp": datetime.now().isoformat(),
    }
    if context:
        details["context"] = context
    logger.info(json.dumps(details, ensure_ascii=False))
    _send_to_elasticsearch("INFO", service, event, context)


def log_error(logger, service, error, context=None):
    details = {
        "service":   service,
        "error":     str(error),
        "timestamp": datetime.now().isoformat(),
    }
    if context:
        details["context"] = context
    logger.error(json.dumps(details, ensure_ascii=False))
    _send_to_elasticsearch("ERROR", service, str(error), context)