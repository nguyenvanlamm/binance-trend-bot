# Báo cáo backtest

- Giai đoạn: 2020-01-01 đến 2026-11-21
- Cặp: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT | khung 4h
- Chiến lược: mua khi nến tăng hơn 2σ (σ của 168 nến trước) và ADX(14) ngày >= 25 với +DI > -DI; stop cố định 3 x ATR(14); bán khi nến đóng dưới đáy 10 nến
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 5460 | +992.0% | +41.5% | -20.9% | 1.43 |
| Mua và giữ BTC | 4178 | +733.4% | +36.0% | -77.0% | 0.82 |
| DCA hàng tháng BTC | 1047 | +109.5% | +11.3% | -53.7% | 0.48 |
| Mua và giữ cả rổ | 8269 | +1545.8% | +50.2% | -75.5% | 0.94 |

## Lệnh của bot

- Số lệnh: 262
- Tỷ lệ thắng: 45.8%
- Profit factor (tổng lãi / tổng lỗ): 2.14
- Lệnh thắng trung bình: +15.9% | lệnh thua trung bình: -4.7%
- Lệnh tốt nhất: +202.5% | tệ nhất: -24.3%
- Thời gian giữ trung bình: 5.3 ngày
- 5 lệnh lớn nhất chiếm 43% tổng lãi ròng
- Tổng phí đã trả: 389.64 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 14% | thời gian có vị thế: 31%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2020 |  92.6 |            300.3 |                 28.7 |              237.5 |
| 2021 | 199.1 |             59.8 |                 20.9 |              463   |
| 2022 |  -8.9 |            -64.2 |                -38.4 |              -59.1 |
| 2023 |  42.2 |            155.6 |                 72.5 |               58.2 |
| 2024 |  32.7 |            121.3 |                 95.1 |              103.9 |
| 2025 |  14.7 |             -6.3 |                 -6.3 |                6.8 |
| 2026 |  -3.9 |            -31.3 |                -30.7 |              -38.5 |

## Theo từng cặp

| symbol   |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:---------|----------:|----------------:|--------------:|
| SOLUSDT  |        46 |            47.8 |       1652.48 |
| BNBUSDT  |        58 |            48.3 |       1049.98 |
| XRPUSDT  |        42 |            40.5 |        872.35 |
| ETHUSDT  |        56 |            46.4 |        768.99 |
| BTCUSDT  |        60 |            45   |        615.94 |

## Độ nhạy tham số

| tham_so         |   gia_tri | trong_config   |   so_lenh |   tong_lai_% |   lai_kep_nam_% |   sut_von_max_% |   profit_factor |
|:----------------|----------:|:---------------|----------:|-------------:|----------------:|----------------:|----------------:|
| surge_sigma     |       1.5 |                |       382 |        815.6 |            37.9 |           -26.8 |            1.58 |
| surge_sigma     |       2   | x              |       262 |        992   |            41.5 |           -20.9 |            2.14 |
| surge_sigma     |       2.5 |                |       192 |        736.8 |            36.1 |           -17.6 |            2.28 |
| surge_sigma     |       3   |                |       141 |        347.9 |            24.3 |           -23.2 |            2.34 |
| exit_low_period |       5   |                |       325 |        572.8 |            31.9 |           -15.1 |            1.97 |
| exit_low_period |      10   | x              |       262 |        992   |            41.5 |           -20.9 |            2.14 |
| exit_low_period |      20   |                |       215 |        904.5 |            39.8 |           -25.4 |            1.96 |
| exit_low_period |      30   |                |       176 |       1092   |            43.3 |           -27   |            2.14 |
| atr_stop_mult   |       2   |                |       286 |       1247.5 |            45.9 |           -23.3 |            1.96 |
| atr_stop_mult   |       3   | x              |       262 |        992   |            41.5 |           -20.9 |            2.14 |
| atr_stop_mult   |       4   |                |       258 |        654.5 |            34.1 |           -17.6 |            2.23 |
| adx_min         |      20   |                |       347 |       1847.2 |            53.9 |           -26   |            1.82 |
| adx_min         |      25   | x              |       262 |        992   |            41.5 |           -20.9 |            2.14 |
| adx_min         |      30   |                |       209 |        512.3 |            30.1 |           -20.5 |            2.1  |
