package com.bsp.logi.forecast.exception;

import com.bsp.logi.forecast.dto.Dtos.ErrorBody;
import com.bsp.logi.forecast.exception.ForecastExceptions.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** 2회차 응답 규약을 그대로 이어받습니다 — code 는 기계가, message 는 사람이 읽습니다. */
@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(SkuNotFoundException.class)
    public ResponseEntity<ErrorBody> sku(SkuNotFoundException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND)
                .body(new ErrorBody("SKU_NOT_FOUND", e.getMessage()));
    }

    @ExceptionHandler(NotEnoughHistoryException.class)
    public ResponseEntity<ErrorBody> history(NotEnoughHistoryException e) {
        return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY)
                .body(new ErrorBody("NOT_ENOUGH_HISTORY", e.getMessage()));
    }

    @ExceptionHandler(ForecastUnavailableException.class)
    public ResponseEntity<ErrorBody> unavailable(ForecastUnavailableException e) {
        log.error("예측을 제공할 수 없습니다", e);
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(new ErrorBody("FORECAST_UNAVAILABLE", e.getMessage()));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorBody> etc(Exception e) {
        log.error("처리 중 오류", e);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(new ErrorBody("INTERNAL_ERROR", "처리 중 오류가 발생했습니다"));
    }
}
