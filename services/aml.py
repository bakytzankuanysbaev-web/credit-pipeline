from utils.helpers import get_db, now, log_event
from utils.logger import get_logger, log_info, log_error
from utils.kafka_client import publish

logger = get_logger("AMLService")


class AMLService:

    # Чёрный список ИИН
    BLACKLIST = ["000000000000"]

    def check(self, application_id):
        print("\n" + "─" * 50)
        print("🔍 AML SERVICE")
        print("─" * 50)

        conn = get_db()
        try:
            app = conn.execute(
                "SELECT * FROM loan_applications WHERE id = ?",
                (application_id,)
            ).fetchone()

            if not app:
                log_error(logger, "AMLService",
                          "Application not found",
                          {"application_id": application_id})
                return None

            conn.execute(
                "UPDATE loan_applications "
                "SET status='AML_CHECK', updated_at=? WHERE id=?",
                (now(), application_id)
            )
            conn.commit()

        except Exception as e:
            log_error(logger, "AMLService", e,
                      {"application_id": application_id})
            return None
        finally:
            conn.close()

        # Проверки AML
        flags = []
        risk_level = "LOW"
        is_suspicious = False

        # Проверка 1: чёрный список
        if app['client_iin'] in self.BLACKLIST:
            flags.append("ИИН в чёрном списке")
            is_suspicious = True
            risk_level = "CRITICAL"

        # Проверка 2: подозрительно большая сумма
        if app['amount'] > 50_000_000:
            flags.append("Сумма превышает 50 млн")
            risk_level = "HIGH"

        # Проверка 3: сумма сильно превышает годовой доход
        annual_income = app['monthly_income'] * 12
        if app['amount'] > annual_income * 10:
            flags.append("Сумма в 10+ раз превышает годовой доход")
            if risk_level == "LOW":
                risk_level = "MEDIUM"

        flags_str = "; ".join(flags) if flags else "Нет"

        # Сохраняем результат в БД
        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO aml_results
                (application_id, is_suspicious,
                 risk_level, flags, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (application_id, int(is_suspicious),
                  risk_level, flags_str, now()))
            conn.commit()
        except Exception as e:
            log_error(logger, "AMLService", e,
                      {"application_id": application_id})
        finally:
            conn.close()

        log_event(application_id, "AMLService", "COMPLETED")

        # Публикуем результат в Kafka
        # DecisionService прочитает это событие
        publish("AML_COMPLETED", {
            "application_id": application_id,
            "is_suspicious":  is_suspicious,
            "risk_level":     risk_level,
            "flags":          flags,
        })

        log_info(logger, "AMLService", "AML_COMPLETED", {
            "application_id": application_id,
            "risk_level":     risk_level,
            "is_suspicious":  is_suspicious,
        })

        print(f"  Риск:          {risk_level}")
        print(f"  Подозрительно: {'ДА ⚠️' if is_suspicious else 'НЕТ ✅'}")
        print(f"  Флаги:         {flags_str}")

        return {
            "is_suspicious": is_suspicious,
            "risk_level":    risk_level,
            "flags":         flags,
        }