-- =====================================================================
-- 스마트물류 예측 관리 · 전체 스키마
--   1회차: sales_actual / prediction_result / model_version / prediction_metric
--   5회차: prediction_metric 에 wape · bias · sample_count 추가, alert 추가
--   6회차: drift_report 추가
--   8회차: sku / daily_stock / order_suggestion 추가
--   9회차: purchase_order / promotion_plan / calendar 추가
--  10회차: kpi_daily 추가
-- SQLite 와 PostgreSQL 에서 모두 동작하도록 공통 문법만 사용했습니다.
-- =====================================================================

-- 품목 마스터 -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS sku (
    sku_code      VARCHAR(30)  PRIMARY KEY,
    sku_name      VARCHAR(80)  NOT NULL,
    category      VARCHAR(30)  NOT NULL,
    grade         VARCHAR(2)   NOT NULL DEFAULT 'B',   -- A · B · C
    vendor_code   VARCHAR(30)  NOT NULL,
    lead_days     INTEGER      NOT NULL DEFAULT 7,
    moq           INTEGER      NOT NULL DEFAULT 0,
    pack_size     INTEGER      NOT NULL DEFAULT 1,
    unit_price    NUMERIC(12,2) NOT NULL DEFAULT 10000,
    box_weight_kg NUMERIC(8,2) NOT NULL DEFAULT 5.0,
    box_volume_cbm NUMERIC(8,4) NOT NULL DEFAULT 0.02,
    box_per_pallet INTEGER     NOT NULL DEFAULT 40,
    active        INTEGER      NOT NULL DEFAULT 1
);

-- 출고 실적 -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sales_actual (
    sale_date  DATE          NOT NULL,
    sku_code   VARCHAR(30)   NOT NULL,
    qty        NUMERIC(12,2) NOT NULL,
    promo      INTEGER       NOT NULL DEFAULT 0,   -- 프로모션 진행 여부
    PRIMARY KEY (sale_date, sku_code)
);
CREATE INDEX IF NOT EXISTS idx_sales_sku_date ON sales_actual (sku_code, sale_date);

-- 달력 (9회차: 영업일 계산) ---------------------------------------------
CREATE TABLE IF NOT EXISTS calendar (
    cal_date   DATE PRIMARY KEY,
    is_holiday INTEGER NOT NULL DEFAULT 0,
    is_workday INTEGER NOT NULL DEFAULT 1
);

-- 프로모션 계획 (9회차) --------------------------------------------------
CREATE TABLE IF NOT EXISTS promotion_plan (
    sku_code    VARCHAR(30) NOT NULL,
    start_date  DATE        NOT NULL,
    end_date    DATE        NOT NULL,
    promo_type  VARCHAR(20) NOT NULL DEFAULT 'DISCOUNT',
    expect_lift NUMERIC(5,2) NOT NULL DEFAULT 1.5,
    PRIMARY KEY (sku_code, start_date)
);

-- 모델 이력 (1 · 7회차) --------------------------------------------------
CREATE TABLE IF NOT EXISTS model_version (
    version      VARCHAR(40) PRIMARY KEY,
    algorithm    VARCHAR(30),
    trained_at   TIMESTAMP,
    train_period VARCHAR(40),
    val_mape     NUMERIC(8,3),
    status       VARCHAR(15) NOT NULL DEFAULT 'standby'  -- active · standby · retired
);

-- 예측 결과 (1 · 2회차) --------------------------------------------------
CREATE TABLE IF NOT EXISTS prediction_result (
    predicted_at  TIMESTAMP     NOT NULL,   -- 언제 예측했는가
    target_date   DATE          NOT NULL,   -- 어느 날짜를 예측한 것인가
    sku_code      VARCHAR(30)   NOT NULL,
    predicted_qty NUMERIC(12,2) NOT NULL,
    model_version VARCHAR(40)   NOT NULL,
    PRIMARY KEY (predicted_at, target_date, sku_code, model_version)
);
CREATE INDEX IF NOT EXISTS idx_pred_target ON prediction_result (target_date, sku_code);

-- 정확도 지표 (1 · 5회차) ------------------------------------------------
CREATE TABLE IF NOT EXISTS prediction_metric (
    metric_date   DATE        NOT NULL,
    model_version VARCHAR(40) NOT NULL,
    horizon_days  INTEGER     NOT NULL,
    scope         VARCHAR(30) NOT NULL DEFAULT 'ALL',
    mae           NUMERIC(12,3),
    mape          NUMERIC(8,3),
    wape          NUMERIC(8,3),
    bias          NUMERIC(12,3),
    sample_count  INTEGER,
    PRIMARY KEY (metric_date, model_version, horizon_days, scope)
);

-- 경보 이력 (5회차) ------------------------------------------------------
CREATE TABLE IF NOT EXISTS alert (
    alert_date   DATE        NOT NULL,
    alert_type   VARCHAR(20) NOT NULL,      -- ACCURACY · DRIFT · BATCH
    level        VARCHAR(10) NOT NULL,      -- WARN · CRITICAL
    horizon_days INTEGER,
    metric_value NUMERIC(12,3),
    message      VARCHAR(200),
    action       VARCHAR(200),
    PRIMARY KEY (alert_date, alert_type, level, horizon_days)
);

-- 드리프트 리포트 (6회차) ------------------------------------------------
CREATE TABLE IF NOT EXISTS drift_report (
    report_date   DATE        NOT NULL,
    feature       VARCHAR(40) NOT NULL,
    scope         VARCHAR(30) NOT NULL DEFAULT 'ALL',
    psi           NUMERIC(10,4),
    level         VARCHAR(10),
    base_period   VARCHAR(40),
    recent_period VARCHAR(40),
    PRIMARY KEY (report_date, feature, scope)
);

-- 일별 재고 (8회차) ------------------------------------------------------
CREATE TABLE IF NOT EXISTS daily_stock (
    stock_date DATE          NOT NULL,
    sku_code   VARCHAR(30)   NOT NULL,
    stock_qty  NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (stock_date, sku_code)
);

-- 발주 제안 (8회차) ------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_suggestion (
    base_date     DATE          NOT NULL,
    sku_code      VARCHAR(30)   NOT NULL,
    on_hand       INTEGER,
    available     INTEGER,
    rop           NUMERIC(12,2),
    safety_stock  NUMERIC(12,2),
    suggest_qty   INTEGER,
    final_qty     INTEGER,
    adjust_reason VARCHAR(100),
    approved_by   VARCHAR(40),
    approved_at   TIMESTAMP,
    PRIMARY KEY (base_date, sku_code)
);

-- 발주서 (9회차) ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS purchase_order (
    po_no         VARCHAR(20) PRIMARY KEY,
    sku_code      VARCHAR(30) NOT NULL,
    vendor_code   VARCHAR(30) NOT NULL,
    order_qty     INTEGER     NOT NULL,
    received_qty  INTEGER     NOT NULL DEFAULT 0,
    order_date    DATE        NOT NULL,
    expected_date DATE        NOT NULL,
    status        VARCHAR(15) NOT NULL,     -- ORDERED · SHIPPING · DONE · CANCELED
    suggest_qty   INTEGER,
    created_by    VARCHAR(40),
    created_at    TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_po_open ON purchase_order (sku_code, status);

-- KPI (10회차) -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS kpi_daily (
    kpi_date     DATE          NOT NULL,
    kpi_code     VARCHAR(30)   NOT NULL,
    scope        VARCHAR(20)   NOT NULL DEFAULT 'ALL',
    kpi_value    NUMERIC(14,3),
    target_value NUMERIC(14,3),
    unit         VARCHAR(10),
    PRIMARY KEY (kpi_date, kpi_code, scope)
);
