package com.bsp.logi.forecast.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

/** 3회차: FastAPI 와 주고받는 형식. snake_case ↔ camelCase 매핑이 핵심입니다. */
public class Dtos {

    public record PredictRequest(
            @JsonProperty("sku_code") String skuCode,
            @JsonProperty("base_date") LocalDate baseDate,
            int horizon) {}

    public record PredictPoint(
            @JsonProperty("target_date") LocalDate targetDate,
            @JsonProperty("predicted_qty") BigDecimal predictedQty) {}

    public record PredictResponse(
            @JsonProperty("sku_code") String skuCode,
            @JsonProperty("model_version") String modelVersion,
            List<PredictPoint> predictions) {}

    public record MetricPoint(
            @JsonProperty("metric_date") LocalDate metricDate,
            @JsonProperty("horizon_days") Integer horizonDays,
            BigDecimal mape,
            BigDecimal wape,
            @JsonProperty("sample_count") Integer sampleCount) {}

    /** 4회차: 차트의 실적 선 */
    public record ActualPoint(LocalDate date, BigDecimal qty) {}

    /** 화면에 내려보내는 최종 형태 (3회차 · 4회차에 actuals 추가) */
    public record ForecastView(
            String skuCode,
            String source,            // LIVE | CACHED
            String modelVersion,
            String basedOn,
            BigDecimal safetyStock,
            List<PredictPoint> predictions,
            List<ActualPoint> actuals) {}

    public record ErrorBody(String code, String message) {}
}
