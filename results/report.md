# Báo cáo backtest

- Giai đoạn: 2020-01-01 đến 2026-11-21
- Cặp: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT | khung 4h
- Chiến lược: mua khi nến tăng hơn 2σ (σ của 168 nến trước) và ADX(14) ngày >= 25 với +DI > -DI; stop cố định 3 x ATR(14); bán khi nến đóng dưới đáy 10 nến
- Vốn đầu: 500 USDT | phí 0.10%/chiều | trượt giá 0.05%/chiều

## So sánh

| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |
|---|---|---|---|---|---|
| Bot | 2094 | +318.8% | +23.1% | -14.3% | 1.38 |
| Mua và giữ BTC | 4178 | +733.4% | +36.0% | -77.0% | 0.82 |
| DCA hàng tháng BTC | 1047 | +109.5% | +11.3% | -53.7% | 0.48 |
| Mua và giữ cả rổ | 8269 | +1545.8% | +50.2% | -75.5% | 0.94 |

## Lệnh của bot

- Số lệnh: 264
- Tỷ lệ thắng: 46.6%
- Profit factor (tổng lãi / tổng lỗ): 2.36
- Lệnh thắng trung bình: +16.3% | lệnh thua trung bình: -4.9%
- Lệnh tốt nhất: +202.5% | tệ nhất: -24.3%
- Thời gian giữ trung bình: 5.4 ngày
- 5 lệnh lớn nhất chiếm 34% tổng lãi ròng
- Tổng phí đã trả: 114.63 USDT
- Tỷ lệ vốn nằm trong coin (trung bình): 9% | thời gian có vị thế: 31%

## Lợi nhuận theo năm (%)

|      |   Bot |   Mua và giữ BTC |   DCA hàng tháng BTC |   Mua và giữ cả rổ |
|-----:|------:|-----------------:|---------------------:|-------------------:|
| 2020 |  44.3 |            300.3 |                 28.7 |              237.5 |
| 2021 |  87.7 |             59.8 |                 20.9 |              463   |
| 2022 |  -4.7 |            -64.2 |                -38.4 |              -59.1 |
| 2023 |  24.8 |            155.6 |                 72.5 |               58.2 |
| 2024 |  20.1 |            121.3 |                 95.1 |              103.9 |
| 2025 |  11.2 |             -6.3 |                 -6.3 |                6.8 |
| 2026 |  -2.6 |            -31.3 |                -30.7 |              -38.5 |

## Theo từng cặp

| symbol   |   so_lenh |   ty_le_thang_% |   lai_lo_USDT |
|:---------|----------:|----------------:|--------------:|
| SOLUSDT  |        46 |            47.8 |        425.91 |
| BNBUSDT  |        59 |            50.8 |        350.62 |
| ETHUSDT  |        55 |            47.3 |        289.03 |
| BTCUSDT  |        60 |            46.7 |        274.19 |
| XRPUSDT  |        44 |            38.6 |        254.39 |

## Độ nhạy tham số

| tham_so         |   gia_tri | trong_config   |   so_lenh |   tong_lai_% |   lai_kep_nam_% |   sut_von_max_% |   profit_factor |
|:----------------|----------:|:---------------|----------:|-------------:|----------------:|----------------:|----------------:|
| surge_sigma     |       1.5 |                |       383 |        287.4 |            21.7 |           -15.6 |            1.72 |
| surge_sigma     |       2   | x              |       264 |        318.8 |            23.1 |           -14.3 |            2.36 |
| surge_sigma     |       2.5 |                |       196 |        244.8 |            19.7 |           -12.6 |            2.47 |
| surge_sigma     |       3   |                |       143 |        124   |            12.4 |           -14.5 |            2.31 |
| exit_low_period |       5   |                |       326 |        199.6 |            17.3 |           -10.5 |            2.07 |
| exit_low_period |      10   | x              |       264 |        318.8 |            23.1 |           -14.3 |            2.36 |
| exit_low_period |      20   |                |       218 |        312.7 |            22.8 |           -16.8 |            2.19 |
| exit_low_period |      30   |                |       177 |        358.4 |            24.7 |           -16.7 |            2.44 |
| atr_stop_mult   |       2   |                |       286 |        478.3 |            29   |           -14.1 |            2.04 |
| atr_stop_mult   |       3   | x              |       264 |        318.8 |            23.1 |           -14.3 |            2.36 |
| atr_stop_mult   |       4   |                |       260 |        200.5 |            17.3 |           -11.7 |            2.45 |
| adx_min         |      20   |                |       349 |        527.2 |            30.5 |           -18.7 |            1.96 |
| adx_min         |      25   | x              |       264 |        318.8 |            23.1 |           -14.3 |            2.36 |
| adx_min         |      30   |                |       211 |        173.5 |            15.7 |           -12   |            2.22 |
