# Báo cáo backtest

- Giai đoạn: 2021-01-01 đến 2026-11-21
- Cặp: XTZUSDT, AAVEUSDT, THETAUSDT, ATOMUSDT, SNXUSDT, NEOUSDT, VETUSDT, DASHUSDT, IOTAUSDT, ZECUSDT, FILUSDT, DOGEUSDT, MKRUSDT, AVAXUSDT, YFIUSDT, ETCUSDT, SUSHIUSDT, KSMUSDT, COMPUSDT, SOLUSDT, ALGOUSDT, WAVESUSDT, ZILUSDT, EGLDUSDT, GRTUSDT | khung 4h
- Chiến lược: mua khi nến tăng hơn 2σ (σ của 168 nến trước) và ADX(14) ngày >= 25 với +DI > -DI; stop cố định 3 x ATR(14); bán khi nến đóng dưới đáy 10 nến
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 1240 | +148.1% | +16.7% | -35.5% | 0.87 |
| Mua và giữ BTC | 1039 | +105.7% | +13.0% | -77.0% | 0.50 |
| DCA hàng tháng BTC | 699 | +39.8% | +5.9% | -52.8% | 0.34 |
| Mua và giữ cả rổ | 1595 | +211.8% | +21.3% | -89.6% | 0.66 |

## Lệnh của bot

- Số lệnh: 526
- Tỷ lệ thắng: 32.3%
- Profit factor (tổng lãi / tổng lỗ): 1.32
- Lệnh thắng trung bình: +23.6% | lệnh thua trung bình: -7.4%
- Lệnh tốt nhất: +272.7% | tệ nhất: -30.9%
- Thời gian giữ trung bình: 4.2 ngày
- 5 lệnh lớn nhất chiếm 98% tổng lãi ròng
- Tổng phí đã trả: 102.21 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 10% | thời gian có vị thế: 51%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2021 | 106   |             57.9 |                  1.2 |              884.7 |
| 2022 | -10.8 |            -64.2 |                -17.8 |              -84.9 |
| 2023 |  11.4 |            155.6 |                 43.7 |              218.3 |
| 2024 |  30   |            121.3 |                 78.9 |               88.3 |
| 2025 |   4.4 |             -6.3 |                 -6.3 |              -43.1 |
| 2026 | -10.8 |            -31.3 |                -30.2 |              -38.6 |

## Theo từng cặp

| symbol    |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:----------|----------:|----------------:|--------------:|
| DOGEUSDT  |        26 |            30.8 |        254.11 |
| THETAUSDT |        24 |            58.3 |        253.7  |
| ALGOUSDT  |        20 |            35   |        149.51 |
| SOLUSDT   |        26 |            42.3 |        120.92 |
| EGLDUSDT  |        17 |            35.3 |        110.69 |
| FILUSDT   |        15 |            33.3 |         77.95 |
| ZECUSDT   |        34 |            29.4 |         77.49 |
| NEOUSDT   |        19 |            42.1 |         65.77 |
| DASHUSDT  |        17 |            29.4 |         55.41 |
| VETUSDT   |        16 |            43.8 |         38.7  |
| AVAXUSDT  |        22 |            36.4 |         34.79 |
| GRTUSDT   |        23 |            26.1 |         31.18 |
| SUSHIUSDT |        14 |            50   |         24.08 |
| IOTAUSDT  |        25 |            36   |          1.85 |
| WAVESUSDT |        15 |            33.3 |         -4.98 |
| YFIUSDT   |        19 |            15.8 |         -8.42 |
| COMPUSDT  |        18 |            27.8 |        -27.1  |
| SNXUSDT   |        27 |            33.3 |        -28.13 |
| AAVEUSDT  |        24 |            33.3 |        -47.64 |
| ETCUSDT   |        18 |            16.7 |        -50.13 |
| XTZUSDT   |        16 |            25   |        -54.17 |
| ATOMUSDT  |        20 |            40   |        -55.01 |
| KSMUSDT   |        18 |            16.7 |        -74.76 |
| ZILUSDT   |        20 |            15   |       -102.15 |
| MKRUSDT   |        33 |            24.2 |       -103.31 |
