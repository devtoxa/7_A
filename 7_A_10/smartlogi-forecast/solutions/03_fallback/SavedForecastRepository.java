package com.bsp.logi.forecast;

import com.bsp.logi.forecast.dto.Dtos.ActualPoint;
import com.bsp.logi.forecast.dto.Dtos.PredictPoint;
import java.math.BigDecimal;
import java.sql.Connection;
import java.time.LocalDate;
import java.util.List;
import javax.sql.DataSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

/**
 * [강사용 완성본] 3회차 심화 과제 — 폴백 저장소.
 *
 * AI 서버(FastAPI)가 완전히 죽어도, 배치가 미리 저장해 둔 prediction_result 를
 * 직접 읽어 "source":"CACHED" 로 화면을 그립니다.
 * SQLite(smartlogi.db) 와 PostgreSQL 모두에서 동작합니다.
 */
@Repository
public class SavedForecastRepository {

    private final JdbcTemplate jdbc;
    private final boolean sqlite;     // SQLite 는 날짜를 'YYYY-MM-DD' 문자열로 저장합니다

    public SavedForecastRepository(JdbcTemplate jdbc, DataSource ds) throws Exception {
        this.jdbc = jdbc;
        try (Connection c = ds.getConnection()) {
            this.sqlite = c.getMetaData().getDatabaseProductName().toLowerCase().contains("sqlite");
        }
    }

    /** DB 종류에 맞게 날짜 파라미터를 넘깁니다 */
    private Object d(LocalDate date) {
        return sqlite ? date.toString() : date;
    }

    /** 기준일 이후를 예측한 가장 최근 배치의 결과를 days 개 읽습니다 */
    public List<PredictPoint> findPredictions(String skuCode, LocalDate baseDate, int days) {
        String sql = """
                SELECT target_date, predicted_qty
                  FROM prediction_result
                 WHERE sku_code = ?
                   AND target_date > ?
                   AND predicted_at = (SELECT MAX(predicted_at) FROM prediction_result
                                        WHERE sku_code = ? AND target_date > ?)
                 ORDER BY target_date
                 LIMIT ?""";
        return jdbc.query(sql, (rs, i) -> new PredictPoint(
                        LocalDate.parse(rs.getString(1).substring(0, 10)),
                        BigDecimal.valueOf(rs.getDouble(2))),
                skuCode, d(baseDate), skuCode, d(baseDate), days);
    }

    /** 기준일까지 최근 days 일의 실적 (차트의 실적 선) */
    public List<ActualPoint> findActuals(String skuCode, LocalDate baseDate, int days) {
        String sql = """
                SELECT sale_date, qty
                  FROM sales_actual
                 WHERE sku_code = ? AND sale_date BETWEEN ? AND ?
                 ORDER BY sale_date""";
        return jdbc.query(sql, (rs, i) -> new ActualPoint(
                        LocalDate.parse(rs.getString(1).substring(0, 10)),
                        BigDecimal.valueOf(rs.getDouble(2))),
                skuCode, d(baseDate.minusDays(days - 1)), d(baseDate));
    }

    public String lastModelVersion(String skuCode) {
        List<String> v = jdbc.queryForList("""
                SELECT model_version FROM prediction_result
                 WHERE sku_code = ? ORDER BY predicted_at DESC LIMIT 1""", String.class, skuCode);
        return v.isEmpty() ? "unknown" : v.get(0);
    }

    public String lastPredictedAt(String skuCode) {
        List<String> v = jdbc.queryForList("""
                SELECT MAX(predicted_at) FROM prediction_result
                 WHERE sku_code = ?""", String.class, skuCode);
        return v.isEmpty() || v.get(0) == null ? "-" : v.get(0);
    }

    public BigDecimal safetyStock(String skuCode) {
        return BigDecimal.ZERO;     // 8회차에서 계산 결과로 채웁니다
    }
}
