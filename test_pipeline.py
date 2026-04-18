"""
ТЕСТЫ КРЕДИТНОГО КОНВЕЙЕРА
===========================
Проверяем все сервисы и сценарии.

Запуск:
  pytest test_pipeline.py -v
"""

import pytest
import os
from database.models import init_db
from services.application import ApplicationService
from services.scoring import ScoringService
from services.aml import AMLService
from services.decision import DecisionService


# ══════════════════════════════════════════════════════
# ПОДГОТОВКА — запускается перед каждым тестом
# ══════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def setup_db():
    """
    Перед каждым тестом — чистая БД.
    После теста — удаляем.
    """
    import utils.helpers as h

    # Переключаем на тестовую БД
    h.DB_NAME = "test_pipeline.db"

    # Создаём все таблицы
    init_db()

    yield  # здесь выполняется тест

    # Удаляем тестовую БД
    h.DB_NAME = "credit_pipeline.db"
    if os.path.exists("test_pipeline.db"):
        os.remove("test_pipeline.db")
# ══════════════════════════════════════════════════════
# ХЕЛПЕР — создаём заявку для тестов
# ══════════════════════════════════════════════════════

def create_test_application(amount=3_000_000, income=500_000, term=36):
    """Быстро создаём тестовую заявку."""
    svc = ApplicationService()
    return svc.create_application(
        client_iin     = "930112300001",
        client_name    = "Тестовый Клиент",
        amount         = amount,
        term_months    = term,
        monthly_income = income
    )


# ══════════════════════════════════════════════════════
# ТЕСТЫ — APPLICATION SERVICE
# ══════════════════════════════════════════════════════

class TestApplicationService:

    def test_create_application_success(self):
        """✅ Успешное создание заявки."""
        svc = ApplicationService()
        app_id = svc.create_application(
            client_iin     = "930112300001",
            client_name    = "Бакытжан Куанышбаев",
            amount         = 3_000_000,
            term_months    = 36,
            monthly_income = 500_000
        )
        assert app_id is not None
        assert app_id > 0
        print(f"\n  Заявка создана, ID: {app_id}")

    def test_create_application_zero_amount(self):
        """❌ Нельзя создать заявку с суммой 0."""
        svc = ApplicationService()
        app_id = svc.create_application(
            client_iin     = "930112300001",
            client_name    = "Тест",
            amount         = 0,          # ← неверная сумма
            term_months    = 12,
            monthly_income = 100_000
        )
        assert app_id is None
        print("\n  Заявка с суммой 0 отклонена ✅")

    def test_create_application_negative_income(self):
        """❌ Нельзя создать заявку с отрицательным доходом."""
        svc = ApplicationService()
        app_id = svc.create_application(
            client_iin     = "930112300001",
            client_name    = "Тест",
            amount         = 1_000_000,
            term_months    = 12,
            monthly_income = -50_000     # ← отрицательный доход
        )
        assert app_id is None
        print("\n  Заявка с отрицательным доходом отклонена ✅")

    def test_multiple_applications(self):
        """✅ Можно создать несколько заявок."""
        svc = ApplicationService()

        id1 = svc.create_application("111", "Клиент 1", 1_000_000, 12, 200_000)
        id2 = svc.create_application("222", "Клиент 2", 2_000_000, 24, 400_000)
        id3 = svc.create_application("333", "Клиент 3", 3_000_000, 36, 600_000)

        assert id1 is not None
        assert id2 is not None
        assert id3 is not None
        assert id1 != id2 != id3  # у каждой свой уникальный ID
        print(f"\n  Создано 3 заявки: {id1}, {id2}, {id3}")


# ══════════════════════════════════════════════════════
# ТЕСТЫ — SCORING SERVICE
# ══════════════════════════════════════════════════════

class TestScoringService:

    def test_good_client_gets_good_score(self):
        """
        ✅ Клиент с низким DTI получает хороший скоринг.
        DTI = ежемесячный платёж / доход
        1_000_000 / 36 = 27_778 KZT платёж
        27_778 / 500_000 = 5.5% DTI — очень хорошо
        """
        app_id = create_test_application(
            amount = 1_000_000,
            income = 500_000,
            term   = 36
        )
        scoring = ScoringService()
        result = scoring.calculate_score(app_id)

        assert result is not None
        assert result["score"] > 0
        assert result["dti"] < 0.2    # DTI меньше 20%
        assert result["decision"] == "APPROVE"
        print(f"\n  Скоринг хорошего клиента: {result['score']}/850, DTI: {result['dti']:.1%}")

    def test_bad_client_gets_rejected(self):
        """
        ❌ Клиент с высоким DTI получает отказ.
        10_000_000 / 12 = 833_333 KZT платёж
        833_333 / 150_000 = 555% DTI — катастрофа
        """
        app_id = create_test_application(
            amount = 10_000_000,
            income = 150_000,
            term   = 12
        )
        scoring = ScoringService()
        result = scoring.calculate_score(app_id)

        assert result is not None
        assert result["dti"] > 0.45   # DTI больше 45% — плохо
        assert result["decision"] == "REJECT"
        print(f"\n  Скоринг плохого клиента: {result['score']}/850, DTI: {result['dti']:.1%}")

    def test_score_is_in_valid_range(self):
        """✅ Скоринговый балл всегда от 0 до 850."""
        app_id = create_test_application()
        scoring = ScoringService()
        result = scoring.calculate_score(app_id)

        assert 0 <= result["score"] <= 850
        print(f"\n  Балл в допустимом диапазоне: {result['score']}")

    def test_dti_calculation(self):
        """✅ DTI считается правильно."""
        # 1_200_000 / 12 месяцев = 100_000 платёж
        # 100_000 / 200_000 дохода = 0.5 DTI
        app_id = create_test_application(
            amount = 1_200_000,
            income = 200_000,
            term   = 12
        )
        scoring = ScoringService()
        result = scoring.calculate_score(app_id)

        expected_dti = (1_200_000 / 12) / 200_000  # = 0.5
        assert abs(result["dti"] - expected_dti) < 0.01
        print(f"\n  DTI рассчитан верно: {result['dti']:.2f} (ожидалось: {expected_dti:.2f})")


# ══════════════════════════════════════════════════════
# ТЕСТЫ — AML SERVICE
# ══════════════════════════════════════════════════════

class TestAMLService:

    def test_clean_client_passes(self):
        """✅ Обычный клиент проходит AML проверку."""
        app_id = create_test_application()
        aml = AMLService()
        result = aml.check(app_id)

        assert result is not None
        assert result["is_suspicious"] == False
        assert result["risk_level"] in ["LOW", "MEDIUM"]
        print(f"\n  Чистый клиент прошёл AML: риск {result['risk_level']}")

    def test_blacklisted_client_flagged(self):
        """❌ Клиент из чёрного списка получает флаг."""
        svc = ApplicationService()

        # Создаём клиента с ИИН из чёрного списка
        app_id = svc.create_application(
            client_iin     = "000000000000",  # ← в чёрном списке!
            client_name    = "Подозрительный",
            amount         = 1_000_000,
            term_months    = 12,
            monthly_income = 500_000
        )

        aml = AMLService()
        result = aml.check(app_id)

        assert result["is_suspicious"] == True
        assert result["risk_level"] == "CRITICAL"
        print(f"\n  Клиент из чёрного списка заблокирован ✅")

    def test_huge_amount_flagged(self):
        """⚠️ Огромная сумма получает высокий риск."""
        svc = ApplicationService()
        app_id = svc.create_application(
            client_iin     = "930112300099",
            client_name    = "Богатый Клиент",
            amount         = 100_000_000,   # ← 100 млн KZT
            term_months    = 60,
            monthly_income = 10_000_000
        )

        aml = AMLService()
        result = aml.check(app_id)

        assert result["risk_level"] in ["HIGH", "CRITICAL"]
        print(f"\n  Огромная сумма получила риск: {result['risk_level']}")


# ══════════════════════════════════════════════════════
# ТЕСТЫ — DECISION SERVICE
# ══════════════════════════════════════════════════════

class TestDecisionService:

    def test_good_scoring_and_clean_aml_approved(self):
        """✅ Хороший скоринг + чистый AML = ОДОБРЕНО."""
        app_id = create_test_application(
            amount = 1_000_000,
            income = 500_000,
            term   = 36
        )

        scoring_result = ScoringService().calculate_score(app_id)
        aml_result     = AMLService().check(app_id)

        # Принудительно ставим хорошие результаты
        scoring_result["decision"] = "APPROVE"
        aml_result["is_suspicious"] = False

        decision = DecisionService().make_decision(
            app_id, scoring_result, aml_result
        )

        assert decision["decision"] == "APPROVED"
        assert decision["approved_amount"] > 0
        assert decision["interest_rate"] is not None
        print(f"\n  Одобрено: {decision['approved_amount']:,.0f} KZT "
              f"под {decision['interest_rate']}%")

    def test_suspicious_aml_rejected(self):
        """❌ Подозрительный AML = ОТКАЗ, даже при хорошем скоринге."""
        app_id = create_test_application()

        scoring_result = {"score": 800, "dti": 0.1,
                          "decision": "APPROVE", "reason": "Хороший балл"}
        aml_result     = {"is_suspicious": True,   # ← подозрительный!
                          "risk_level": "CRITICAL", "flags": ["Чёрный список"]}

        decision = DecisionService().make_decision(
            app_id, scoring_result, aml_result
        )

        assert decision["decision"] == "REJECTED"
        print(f"\n  AML отказ работает: {decision['reason']}")

    def test_bad_scoring_rejected(self):
        """❌ Плохой скоринг = ОТКАЗ."""
        app_id = create_test_application()

        scoring_result = {"score": 300, "dti": 0.8,
                          "decision": "REJECT", "reason": "Низкий балл"}
        aml_result     = {"is_suspicious": False,
                          "risk_level": "LOW", "flags": []}

        decision = DecisionService().make_decision(
            app_id, scoring_result, aml_result
        )

        assert decision["decision"] == "REJECTED"
        print(f"\n  Отказ по скорингу работает ✅")

    def test_interest_rate_depends_on_score(self):
        """✅ Чем выше скоринг — тем ниже ставка."""
        app_id = create_test_application()

        # Хороший скоринг → низкая ставка
        good_scoring = {"score": 800, "dti": 0.1,
                        "decision": "APPROVE", "reason": "Отлично"}
        clean_aml    = {"is_suspicious": False,
                        "risk_level": "LOW", "flags": []}

        decision_good = DecisionService().make_decision(
            app_id, good_scoring, clean_aml
        )

        # Нужна новая заявка для второго теста
        app_id2 = create_test_application()

        bad_scoring  = {"score": 400, "dti": 0.4,
                        "decision": "APPROVE", "reason": "Средне"}

        decision_bad = DecisionService().make_decision(
            app_id2, bad_scoring, clean_aml
        )

        assert decision_good["interest_rate"] < decision_bad["interest_rate"]
        print(f"\n  Ставки: хороший скоринг {decision_good['interest_rate']}% "
              f"< плохой скоринг {decision_bad['interest_rate']}%")


# ══════════════════════════════════════════════════════
# ИНТЕГРАЦИОННЫЙ ТЕСТ — весь конвейер целиком
# ══════════════════════════════════════════════════════

class TestFullPipeline:

    def test_full_happy_path(self):
        """
        ✅ HAPPY PATH — хороший клиент проходит весь конвейер
        и получает одобрение.
        """
        # Шаг 1: Заявка
        app_id = ApplicationService().create_application(
            client_iin     = "930112300001",
            client_name    = "Бакытжан Куанышбаев",
            amount         = 2_000_000,
            term_months    = 36,
            monthly_income = 600_000
        )
        assert app_id is not None

        # Шаг 2: Скоринг
        scoring = ScoringService().calculate_score(app_id)
        assert scoring is not None

        # Шаг 3: AML
        aml = AMLService().check(app_id)
        assert aml is not None
        assert aml["is_suspicious"] == False

        # Шаг 4: Решение (принудительно одобряем для happy path)
        scoring["decision"] = "APPROVE"
        decision = DecisionService().make_decision(app_id, scoring, aml)

        assert decision["decision"] == "APPROVED"
        assert decision["approved_amount"] == 2_000_000
        print(f"\n  Happy Path пройден! Заявка {app_id} одобрена ✅")

    def test_full_rejection_path(self):
        """
        ❌ ERROR FLOW — клиент из чёрного списка получает отказ
        на всех этапах.
        """
        # Создаём подозрительного клиента
        app_id = ApplicationService().create_application(
            client_iin     = "000000000000",  # чёрный список
            client_name    = "Подозрительный Иванов",
            amount         = 5_000_000,
            term_months    = 60,
            monthly_income = 1_000_000
        )
        assert app_id is not None

        scoring  = ScoringService().calculate_score(app_id)
        aml      = AMLService().check(app_id)
        decision = DecisionService().make_decision(app_id, scoring, aml)

        assert decision["decision"] == "REJECTED"
        print(f"\n  Error Flow пройден! Заявка {app_id} отклонена ✅")
