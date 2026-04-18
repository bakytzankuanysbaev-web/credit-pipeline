from enum import Enum


class ErrorCode(Enum):
    """
    Коды ошибок нашего API.
    Аналитик описывает эти коды в требованиях.
    Разработчик реализует.
    """

    # Ошибки валидации (400)
    VALIDATION_ERROR       = "VALIDATION_ERROR"
    INVALID_AMOUNT         = "INVALID_AMOUNT"
    INVALID_TERM           = "INVALID_TERM"
    INVALID_IIN            = "INVALID_IIN"

    # Ошибки бизнес-логики (422) - можно подобрать другой код, но для примера норм
    SCORING_REJECTED       = "SCORING_REJECTED"
    AML_REJECTED           = "AML_REJECTED"
    INSUFFICIENT_INCOME    = "INSUFFICIENT_INCOME"
    HIGH_DTI               = "HIGH_DTI"

    # Ошибки сервера (500)
    DATABASE_ERROR         = "DATABASE_ERROR"
    KAFKA_ERROR            = "KAFKA_ERROR"
    INTERNAL_ERROR         = "INTERNAL_ERROR"

    # Не найдено (404)
    APPLICATION_NOT_FOUND  = "APPLICATION_NOT_FOUND"


class APIError(Exception):
    """
    Базовый класс ошибки API.
    Все наши ошибки наследуются от него.
    """
    def __init__(self, code: ErrorCode, message: str,
                 status_code: int = 400, details=None):
        self.code        = code
        self.message     = message
        self.status_code = status_code
        self.details     = details
        super().__init__(message)

    def to_dict(self):
        """Конвертируем ошибку в JSON для ответа API."""
        result = {
            "error": {
                "code":    self.code.value,
                "message": self.message,
            }
        }
        if self.details:
            result["error"]["details"] = self.details
        return result


# Готовые ошибки — используем в сервисах
class ValidationError(APIError):
    def __init__(self, message, details=None):
        super().__init__(
            ErrorCode.VALIDATION_ERROR,
            message,
            status_code=400,
            details=details
        )

class NotFoundError(APIError):
    def __init__(self, message):
        super().__init__(
            ErrorCode.APPLICATION_NOT_FOUND,
            message,
            status_code=404
        )

class BusinessError(APIError):
    def __init__(self, code, message):
        super().__init__(code, message, status_code=422)