# """
# PLAYGROUND — здесь экспериментируем с кодом
# Запуск: python playground.py
# """
#
# from database.models import init_db
# from services.application import ApplicationService
# from services.scoring import ScoringService
# from services.aml import AMLService
# from services.decision import DecisionService
# from utils.helpers import get_db
#
# # Инициализируем БД
# init_db()
#
#
# # ══════════════════════════════════════════════
# # ЭКСПЕРИМЕНТ 1 — разные суммы кредита
# # Смотрим как меняется решение
# # ══════════════════════════════════════════════
# def experiment_amounts():
#     print("\n" + "═"*50)
#     print("ЭКСПЕРИМЕНТ 1: Разные суммы кредита")
#     print("═"*50)
#
#     sumy = [500_000, 1_000_000, 5_000_000, 10_000_000]
#
#     for amount in sumy:
#         app_id = ApplicationService().create_application(
#             client_iin     = f"93011230000{amount}",
#             client_name    = f"Клиент сумма {amount:,}",
#             amount         = amount,
#             term_months    = 24,
#             monthly_income = 300_000
#         )
#         scoring  = ScoringService().calculate_score(app_id)
#         aml      = AMLService().check(app_id)
#         decision = DecisionService().make_decision(app_id, scoring, aml)
#
#         print(f"\n  Сумма: {amount:>12,} KZT | "
#               f"DTI: {scoring['dti']:>6.1%} | "
#               f"Балл: {scoring['score']:>3} | "
#               f"Решение: {decision['decision']}")
#
#
# # ══════════════════════════════════════════════
# # ЭКСПЕРИМЕНТ 2 — разный доход
# # При одинаковой сумме меняем доход
# # ══════════════════════════════════════════════
# # def experiment_income():
# #     print("\n" + "═"*50)
# #     print("ЭКСПЕРИМЕНТ 2: Разный доход клиента")
# #     print("═"*50)
# #
# #     dohody = [100_000, 200_000, 400_000, 800_000, 1_500_000]
# #
# #     for income in dohody:
# #         app_id = ApplicationService().create_application(
# #             client_iin     = f"88052340000{income}",
# #             client_name    = f"Клиент доход {income:,}",
# #             amount         = 3_000_000,
# #             term_months    = 36,
# #             monthly_income = income
# #         )
# #         scoring  = ScoringService().calculate_score(app_id)
# #         aml      = AMLService().check(app_id)
# #         decision = DecisionService().make_decision(app_id, scoring, aml)
# #
# #         print(f"\n  Доход: {income:>10,} KZT | "
# #               f"DTI: {scoring['dti']:>6.1%} | "
# #               f"Балл: {scoring['score']:>3} | "
# #               f"Решение: {decision['decision']}")
# #
# #
# # # ══════════════════════════════════════════════
# # # ЭКСПЕРИМЕНТ 3 — разные сроки
# # # ══════════════════════════════════════════════
# # def experiment_terms():
# #     print("\n" + "═"*50)
# #     print("ЭКСПЕРИМЕНТ 3: Разные сроки кредита")
# #     print("═"*50)
# #
# #     sroki = [6, 12, 24, 36, 48, 60]
# #
# #     for term in sroki:
# #         app_id = ApplicationService().create_application(
# #             client_iin     = f"9501045000{term:02d}",
# #             client_name    = f"Клиент срок {term}м",
# #             amount         = 3_000_000,
# #             term_months    = term,
# #             monthly_income = 400_000
# #         )
# #         scoring  = ScoringService().calculate_score(app_id)
# #         aml      = AMLService().check(app_id)
# #         decision = DecisionService().make_decision(app_id, scoring, aml)
# #
# #         monthly = 3_000_000 / term
# #         print(f"\n  Срок: {term:>3} мес | "
# #               f"Платёж: {monthly:>10,.0f} KZT | "
# #               f"DTI: {scoring['dti']:>6.1%} | "
# #               f"Решение: {decision['decision']}")
# #
# #
# # # ══════════════════════════════════════════════
# # # ЭКСПЕРИМЕНТ 4 — смотрим статистику в БД
# # # ══════════════════════════════════════════════
# # def show_stats():
# #     print("\n" + "═"*50)
# #     print("СТАТИСТИКА ИЗ БД")
# #     print("═"*50)
# #
# #     conn = get_db()
# #
# #     # Сколько одобрено/отказано
# #     stats = conn.execute("""
# #         SELECT
# #             status,
# #             COUNT(*)      AS count,
# #             AVG(amount)   AS avg_amount,
# #             MIN(amount)   AS min_amount,
# #             MAX(amount)   AS max_amount
# #         FROM loan_applications
# #         GROUP BY status
# #         ORDER BY count DESC
# #     """).fetchall()
# #
# #     print("\n  По статусам:")
# #     for s in stats:
# #         print(f"  {s['status']:<12} | "
# #               f"Кол-во: {s['count']:>3} | "
# #               f"Средняя: {s['avg_amount']:>12,.0f} KZT | "
# #               f"Мин: {s['min_amount']:>10,.0f} | "
# #               f"Макс: {s['max_amount']:>10,.0f}")
# #
# #     # Распределение скоринговых баллов
# #     scores = conn.execute("""
# #         SELECT
# #             CASE
# #                 WHEN score >= 750 THEN 'Отличный (750-850)'
# #                 WHEN score >= 650 THEN 'Хороший  (650-749)'
# #                 WHEN score >= 500 THEN 'Средний  (500-649)'
# #                 ELSE                   'Плохой   (0-499)  '
# #             END AS category,
# #             COUNT(*) AS count,
# #             AVG(score) AS avg_score
# #         FROM scoring_results
# #         GROUP BY category
# #         ORDER BY avg_score DESC
# #     """).fetchall()
# #
# #     print("\n  Распределение скоринга:")
# #     for s in scores:
# #         print(f"  {s['category']} | "
# #               f"Кол-во: {s['count']:>3} | "
# #               f"Средний балл: {s['avg_score']:>5.0f}")
# #
# #     # Топ процентных ставок
# #     rates = conn.execute("""
# #         SELECT
# #             interest_rate,
# #             COUNT(*) AS count
# #         FROM credit_decisions
# #         WHERE decision = 'APPROVED'
# #         GROUP BY interest_rate
# #         ORDER BY interest_rate
# #     """).fetchall()
# #
# #     print("\n  Одобренные по ставкам:")
# #     for r in rates:
# #         if r['interest_rate']:
# #             print(f"  Ставка {r['interest_rate']}% | "
# #                   f"Кол-во: {r['count']}")
# #
# #     conn.close()
# #
#
# # ══════════════════════════════════════════════
# # ЗАПУСК ЭКСПЕРИМЕНТОВ
# # ══════════════════════════════════════════════
# if __name__ == "__main__":
#
#     # Раскомментируй тот эксперимент который хочешь запустить
#
#     experiment_amounts()   # ← разные суммы
#     # experiment_income()  # ← разный доход
#     # experiment_terms()   # ← разные сроки
#     # show_stats()         # ← статистика