from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional

from database.models import init_db
from services.application import ApplicationService
from services.scoring import ScoringService
from services.aml import AMLService
from services.decision import DecisionService
from services.notification import NotificationService
from services.limit_service import LimitService
from utils.helpers import get_db
from api.errors import ValidationError, NotFoundError, APIError, BusinessError, ErrorCode

app = FastAPI(
    title="Credit Pipeline API",
    description="Кредитный конвейер — учебный проект",
    version="1.0.0"
)

init_db()


# ── Модели запросов ───────────────────────────────────
class CreateApplicationRequest(BaseModel):
    """
    Тело запроса для создания заявки.
    Field(...) означает что поле обязательное.
    """
    client_iin:     str   = Field(..., example="930112300001",
                                  description="ИИН клиента")
    client_name:    str   = Field(..., example="Бакытжан Куанышбаев",
                                  description="ФИО клиента")
    amount:         float = Field(..., gt=0, example=3000000,
                                  description="Сумма кредита в KZT")
    term_months:    int   = Field(..., example=36,
                                  description="Срок в месяцах")
    monthly_income: float = Field(..., gt=0, example=500000,
                                  description="Ежемесячный доход")


# ── Обработчик ошибок ─────────────────────────────────
@app.exception_handler(APIError)
async def api_error_handler(request, exc: APIError):
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict()
    )


# ── Ручки API ─────────────────────────────────────────

@app.get("/health")
async def health():
    """Проверка что сервер работает."""
    return {"status": "ok", "service": "credit-pipeline"}


@app.post("/api/v1/applications", status_code=201)
async def create_application(body: CreateApplicationRequest):
    """
    Создать заявку на кредит.

    Запускает весь конвейер:
    Заявка → Скоринг → AML → Решение → Уведомление
    """
    # Валидация
    if len(body.client_iin) != 12:
        raise ValidationError(
            "ИИН должен содержать 12 символов",
            details={"field": "client_iin",
                     "value": body.client_iin}
        )

    if body.term_months not in [6, 12, 24, 36, 48, 60]:
        raise ValidationError(
            "Срок должен быть: 6, 12, 24, 36, 48 или 60 месяцев",
            details={"field": "term_months",
                     "allowed": [6, 12, 24, 36, 48, 60]}
        )

    limit_check = LimitService().check_limits(
        body.client_iin, body.amount
    )

    if not limit_check["allowed"]:
        raise BusinessError(
            ErrorCode.VALIDATION_ERROR,
            limit_check["reason"]
        )
    # Запускаем конвейер
    app_id = ApplicationService().create_application(
        body.client_iin, body.client_name,
        body.amount, body.term_months, body.monthly_income
    )

    if not app_id:
        raise ValidationError("Не удалось создать заявку")

    scoring  = ScoringService().calculate_score(app_id)
    aml      = AMLService().check(app_id)
    decision = DecisionService().make_decision(app_id, scoring, aml)
    NotificationService().notify(app_id, decision)

    return {
        "application_id": app_id,
        "decision":       decision["decision"],
        "approved_amount": decision["approved_amount"],
        "interest_rate":  decision["interest_rate"],
        "reason":         decision["reason"],
    }


@app.get("/api/v1/applications/{application_id}")
async def get_application(application_id: int):
    """Получить статус заявки по ID."""
    conn = get_db()
    app = conn.execute(
        "SELECT * FROM loan_applications WHERE id = ?",
        (application_id,)
    ).fetchone()
    conn.close()

    if not app:
        raise NotFoundError(
            f"Заявка {application_id} не найдена"
        )

    return {
        "id":             app["id"],
        "client_name":    app["client_name"],
        "amount":         app["amount"],
        "term_months":    app["term_months"],
        "monthly_income": app["monthly_income"],
        "status":         app["status"],
        "created_at":     app["created_at"],
    }


@app.get("/api/v1/applications/{application_id}/scoring")
async def get_scoring(application_id: int):
    """Получить результат скоринга."""
    conn = get_db()
    result = conn.execute(
        "SELECT * FROM scoring_results WHERE application_id = ?",
        (application_id,)
    ).fetchone()
    conn.close()

    if not result:
        raise NotFoundError(
            f"Скоринг для заявки {application_id} не найден"
        )

    return {
        "application_id": result["application_id"],
        "score":          result["score"],
        "debt_ratio":     result["debt_ratio"],
        "decision":       result["decision"],
        "reason":         result["reason"],
    }


@app.get("/api/v1/applications/{application_id}/decision")
async def get_decision(application_id: int):
    """Получить финальное решение по заявке."""
    conn = get_db()
    result = conn.execute(
        "SELECT * FROM credit_decisions WHERE application_id = ?",
        (application_id,)
    ).fetchone()
    conn.close()

    if not result:
        raise NotFoundError(
            f"Решение по заявке {application_id} не найдено"
        )

    return {
        "application_id":  result["application_id"],
        "decision":        result["decision"],
        "approved_amount": result["approved_amount"],
        "interest_rate":   result["interest_rate"],
        "reason":          result["reason"],
        "created_at":      result["created_at"],
    }


@app.get("/api/v1/applications")
async def list_applications(
    status: Optional[str] = None,
    limit:  int = 10
):
    """
    Список всех заявок.
    Можно фильтровать по статусу: ?status=APPROVED
    """
    conn = get_db()

    if status:
        rows = conn.execute(
            "SELECT * FROM loan_applications "
            "WHERE status = ? ORDER BY id DESC LIMIT ?",
            (status, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM loan_applications "
            "ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()

    conn.close()

    return {
        "total": len(rows),
        "items": [
            {
                "id":          r["id"],
                "client_name": r["client_name"],
                "amount":      r["amount"],
                "status":      r["status"],
                "created_at":  r["created_at"],
            }
            for r in rows
        ]
    }