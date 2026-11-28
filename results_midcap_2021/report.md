# Báo cáo backtest

- Giai đoạn: 2021-01-01 đến 2026-11-21
- Cặp: XTZUSDT, AAVEUSDT, THETAUSDT, ATOMUSDT, SNXUSDT, NEOUSDT, VETUSDT, DASHUSDT, IOTAUSDT, ZECUSDT, FILUSDT, DOGEUSDT, MKRUSDT, AVAXUSDT, YFIUSDT, ETCUSDT, SUSHIUSDT, KSMUSDT, COMPUSDT, SOLUSDT, ALGOUSDT, WAVESUSDT, ZILUSDT, EGLDUSDT, GRTUSDT | khung 4h
- Chiến lược: breakout 20 nến, stop 3.0 x ATR(14), lọc EMA200 ngày
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 611 | +22.6% | +3.5% | -43.5% | 0.29 |
| Mua và giữ BTC | 1039 | +105.7% | +13.0% | -77.0% | 0.50 |
| DCA hàng tháng BTC | 699 | +39.8% | +5.9% | -52.8% | 0.34 |
| Mua và giữ cả rổ | 1595 | +211.8% | +21.3% | -89.6% | 0.66 |

## Lệnh của bot

- Số lệnh: 801
- Tỷ lệ thắng: 32.8%
- Profit factor (tổng lãi / tổng lỗ): 1.07
- Lệnh thắng trung bình: +14.1% | lệnh thua trung bình: -6.3%
- Lệnh tốt nhất: +244.9% | tệ nhất: -24.2%
- Thời gian giữ trung bình: 2.5 ngày
- 5 lệnh lớn nhất chiếm 230% tổng lãi ròng
- Tổng phí đã trả: 85.97 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 9% | thời gian có vị thế: 46%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2021 |   1.4 |             57.9 |                  1.2 |              884.7 |
| 2022 |  -7.7 |            -64.2 |                -17.8 |              -84.9 |
| 2023 |  12   |            155.6 |                 43.7 |              218.3 |
| 2024 |   5.9 |            121.3 |                 78.9 |               88.3 |
| 2025 |  12.7 |             -6.3 |                 -6.3 |              -43.1 |
| 2026 |  -2   |            -31.3 |                -30.2 |              -38.6 |

## Theo từng cặp

| symbol    |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:----------|----------:|----------------:|--------------:|
| DOGEUSDT  |        43 |            51.2 |        159.59 |
| SOLUSDT   |        72 |            41.7 |         60.89 |
| ZECUSDT   |        85 |            32.9 |         55.03 |
| ETCUSDT   |        41 |            24.4 |         30.69 |
| VETUSDT   |        25 |            44   |         22.79 |
| THETAUSDT |        23 |            43.5 |         22.26 |
| EGLDUSDT  |        22 |            40.9 |         22.23 |
| YFIUSDT   |        17 |            35.3 |         15.35 |
| GRTUSDT   |        26 |            38.5 |         13.43 |
| KSMUSDT   |        16 |            37.5 |         10.77 |
| SUSHIUSDT |        22 |            31.8 |          3.91 |
| XTZUSDT   |        13 |            38.5 |          2.06 |
| WAVESUSDT |        17 |            35.3 |         -3    |
| NEOUSDT   |        22 |            22.7 |         -5.05 |
| ZILUSDT   |        13 |            38.5 |        -14.23 |
| DASHUSDT  |        35 |            31.4 |        -14.45 |
| COMPUSDT  |        29 |            27.6 |        -20.77 |
| FILUSDT   |        10 |            20   |        -23.37 |
| ALGOUSDT  |        30 |            26.7 |        -24.25 |
| SNXUSDT   |        21 |            19   |        -25.94 |
| AAVEUSDT  |        60 |            31.7 |        -25.97 |
| ATOMUSDT  |        38 |            21.1 |        -31.22 |
| IOTAUSDT  |        26 |            26.9 |        -38.4  |
| AVAXUSDT  |        40 |            27.5 |        -38.68 |
| MKRUSDT   |        55 |            27.3 |        -42.52 |
