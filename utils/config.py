import os

# Определяем какую среду использовать
# По умолчанию — dev
ENV = os.getenv("ENV", "dev")

# Загружаем нужный файл
env_file = f".env.{ENV}"

# Читаем файл и устанавливаем переменные
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

# Настройки приложения
DATABASE_URL = os.getenv("DATABASE_URL", "credit_pipeline.db")
KAFKA_HOST   = os.getenv("KAFKA_HOST",   "localhost:9092")
DEBUG        = os.getenv("DEBUG",        "true") == "true"
ENV_NAME     = os.getenv("ENV_NAME",     "development")

print(f"⚙️  Среда: {ENV_NAME} | БД: {DATABASE_URL} | Kafka: {KAFKA_HOST}")

MAX_ACTIVE_LOANS = int(os.getenv("MAX_ACTIVE_LOANS", "3"))
MAX_TOTAL_AMOUNT = int(os.getenv("MAX_TOTAL_AMOUNT", "15000000"))