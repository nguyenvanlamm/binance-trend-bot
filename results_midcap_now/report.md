# Báo cáo backtest

- Giai đoạn: 2021-01-01 đến 2026-11-21
- Cặp: LTCUSDT, DOTUSDT, BCHUSDT, UNIUSDT, NEARUSDT, APTUSDT, AAVEUSDT, ICPUSDT, ETCUSDT, VETUSDT, FILUSDT, ARBUSDT, ALGOUSDT, ATOMUSDT, OPUSDT, INJUSDT, PEPEUSDT, TAOUSDT, FETUSDT, TIAUSDT, STXUSDT, IMXUSDT, SEIUSDT, WLDUSDT, ENAUSDT | khung 4h
- Chiến lược: breakout 20 nến, stop 3.0 x ATR(14), lọc EMA200 ngày
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 336 | -32.6% | -6.5% | -41.6% | -0.35 |
| Mua và giữ BTC | 1039 | +105.7% | +13.0% | -77.0% | 0.50 |
| DCA hàng tháng BTC | 699 | +39.8% | +5.9% | -52.8% | 0.34 |
| Mua và giữ cả rổ | 390 | -23.5% | -4.4% | -91.5% | 0.42 |

## Lệnh của bot

- Số lệnh: 765
- Tỷ lệ thắng: 32.9%
- Profit factor (tổng lãi / tổng lỗ): 0.87
- Lệnh thắng trung bình: +11.3% | lệnh thua trung bình: -6.6%
- Lệnh tốt nhất: +148.1% | tệ nhất: -21.1%
- Thời gian giữ trung bình: 2.5 ngày
- 5 lệnh lớn nhất chiếm nan% tổng lãi ròng
- Tổng phí đã trả: 66.14 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 9% | thời gian có vị thế: 47%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2021 |  -7.2 |             57.9 |                  1.2 |              326.5 |
| 2022 | -12.1 |            -64.2 |                -17.8 |              -80.1 |
| 2023 |   1.6 |            155.6 |                 43.7 |              241.5 |
| 2024 |  10.8 |            121.3 |                 78.9 |               32   |
| 2025 |  -9.6 |             -6.3 |                 -6.3 |              -72.3 |
| 2026 | -18.9 |            -31.3 |                -30.2 |              -27.8 |

## Theo từng cặp

| symbol   |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:---------|----------:|----------------:|--------------:|
| DOTUSDT  |        16 |            37.5 |         32.56 |
| PEPEUSDT |        26 |            53.8 |         31.07 |
| ARBUSDT  |        10 |            60   |         19.31 |
| VETUSDT  |        30 |            43.3 |         17.91 |
| WLDUSDT  |         8 |            25   |         16.49 |
| INJUSDT  |        55 |            32.7 |         10.48 |
| OPUSDT   |        19 |            42.1 |          9.44 |
| ETCUSDT  |        36 |            27.8 |          7.53 |
| NEARUSDT |        51 |            37.3 |          3.14 |
| ICPUSDT  |        12 |            50   |          2.09 |
| ALGOUSDT |        34 |            38.2 |         -0.35 |
| AAVEUSDT |        65 |            32.3 |         -2.25 |
| TIAUSDT  |         3 |            33.3 |         -3.28 |
| BCHUSDT  |        59 |            42.4 |         -5.84 |
| IMXUSDT  |        22 |            27.3 |        -11.87 |
| FETUSDT  |        46 |            39.1 |        -15.75 |
| FILUSDT  |        11 |            27.3 |        -17.39 |
| ENAUSDT  |        16 |            18.8 |        -25.52 |
| APTUSDT  |        14 |            21.4 |        -26.17 |
| SEIUSDT  |        13 |             7.7 |        -29.28 |
| TAOUSDT  |        18 |            11.1 |        -29.29 |
| UNIUSDT  |        40 |            27.5 |        -32.15 |
| ATOMUSDT |        35 |            20   |        -33.64 |
| STXUSDT  |        63 |            27   |        -38.51 |
| LTCUSDT  |        63 |            30.2 |        -42.97 |
