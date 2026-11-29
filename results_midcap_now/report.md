# Báo cáo backtest

- Giai đoạn: 2021-01-01 đến 2026-11-21
- Cặp: LTCUSDT, DOTUSDT, BCHUSDT, UNIUSDT, NEARUSDT, APTUSDT, AAVEUSDT, ICPUSDT, ETCUSDT, VETUSDT, FILUSDT, ARBUSDT, ALGOUSDT, ATOMUSDT, OPUSDT, INJUSDT, PEPEUSDT, TAOUSDT, FETUSDT, TIAUSDT, STXUSDT, IMXUSDT, SEIUSDT, WLDUSDT, ENAUSDT | khung 4h
- Chiến lược: mua khi nến tăng hơn 2σ (σ của 168 nến trước) và ADX(14) ngày >= 25 với +DI > -DI; stop cố định 3 x ATR(14); bán khi nến đóng dưới đáy 10 nến
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 986 | +97.3% | +12.2% | -26.3% | 0.75 |
| Mua và giữ BTC | 1039 | +105.7% | +13.0% | -77.0% | 0.50 |
| DCA hàng tháng BTC | 699 | +39.8% | +5.9% | -52.8% | 0.34 |
| Mua và giữ cả rổ | 390 | -23.5% | -4.4% | -91.5% | 0.42 |

## Lệnh của bot

- Số lệnh: 518
- Tỷ lệ thắng: 35.5%
- Profit factor (tổng lãi / tổng lỗ): 1.30
- Lệnh thắng trung bình: +20.8% | lệnh thua trung bình: -8.3%
- Lệnh tốt nhất: +227.2% | tệ nhất: -27.1%
- Thời gian giữ trung bình: 4.2 ngày
- 5 lệnh lớn nhất chiếm 83% tổng lãi ròng
- Tổng phí đã trả: 68.41 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 9% | thời gian có vị thế: 49%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2021 |  23.2 |             57.9 |                  1.2 |              326.5 |
| 2022 | -12.7 |            -64.2 |                -17.8 |              -80.1 |
| 2023 |  56.6 |            155.6 |                 43.7 |              241.5 |
| 2024 |  20.4 |            121.3 |                 78.9 |               32   |
| 2025 | -10.8 |             -6.3 |                 -6.3 |              -72.3 |
| 2026 |   8.9 |            -31.3 |                -30.2 |              -27.8 |

## Theo từng cặp

| symbol   |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:---------|----------:|----------------:|--------------:|
| ALGOUSDT |        16 |            31.2 |        120.52 |
| NEARUSDT |        42 |            33.3 |        120.39 |
| ARBUSDT  |        11 |            54.5 |         92.79 |
| VETUSDT  |        20 |            50   |         70.16 |
| PEPEUSDT |        16 |            31.2 |         68.63 |
| FILUSDT  |        11 |            45.5 |         60.55 |
| ETCUSDT  |        16 |            37.5 |         40.62 |
| FETUSDT  |        42 |            31   |         39.13 |
| UNIUSDT  |        25 |            36   |         34.7  |
| DOTUSDT  |        16 |            43.8 |         27.45 |
| INJUSDT  |        44 |            40.9 |         25.55 |
| SEIUSDT  |        11 |            45.5 |         22.07 |
| STXUSDT  |        46 |            39.1 |         13.92 |
| APTUSDT  |        12 |            33.3 |          4.94 |
| WLDUSDT  |        11 |            18.2 |          0.91 |
| OPUSDT   |        15 |            40   |         -0.68 |
| BCHUSDT  |        20 |            30   |         -2.2  |
| AAVEUSDT |        21 |            47.6 |         -3.23 |
| TIAUSDT  |        11 |            36.4 |         -4.01 |
| ICPUSDT  |        17 |            29.4 |         -6.85 |
| ENAUSDT  |        15 |            26.7 |        -33.9  |
| TAOUSDT  |        13 |            30.8 |        -36.05 |
| ATOMUSDT |        19 |            42.1 |        -38.31 |
| IMXUSDT  |        27 |            18.5 |        -63.32 |
| LTCUSDT  |        21 |            23.8 |        -67.29 |
