from utils.helpers import get_db, now, log_event
from utils.logger import get_logger, log_info, log_error
from utils.kafka_client import publish

logger = get_logger("ApplicationService")


class ApplicationService:

    def create_application(self, client_iin, client_name,
                           amount, term_months, monthly_income):
        print("─" * 50)
        print("📥 APPLICATION SERVICE")
        print("─" * 50)

        # Валидация
        if amount <= 0 or monthly_income <= 0:
            log_error(logger, "ApplicationService",
                      "Validation failed",
                      {"amount": amount, "income": monthly_income})
            print("❌ Неверные данные")
            return None

        # Сохраняем в БД
        conn = get_db()
        try:
            cursor = conn.execute("""
                INSERT INTO loan_applications
                (client_iin, client_name, amount, term_months,
                 monthly_income, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'NEW', ?, ?)
            """, (client_iin, client_name, amount,
                  term_months, monthly_income, now(), now()))
            conn.commit()
            app_id = cursor.lastrowid

        except Exception as e:
            log_error(logger, "ApplicationService", e,
                      {"client_iin": client_iin})
            print(f"❌ Ошибка БД: {e}")
            return None
        finally:
            conn.close()

        # Логируем в event_log
        log_event(app_id, "ApplicationService", "CREATED")

        # Публикуем событие в Kafka
        publish("APPLICATION_CREATED", {
            "application_id": app_id,
            "client_name":    client_name,
            "amount":         amount,
            "term_months":    term_months,
            "monthly_income": monthly_income,
            "status":         "NEW",
        })

        log_info(logger, "ApplicationService", "APPLICATION_CREATED",
                 {"application_id": app_id, "amount": amount})

        print(f"  Клиент: {client_name}")
        print(f"  Сумма:  {amount:,.0f} KZT")
        print(f"  ID:     {app_id}")
        return app_id