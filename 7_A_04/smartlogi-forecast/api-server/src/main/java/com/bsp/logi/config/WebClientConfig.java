package com.bsp.logi.config;

import io.netty.channel.ChannelOption;
import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.reactive.ReactorClientHttpConnector;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.netty.http.client.HttpClient;

/** 3회차: AI 서버 호출용 WebClient. 타임아웃을 반드시 겁니다. */
@Configuration
public class WebClientConfig {

    @Bean
    public WebClient forecastWebClient(
            WebClient.Builder builder,
            @Value("${forecast.ai-base-url}") String baseUrl,
            @Value("${forecast.connect-timeout-ms}") int connectMs,
            @Value("${forecast.response-timeout-ms}") int responseMs) {

        HttpClient http = HttpClient.create()
                .option(ChannelOption.CONNECT_TIMEOUT_MILLIS, connectMs)
                .responseTimeout(Duration.ofMillis(responseMs));

        // 스프링이 만들어 둔 Builder 를 받아 씁니다.
        // WebClient.builder() 로 새로 만들면 LocalDate 가 [2026,3,30] 배열로 나가 FastAPI 가 422 를 돌려줍니다.
        return builder
                .baseUrl(baseUrl)
                .clientConnector(new ReactorClientHttpConnector(http))
                .build();
    }
}
