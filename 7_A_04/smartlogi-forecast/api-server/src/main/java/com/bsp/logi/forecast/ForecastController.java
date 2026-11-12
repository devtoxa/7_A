package com.bsp.logi.forecast;

import com.bsp.logi.forecast.dto.Dtos.ForecastView;
import com.bsp.logi.forecast.dto.Dtos.MetricPoint;
import java.time.LocalDate;
import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.*;

/** 4회차: React 가 부르는 유일한 주소. 화면은 FastAPI 주소를 알 필요가 없습니다. */
@RestController
@RequestMapping("/api")
public class ForecastController {

    private final ForecastService service;
    private final ForecastClient client;
    private final String baseDate;   // application.yml 의 forecast.base-date (비어 있으면 오늘)

    public ForecastController(ForecastService service, ForecastClient client,
                              @Value("${forecast.base-date:}") String baseDate) {
        this.service = service;
        this.client = client;
        this.baseDate = baseDate;
    }

    @GetMapping("/forecast")
    public ForecastView forecast(@RequestParam String sku,
                                 @RequestParam(defaultValue = "7") int days) {
        LocalDate base = baseDate.isBlank() ? LocalDate.now() : LocalDate.parse(baseDate);
        return service.getForecast(sku, base, days);
    }

    @GetMapping("/metrics/accuracy")
    public List<MetricPoint> accuracy(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) Integer horizon) {
        return client.accuracy(from, to, horizon);
    }
}
