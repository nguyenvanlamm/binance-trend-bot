# So sánh cách vào/thoát trong bộ máy quản lý vốn của bot

- Giai đoạn: 2020-01-01 đến 2026-11-29 | cặp: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT
- Vốn đầu 500 USDT, có lãi kép; rủi ro mỗi lệnh 1.0%, mỗi vị thế tối đa 30% vốn, tối đa 4 vị thế
- Phí 0.10%/chiều, trượt giá 0.05%/chiều
- Lãi/sụt = lãi kép mỗi năm chia cho mức sụt vốn tối đa

## Bot đang chạy

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 2,094 | +23.0% | -14.3% | 1.61 | 264 | 47% | 2.36 | +222% | +30% | 9% |

## Bot trước đó

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,319 | +15.1% | -24.3% | 0.62 | 683 | 38% | 1.36 | +86% | +42% | 14% |

## Khung 4h

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 1,763 | +20.0% | -9.4% | 2.13 | 336 | 52% | 1.92 | +183% | +24% | 7% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,997 | +22.2% | -11.0% | 2.02 | 276 | 52% | 1.98 | +213% | +28% | 9% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,240 | +14.0% | -8.1% | 1.73 | 285 | 44% | 2.20 | +101% | +24% | 6% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 1,199 | +13.5% | -8.0% | 1.68 | 421 | 56% | 1.75 | +100% | +20% | 4% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 2,094 | +23.0% | -14.3% | 1.61 | 264 | 47% | 2.36 | +222% | +30% | 9% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 4 ngày | 2,302 | +24.7% | -16.7% | 1.48 | 652 | 50% | 1.49 | +223% | +42% | 14% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,164 | +13.0% | -9.5% | 1.37 | 263 | 43% | 2.02 | +99% | +17% | 7% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 4 ATR | 2,249 | +24.3% | -18.1% | 1.34 | 483 | 43% | 1.79 | +219% | +41% | 14% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 3,446 | +32.2% | -24.1% | 1.34 | 526 | 42% | 1.64 | +387% | +42% | 18% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 7 ngày | 2,952 | +29.3% | -22.5% | 1.30 | 519 | 50% | 1.57 | +245% | +71% | 18% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,883 | +21.2% | -16.3% | 1.30 | 550 | 42% | 1.70 | +173% | +38% | 12% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,643 | +18.8% | -15.5% | 1.21 | 327 | 44% | 1.48 | +209% | +6% | 11% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,174 | +13.1% | -11.4% | 1.15 | 289 | 37% | 1.65 | +128% | +3% | 8% |
| 4h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 1,086 | +11.9% | -10.7% | 1.11 | 340 | 44% | 1.66 | +84% | +18% | 6% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,762 | +20.0% | -18.0% | 1.11 | 633 | 43% | 1.51 | +144% | +44% | 13% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,095 | +12.0% | -11.0% | 1.09 | 321 | 36% | 1.61 | +108% | +5% | 7% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,985 | +22.1% | -21.1% | 1.05 | 529 | 38% | 1.56 | +202% | +32% | 16% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 7 ngày | 2,619 | +27.1% | -26.1% | 1.04 | 606 | 44% | 1.36 | +304% | +30% | 21% |
| 4h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 2 ngày | 1,487 | +17.1% | -16.8% | 1.02 | 795 | 53% | 1.40 | +136% | +26% | 9% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 2,602 | +27.0% | -27.5% | 0.98 | 567 | 35% | 1.46 | +277% | +38% | 20% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 1,287 | +14.7% | -15.0% | 0.98 | 400 | 46% | 1.40 | +163% | -2% | 8% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,534 | +17.6% | -19.6% | 0.90 | 305 | 35% | 1.58 | +196% | +4% | 11% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,502 | +17.3% | -20.7% | 0.83 | 602 | 36% | 1.46 | +129% | +31% | 14% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 4 ngày | 1,498 | +17.2% | -27.4% | 0.63 | 756 | 44% | 1.25 | +167% | +12% | 17% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 862 | +8.2% | -13.2% | 0.62 | 509 | 47% | 1.29 | +65% | +5% | 6% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,319 | +15.1% | -24.3% | 0.62 | 683 | 38% | 1.36 | +86% | +42% | 14% |
| 4h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 814 | +7.3% | -16.8% | 0.43 | 378 | 36% | 1.30 | +70% | -4% | 7% |
| 4h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 2 ngày | 770 | +6.4% | -25.5% | 0.25 | 963 | 47% | 1.12 | +40% | +10% | 12% |

## Khung 8h

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,252 | +14.2% | -6.0% | 2.36 | 204 | 56% | 2.42 | +102% | +24% | 5% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 1,103 | +12.1% | -6.0% | 2.02 | 245 | 56% | 2.25 | +82% | +21% | 4% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 942 | +9.6% | -6.5% | 1.47 | 193 | 48% | 2.17 | +58% | +19% | 5% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 7 ngày | 1,788 | +20.2% | -15.1% | 1.34 | 418 | 52% | 1.67 | +166% | +34% | 13% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,514 | +17.4% | -13.6% | 1.28 | 281 | 39% | 1.91 | +164% | +15% | 12% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,100 | +12.1% | -9.5% | 1.27 | 148 | 45% | 2.90 | +92% | +15% | 6% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,180 | +13.2% | -10.6% | 1.25 | 244 | 48% | 1.77 | +120% | +7% | 7% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 4 ngày | 1,076 | +11.7% | -9.5% | 1.23 | 419 | 51% | 1.58 | +80% | +20% | 7% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 7 ngày | 1,332 | +15.2% | -13.2% | 1.15 | 354 | 50% | 1.65 | +98% | +34% | 10% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,455 | +16.7% | -14.9% | 1.12 | 263 | 40% | 2.01 | +132% | +25% | 10% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,401 | +16.1% | -14.3% | 1.12 | 321 | 39% | 1.88 | +125% | +25% | 11% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 982 | +10.3% | -9.3% | 1.11 | 299 | 51% | 1.62 | +92% | +2% | 5% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 968 | +10.0% | -9.4% | 1.06 | 169 | 43% | 2.49 | +68% | +15% | 5% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 2,005 | +22.3% | -21.5% | 1.04 | 272 | 42% | 1.91 | +189% | +39% | 14% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 2,056 | +22.7% | -22.0% | 1.03 | 303 | 37% | 1.77 | +212% | +32% | 17% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,396 | +16.0% | -15.6% | 1.03 | 357 | 42% | 1.76 | +107% | +35% | 11% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,294 | +14.8% | -14.8% | 1.00 | 295 | 41% | 1.92 | +103% | +27% | 9% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,084 | +11.8% | -12.3% | 0.96 | 171 | 38% | 2.11 | +101% | +8% | 7% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 765 | +6.3% | -7.2% | 0.88 | 376 | 51% | 1.48 | +47% | +4% | 3% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 883 | +8.6% | -9.9% | 0.86 | 217 | 40% | 1.66 | +68% | +5% | 6% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,272 | +14.5% | -16.9% | 0.86 | 153 | 45% | 2.43 | +118% | +17% | 8% |
| 8h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 771 | +6.5% | -7.7% | 0.85 | 312 | 53% | 1.65 | +44% | +7% | 2% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,066 | +11.6% | -13.9% | 0.83 | 331 | 40% | 1.63 | +84% | +16% | 9% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 941 | +9.6% | -11.6% | 0.83 | 195 | 35% | 1.89 | +80% | +5% | 6% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 4 ngày | 1,133 | +12.6% | -15.7% | 0.80 | 533 | 49% | 1.39 | +102% | +12% | 10% |
| 8h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 2 ngày | 881 | +8.5% | -10.8% | 0.79 | 681 | 51% | 1.33 | +53% | +15% | 7% |
| 8h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 2 ngày | 773 | +6.5% | -10.0% | 0.65 | 512 | 51% | 1.34 | +48% | +4% | 4% |
| 8h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,215 | +13.7% | -21.2% | 0.65 | 185 | 34% | 1.83 | +133% | +4% | 9% |

## Khung 12h

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,140 | +12.7% | -4.2% | 3.04 | 159 | 58% | 2.93 | +87% | +22% | 4% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 1,028 | +11.0% | -4.2% | 2.63 | 195 | 59% | 2.77 | +73% | +19% | 3% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 1,152 | +12.8% | -7.4% | 1.75 | 222 | 52% | 2.04 | +107% | +11% | 5% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 7 ngày | 1,334 | +15.3% | -9.6% | 1.58 | 354 | 52% | 1.73 | +123% | +20% | 9% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 733 | +5.7% | -3.6% | 1.58 | 235 | 54% | 2.02 | +34% | +10% | 2% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,065 | +11.6% | -7.5% | 1.54 | 109 | 50% | 3.54 | +92% | +11% | 5% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 7 ngày | 1,112 | +12.3% | -8.6% | 1.42 | 258 | 53% | 1.97 | +67% | +33% | 6% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 882 | +8.6% | -6.1% | 1.39 | 146 | 49% | 2.32 | +57% | +13% | 5% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,363 | +15.6% | -11.3% | 1.38 | 103 | 51% | 3.71 | +132% | +18% | 8% |
| 12h | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 949 | +9.7% | -7.4% | 1.31 | 121 | 46% | 3.14 | +72% | +10% | 5% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 4 ngày | 916 | +9.2% | -7.7% | 1.19 | 313 | 51% | 1.72 | +54% | +19% | 4% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 1,659 | +19.0% | -16.8% | 1.13 | 210 | 37% | 1.90 | +176% | +20% | 15% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 1,621 | +18.6% | -17.4% | 1.07 | 179 | 41% | 2.33 | +115% | +51% | 12% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,128 | +12.5% | -12.2% | 1.03 | 262 | 40% | 1.73 | +102% | +12% | 10% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,149 | +12.8% | -12.5% | 1.02 | 175 | 41% | 2.40 | +79% | +29% | 9% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,237 | +14.0% | -14.2% | 0.99 | 135 | 41% | 2.25 | +126% | +10% | 9% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,006 | +10.7% | -10.8% | 0.98 | 226 | 42% | 1.85 | +60% | +26% | 8% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 866 | +8.3% | -8.8% | 0.94 | 268 | 52% | 1.65 | +67% | +4% | 4% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,050 | +11.3% | -12.2% | 0.93 | 134 | 46% | 2.41 | +98% | +6% | 7% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,061 | +11.5% | -12.6% | 0.91 | 228 | 39% | 1.85 | +102% | +5% | 10% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 892 | +8.7% | -9.9% | 0.88 | 173 | 44% | 1.90 | +67% | +7% | 6% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,065 | +11.6% | -13.2% | 0.88 | 196 | 39% | 2.24 | +65% | +29% | 8% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,056 | +11.4% | -13.2% | 0.87 | 206 | 39% | 1.84 | +111% | +0% | 10% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 4 ngày | 927 | +9.3% | -11.7% | 0.80 | 443 | 48% | 1.41 | +77% | +5% | 7% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 899 | +8.9% | -11.2% | 0.79 | 149 | 41% | 2.09 | +73% | +4% | 6% |
| 12h | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 2 ngày | 742 | +5.9% | -8.6% | 0.68 | 582 | 49% | 1.33 | +35% | +10% | 5% |
| 12h | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 2 ngày | 683 | +4.6% | -6.8% | 0.68 | 368 | 50% | 1.44 | +26% | +9% | 3% |
| 12h | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 689 | +4.8% | -7.4% | 0.64 | 345 | 48% | 1.48 | +33% | +4% | 3% |

## Khung 1d

| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 906 | +9.0% | -4.8% | 1.88 | 181 | 54% | 2.22 | +68% | +8% | 3% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 4 ngày | 874 | +8.4% | -4.8% | 1.77 | 320 | 53% | 1.85 | +55% | +13% | 4% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 762 | +6.3% | -3.8% | 1.65 | 221 | 55% | 1.92 | +43% | +6% | 2% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 7 ngày | 1,067 | +11.6% | -8.1% | 1.44 | 252 | 57% | 2.20 | +81% | +18% | 5% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 1,072 | +11.7% | -8.2% | 1.42 | 82 | 52% | 3.82 | +108% | +3% | 6% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 1,020 | +10.9% | -7.9% | 1.37 | 108 | 51% | 2.73 | +106% | -1% | 5% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,079 | +11.8% | -9.1% | 1.29 | 86 | 55% | 4.00 | +108% | +4% | 6% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Bán sau 2 ngày | 727 | +5.6% | -4.6% | 1.22 | 415 | 53% | 1.70 | +31% | +11% | 2% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 4 ngày | 674 | +4.4% | -3.8% | 1.16 | 112 | 54% | 2.62 | +23% | +9% | 1% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 3 ATR | 1,101 | +12.1% | -10.6% | 1.14 | 145 | 46% | 2.34 | +112% | +4% | 8% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 654 | +4.0% | -3.6% | 1.11 | 283 | 49% | 1.71 | +25% | +5% | 2% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 3 ATR | 814 | +7.3% | -6.7% | 1.10 | 74 | 53% | 3.14 | +59% | +2% | 4% |
| 1d | Đóng trên đỉnh 20 nến | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,663 | +19.0% | -17.4% | 1.09 | 81 | 52% | 4.14 | +204% | +9% | 11% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Stop bám giá 4 ATR | 1,195 | +13.4% | -12.4% | 1.09 | 108 | 46% | 3.22 | +129% | +4% | 9% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 2 ngày | 590 | +2.4% | -2.4% | 1.02 | 131 | 51% | 2.01 | +13% | +5% | 1% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 1,783 | +20.2% | -19.9% | 1.01 | 109 | 44% | 3.13 | +226% | +9% | 14% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 828 | +7.6% | -7.5% | 1.01 | 61 | 52% | 4.31 | +60% | +3% | 4% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Stop bám giá 4 ATR | 837 | +7.7% | -8.0% | 0.97 | 58 | 52% | 4.40 | +62% | +3% | 4% |
| 1d | Đóng trên đỉnh 20 nến | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 1,141 | +12.7% | -13.4% | 0.95 | 121 | 45% | 3.01 | +121% | +3% | 8% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Đóng dưới đáy 10 nến | 1,216 | +13.7% | -15.4% | 0.89 | 53 | 53% | 5.06 | +120% | +10% | 8% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến | 1,310 | +15.0% | -17.1% | 0.87 | 91 | 36% | 2.90 | +132% | +13% | 11% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 4 ngày | 668 | +4.3% | -5.4% | 0.80 | 177 | 49% | 1.90 | +27% | +5% | 2% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 4 ATR | 936 | +9.5% | -12.0% | 0.79 | 92 | 45% | 2.87 | +79% | +4% | 7% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR | 913 | +9.1% | -11.6% | 0.79 | 100 | 42% | 2.80 | +74% | +5% | 6% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Stop bám giá 3 ATR | 816 | +7.4% | -10.6% | 0.70 | 122 | 38% | 1.94 | +67% | -2% | 6% |
| 1d | Nến tăng mạnh (> +2σ) | ADX ngày ≥ 25 và +DI > −DI | Bán sau 7 ngày | 651 | +3.9% | -6.3% | 0.62 | 101 | 51% | 2.02 | +22% | +7% | 2% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 7 ngày | 683 | +4.6% | -9.3% | 0.50 | 161 | 51% | 1.67 | +33% | +3% | 3% |
| 1d | Nến tăng mạnh (> +2σ) | giá ngày trên EMA200 | Bán sau 2 ngày | 564 | +1.8% | -3.6% | 0.49 | 199 | 51% | 1.45 | +11% | +2% | 1% |
