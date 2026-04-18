from utils.helpers import get_db
from utils.config import MAX_ACTIVE_LOANS, MAX_TOTAL_AMOUNT
from utils.logger import get_logger, log_info

logger = get_logger("LimitService")


class LimitService:

    def check_limits(self, client_iin, new_amount):
        conn = get_db()
        result = conn.execute("""
            SELECT
                COUNT(*)    AS active_loans,
                SUM(amount) AS total_amount
            FROM loan_applications
            WHERE client_iin = ?
              AND status = 'APPROVED'
        """, (client_iin,)).fetchone()
        conn.close()

        active_loans = result["active_loans"] or 0
        total_amount = result["total_amount"] or 0

        if active_loans >= MAX_ACTIVE_LOANS:
            return {
                "allowed": False,
                "reason":  f"Превышен лимит активных кредитов "
                           f"({active_loans}/{MAX_ACTIVE_LOANS})"
            }

        if total_amount + new_amount > MAX_TOTAL_AMOUNT:
            return {
                "allowed": False,
                "reason":  f"Превышен общий лимит долга"
            }

        log_info(logger, "LimitService", "LIMITS_OK", {
            "client_iin":  client_iin,
            "active_loans": active_loans,
        })
        return {"allowed": True, "reason": "Лимиты в норме"}