package com.bsp.logi.forecast.exception;

/** 3회차: FastAPI 가 보낸 code 를 Java 예외로 번역합니다. */
public class ForecastExceptions {

    public static class SkuNotFoundException extends RuntimeException {
        public SkuNotFoundException(String m) { super(m); }
    }

    public static class NotEnoughHistoryException extends RuntimeException {
        public NotEnoughHistoryException(String m) { super(m); }
    }

    public static class ForecastServerException extends RuntimeException {
        public ForecastServerException(String m) { super(m); }
    }

    public static class ForecastUnavailableException extends RuntimeException {
        public ForecastUnavailableException(String m) { super(m); }
    }
}
