from utils.helpers import get_db, now, log_event
from utils.logger import get_logger, log_info, log_error
from utils.kafka_client import publish

logger = get_logger("DecisionService")


class DecisionService:

    # Процентные ставки по скоринговому баллу
    RATES = {
        (750, 850): 14.9,   # отличный скоринг
        (650, 750): 17.9,   # хороший
        (500, 650): 22.9,   # средний
        (0,   500): 27.9,   # плохой
    }

    def make_decision(self, application_id, scoring, aml):
        print("\n" + "─" * 50)
        print("⚖️  DECISION SERVICE")
        print("─" * 50)

        conn = get_db()
        try:
            app = conn.execute(
                "SELECT * FROM loan_applications WHERE id = ?",
                (application_id,)
            ).fetchone()

            if not app:
                log_error(logger, "DecisionService",
                          "Application not found",
                          {"application_id": application_id})
                return None

        except Exception as e:
            log_error(logger, "DecisionService", e,
                      {"application_id": application_id})
            return None
        finally:
            conn.close()

        # Логика принятия решения
        if aml["is_suspicious"]:
            decision = "REJECTED"
            reason = "Отклонено по AML проверке"
            approved_amount = None
            interest_rate = None

        elif scoring["decision"] == "REJECT":
            decision = "REJECTED"
            reason = scoring["reason"]
            approved_amount = None
            interest_rate = None

        else:
            decision = "APPROVED"
            interest_rate = self._get_rate(scoring["score"])
            approved_amount = app['amount']
            reason = f"Одобрено. Ставка {interest_rate}%"

        # Обновляем статус в БД
        status = "APPROVED" if decision == "APPROVED" else "REJECTED"

        conn = get_db()
        try:
            conn.execute(
                "UPDATE loan_applications "
                "SET status=?, updated_at=? WHERE id=?",
                (status, now(), application_id)
            )
            conn.execute("""
                INSERT INTO credit_decisions
                (application_id, decision, approved_amount,
                 interest_rate, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (application_id, decision,
                  approved_amount, interest_rate, reason, now()))
            conn.commit()

        except Exception as e:
            log_error(logger, "DecisionService", e,
                      {"application_id": application_id})
        finally:
            conn.close()

        log_event(application_id, "DecisionService", decision)

        # Публикуем финальное решение в Kafka
        # NotificationService прочитает это событие
        publish("DECISION_MADE", {
            "application_id":  application_id,
            "decision":        decision,
            "approved_amount": approved_amount,
            "interest_rate":   interest_rate,
            "reason":          reason,
        })

        log_info(logger, "DecisionService", f"DECISION_{decision}", {
            "application_id": application_id,
            "decision":       decision,
            "amount":         approved_amount,
            "rate":           interest_rate,
        })

        # Красиво выводим результат
        if decision == "APPROVED":
            monthly = self._monthly_payment(
                approved_amount, interest_rate, app['term_months']
            )
            print(f"  ✅ ОДОБРЕНО")
            print(f"  Сумма:        {approved_amount:,.0f} KZT")
            print(f"  Ставка:       {interest_rate}%")
            print(f"  Платёж/мес:   ~{monthly:,.0f} KZT")
        else:
            print(f"  ❌ ОТКАЗАНО")
            print(f"  Причина: {reason}")

        return {
            "decision":        decision,
            "reason":          reason,
            "approved_amount": approved_amount,
            "interest_rate":   interest_rate,
        }

    def _get_rate(self, score):
        """Определяем ставку по скоринговому баллу."""
        for (lo, hi), rate in self.RATES.items():
            if lo <= score <= hi:
                return rate
        return 27.9

    def _monthly_payment(self, amount, rate, months):
        """
        Аннуитетный платёж — формула как в реальном банке.
        Каждый месяц платишь одинаковую сумму.
        """
        r = rate / 100 / 12   # месячная ставка
        return amount * r / (1 - (1 + r) ** (-months))