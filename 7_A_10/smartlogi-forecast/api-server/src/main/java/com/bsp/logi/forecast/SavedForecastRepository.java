package com.bsp.logi.forecast;

import com.bsp.logi.forecast.dto.Dtos.ActualPoint;
import com.bsp.logi.forecast.dto.Dtos.PredictPoint;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import org.springframework.stereotype.Repository;

/**
 * 폴백용 저장소.
 *
 * 실습 편의를 위해 JPA 대신 AI 서버의 조회 API 를 다시 부르는 형태로 두었습니다.
 * 실제 운영에서는 여기에서 DB(prediction_result)를 직접 읽습니다.
 * 3회차 심화 과제: 이 클래스를 JdbcTemplate 또는 JPA 로 바꿔 보세요.
 * 강사용 완성본: smartlogi-forecast/solutions/03_fallback/
 */
@Repository
public class SavedForecastRepository {

    public List<PredictPoint> findPredictions(String skuCode, LocalDate baseDate, int days) {
        // TODO(3회차 과제): SELECT * FROM prediction_result
        //                   WHERE sku_code = ? AND target_date BETWEEN ? AND ?
        //                   ORDER BY predicted_at DESC LIMIT ?
        return List.of();
    }

    /** 4회차: AI 서버가 죽었을 때 실적 선을 DB 에서 읽습니다 (과제 전에는 빈 목록) */
    public List<ActualPoint> findActuals(String skuCode, LocalDate baseDate, int days) {
        // TODO(3회차 과제): SELECT sale_date, qty FROM sales_actual
        //                   WHERE sku_code = ? AND sale_date BETWEEN ? AND ?
        return List.of();
    }

    public String lastModelVersion(String skuCode) {
        return "unknown";
    }

    public String lastPredictedAt(String skuCode) {
        return "-";
    }

    public BigDecimal safetyStock(String skuCode) {
        return BigDecimal.ZERO;     // 8회차에서 계산 결과로 채웁니다
    }
}
