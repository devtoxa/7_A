"""2회차: 실패를 구분해서 알리기 위한 예외 계층."""


class ForecastError(Exception):
    status_code = 500
    code = "INTERNAL_ERROR"
    message = "처리 중 오류가 발생했습니다"


class SkuNotFound(ForecastError):
    status_code, code = 404, "SKU_NOT_FOUND"

    def __init__(self, sku: str):
        self.message = f"등록되지 않은 품목입니다: {sku}"
        super().__init__(self.message)


class NotEnoughHistory(ForecastError):
    status_code, code = 422, "NOT_ENOUGH_HISTORY"

    def __init__(self, need: int, got: int):
        self.message = f"최소 {need}일치 실적이 필요합니다 (현재 {got}일)"
        super().__init__(self.message)


class ModelNotLoaded(ForecastError):
    status_code, code = 503, "MODEL_NOT_LOADED"
    message = "모델이 아직 준비되지 않았습니다"


class ModelNotFound(ForecastError):
    status_code, code = 404, "MODEL_NOT_FOUND"

    def __init__(self, version: str):
        self.message = f"등록되지 않은 모델 버전입니다: {version}"
        super().__init__(self.message)


class SuggestionNotFound(ForecastError):
    """9회차: 품목은 있지만 그 날짜에 발주 제안이 없을 때 (가용재고가 ROP 이상)"""
    status_code, code = 404, "SUGGESTION_NOT_FOUND"

    def __init__(self, sku: str, base_date):
        self.message = f"{base_date} 발주 제안이 없는 품목입니다: {sku} (가용재고가 재주문점 이상)"
        super().__init__(self.message)
