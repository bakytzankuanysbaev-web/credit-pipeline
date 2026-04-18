from utils.helpers import get_db, log_event


class NotificationService:

    def notify(self, application_id, decision):
        print("\n" + "─" * 50)
        print("📱 NOTIFICATION SERVICE")
        print("─" * 50)

        conn = get_db()
        app = conn.execute(
            "SELECT * FROM loan_applications WHERE id = ?",
            (application_id,)
        ).fetchone()
        conn.close()

        if decision["decision"] == "APPROVED":
            sms = (
                f"Уважаемый {app['client_name']}! "
                f"Кредит одобрен на {decision['approved_amount']:,.0f} KZT "
                f"под {decision['interest_rate']}%."
            )
        else:
            sms = (
                f"Уважаемый {app['client_name']}! "
                f"К сожалению, по вашей заявке принято "
                f"отрицательное решение."
            )

        print(f"  SMS: {sms}")
        log_event(application_id, "NotificationService", "SMS_SENT")