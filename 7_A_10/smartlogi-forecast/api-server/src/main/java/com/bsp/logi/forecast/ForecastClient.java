package com.bsp.logi.forecast;

import com.bsp.logi.forecast.dto.Dtos.*;
import com.bsp.logi.forecast.exception.ForecastExceptions.*;
import com.fasterxml.jackson.databind.JsonNode;
import java.time.Duration;
import java.time.LocalDate;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.core.publisher.Mono;
import reactor.util.retry.Retry;

/** 3회차: AI 서버 호출 + 타임아웃 + 재시도 + 오류 번역. */
@Component
public class ForecastClient {

    private static final Logger log = LoggerFactory.getLogger(ForecastClient.class);

    private final WebClient client;
    private final int retryMax;
    private final long backoffMs;

    public ForecastClient(WebClient forecastWebClient,
                          @Value("${forecast.retry-max}") int retryMax,
                          @Value("${forecast.retry-backoff-ms}") long backoffMs) {
        this.client = forecastWebClient;
        this.retryMax = retryMax;
        this.backoffMs = backoffMs;
    }

    public PredictResponse predict(String skuCode, LocalDate baseDate, int horizon) {
        long started = System.currentTimeMillis();
        log.info("call /predict sku={}", skuCode);

        PredictResponse res = client.post()
                .uri("/predict")
                .bodyValue(new PredictRequest(skuCode, baseDate, horizon))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::translate)
                .bodyToMono(PredictResponse.class)
                .retryWhen(Retry.backoff(retryMax, Duration.ofMillis(backoffMs))
                        .filter(this::retryable)
                        .doBeforeRetry(sig -> log.warn("retry {}/{} : {}",
                                sig.totalRetries() + 1, retryMax, sig.failure().toString()))
                        .onRetryExhaustedThrow((spec, signal) -> signal.failure()))
                .block();

        log.info("ok {} points, {}ms",
                res == null ? 0 : res.predictions().size(),
                System.currentTimeMillis() - started);
        return res;
    }

    /** 4회차: 기준일까지 최근 days 일의 실적 (차트의 실적 선) */
    public List<ActualPoint> actuals(String skuCode, LocalDate baseDate, int days) {
        return client.get()
                .uri(b -> b.path("/actuals")
                        .queryParam("sku_code", skuCode)
                        .queryParam("base_date", baseDate)
                        .queryParam("days", days)
                        .build())
                .retrieve()
                .bodyToFlux(ActualPoint.class)
                .collectList()
                .block();
    }

    public List<MetricPoint> accuracy(LocalDate from, LocalDate to, Integer horizon) {
        return client.get()
                .uri(b -> b.path("/metrics/accuracy")
                        .queryParam("date_from", from)
                        .queryParam("date_to", to)
                        .queryParamIfPresent("horizon", java.util.Optional.ofNullable(horizon))
                        .build())
                .retrieve()
                .bodyToFlux(MetricPoint.class)
                .collectList()
                .block();
    }

    /** FastAPI 의 { code, message } 를 Java 예외로 바꿉니다. */
    private Mono<Throwable> translate(org.springframework.web.reactive.function.client.ClientResponse res) {
        return res.bodyToMono(JsonNode.class).map(body -> {
            String code = body.path("code").asText("INTERNAL_ERROR");
            String message = body.path("message").asText("AI 서버 오류");
            return switch (code) {
                case "SKU_NOT_FOUND" -> new SkuNotFoundException(message);
                case "NOT_ENOUGH_HISTORY" -> new NotEnoughHistoryException(message);
                default -> new ForecastServerException(message);
            };
        });
    }

    /** 4xx 는 다시 보내도 결과가 같으므로 재시도하지 않습니다. */
    private boolean retryable(Throwable e) {
        if (e instanceof SkuNotFoundException || e instanceof NotEnoughHistoryException) {
            return false;
        }
        if (e instanceof WebClientResponseException ex) {
            return ex.getStatusCode().is5xxServerError();
        }
        return true;    // 연결 실패 · 타임아웃
    }
}
