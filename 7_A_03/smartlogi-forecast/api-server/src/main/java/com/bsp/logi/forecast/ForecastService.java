package com.bsp.logi.forecast;

import com.bsp.logi.forecast.dto.Dtos.*;
import com.bsp.logi.forecast.exception.ForecastExceptions.*;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * 3회차: 업무 규칙은 여기에 둡니다.
 *  - AI 서버가 죽으면 DB 에 저장된 예측으로 대체합니다 (폴백)
 *  - 사용자 잘못(404 · 422)은 그대로 알립니다
 *  - 8회차의 안전재고선을 함께 실어 화면에 내려보냅니다
 */
@Service
public class ForecastService {

    private static final Logger log = LoggerFactory.getLogger(ForecastService.class);

    private final ForecastClient client;
    private final SavedForecastRepository saved;

    public ForecastService(ForecastClient client, SavedForecastRepository saved) {
        this.client = client;
        this.saved = saved;
    }

    public ForecastView getForecast(String skuCode, LocalDate baseDate, int days) {
        try {
            PredictResponse live = client.predict(skuCode, baseDate, days);
            return new ForecastView(skuCode, "LIVE", live.modelVersion(),
                    baseDate.toString(), safetyStockOf(skuCode), live.predictions(),
                    actualsOf(skuCode, baseDate));

        } catch (SkuNotFoundException | NotEnoughHistoryException e) {
            throw e;                                  // 사용자 잘못은 그대로 알린다

        } catch (Exception e) {                       // 연결 실패 · 타임아웃 · 5xx
            log.warn("AI 서버 호출 실패, DB 값으로 대체합니다: {}", e.toString());
            List<PredictPoint> cached = saved.findPredictions(skuCode, baseDate, days);
            if (cached.isEmpty()) {
                throw new ForecastUnavailableException("예측 정보를 제공할 수 없습니다");
            }
            return new ForecastView(skuCode, "CACHED", saved.lastModelVersion(skuCode),
                    saved.lastPredictedAt(skuCode), safetyStockOf(skuCode), cached,
                    actualsOf(skuCode, baseDate));
        }
    }

    /** 4회차: 실적 선. AI 서버가 안 되면 DB 에서, 그것도 없으면 빈 목록으로 그립니다. */
    private List<ActualPoint> actualsOf(String skuCode, LocalDate baseDate) {
        try {
            return client.actuals(skuCode, baseDate, 14);
        } catch (Exception e) {
            log.warn("실적 조회 실패, DB 값으로 대체합니다: {}", e.toString());
            return saved.findActuals(skuCode, baseDate, 14);
        }
    }

    /** 8회차에서 계산한 값을 읽어옵니다. 자리만 만들어 둔 부분입니다. */
    private BigDecimal safetyStockOf(String skuCode) {
        return saved.safetyStock(skuCode);
    }
}
