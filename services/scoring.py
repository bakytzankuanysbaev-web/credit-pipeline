import random
from utils.helpers import get_db, now, log_event
from utils.logger import get_logger, log_info, log_error
from utils.kafka_client import publish

logger = get_logger("ScoringService")


class ScoringService:

    def calculate_score(self, application_id):
        print("\n" + "─" * 50)
        print("📊 SCORING SERVICE")
        print("─" * 50)

        conn = get_db()
        try:
            # Читаем заявку из БД
            app = conn.execute(
                "SELECT * FROM loan_applications WHERE id = ?",
                (application_id,)
            ).fetchone()

            if not app:
                log_error(logger, "ScoringService",
                          "Application not found",
                          {"application_id": application_id})
                return None

            # Обновляем статус
            conn.execute(
                "UPDATE loan_applications "
                "SET status='SCORING', updated_at=? WHERE id=?",
                (now(), application_id)
            )
            conn.commit()

        except Exception as e:
            log_error(logger, "ScoringService", e,
                      {"application_id": application_id})
            return None
        finally:
            conn.close()

        # Считаем DTI
        # DTI = ежемесячный платёж / ежемесячный доход
        monthly_payment = app['amount'] / app['term_months']
        dti = monthly_payment / app['monthly_income']

        # Определяем скоринговый балл по DTI
        if dti < 0.2:
            score = random.randint(700, 850)  # отличный клиент
        elif dti < 0.3:
            score = random.randint(550, 720)  # хороший
        elif dti < 0.4:
            score = random.randint(400, 580)  # средний
        else:
            score = random.randint(200, 420)  # плохой

        decision = "APPROVE" if score >= 500 and dti <= 0.45 else "REJECT"
        reason = f"Балл: {score}, DTI: {dti:.1%}"

        # Сохраняем результат в БД
        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO scoring_results
                (application_id, score, debt_ratio,
                 decision, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (application_id, score,
                  round(dti, 4), decision, reason, now()))
            conn.commit()
        except Exception as e:
            log_error(logger, "ScoringService", e,
                      {"application_id": application_id})
        finally:
            conn.close()

        log_event(application_id, "ScoringService", "COMPLETED")

        # Публикуем результат в Kafka
        # AMLService прочитает это событие
        publish("SCORING_COMPLETED", {
            "application_id": application_id,
            "score":          score,
            "dti":            round(dti, 4),
            "decision":       decision,
            "reason":         reason,
        })

        log_info(logger, "ScoringService", "SCORING_COMPLETED", {
            "application_id": application_id,
            "score":          score,
            "decision":       decision,
        })

        print(f"  DTI:     {dti:.1%}")
        print(f"  Балл:    {score}/850")
        print(f"  Решение: {decision}")

        return {
            "score":    score,
            "dti":      dti,
            "decision": decision,
            "reason":   reason,
        }