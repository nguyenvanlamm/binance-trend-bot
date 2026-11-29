# Bot theo xu hướng - Binance Spot, khung 4 giờ

Bước 2 của lộ trình: chiến lược + bộ backtest. Chưa có phần đặt lệnh thật.

## Luật giao dịch

- **Bộ lọc:** chỉ mua khi khung ngày đang có xu hướng tăng: ADX(14) của ngày gần nhất
  đã kết thúc từ 25 trở lên và +DI lớn hơn -DI.
- **Vào lệnh:** nến 4h đóng cửa tăng hơn 2 lần σ, mua ở giá mở cửa nến kế tiếp. σ là độ
  lệch chuẩn mức tăng giảm của 168 nến trước đó (28 ngày).
- **Thoát lệnh:** nến 4h đóng cửa dưới đáy thấp nhất của 10 nến trước đó thì bán ở giá mở
  cửa nến kế tiếp.
- **Stop:** đặt lúc mua, dưới giá mở cửa 3 x ATR(14), giữ nguyên đến khi bán.
- **Rủi ro:** 2% vốn mỗi lệnh, mỗi vị thế tối đa 30% vốn, tối đa 4 vị thế,
  lỗ 3% trong ngày thì ngừng mở lệnh mới.

Mọi tham số nằm trong `config.yaml`.

## Cách chạy

```bash
pip install -r requirements.txt
python download_data.py          # tải nến 4h trực tiếp từ Binance (không cần API key)
python run_backtest.py --sweep   # kết quả nằm trong results/
python -m pytest tests           # kiểm thử
```

## Nhắn Telegram khi bot mua và bán (chế độ mô phỏng)

`run_live.py` theo dõi thị trường theo thời gian thực. Cứ 5 phút, nó tải nến mới từ
Binance (cả nến 4h đang chạy), phát lại đúng bộ máy backtest trên một tài khoản mô
phỏng (`initial_capital` trong config, bắt đầu từ lần chạy đầu tiên) và nhắn Telegram:

- **Mua:** ngay sau khi nến 4h đóng có tín hiệu. Tin gồm giá mua, stop ban đầu,
  khối lượng, rủi ro.
- **Bán:** ngay sau khi nến 4h đóng dưới đáy 10 nến, hoặc trong vòng 5 phút kể từ khi
  giá chạm stop. Tin gồm giá bán, lý do, lãi/lỗ sau phí, thời gian giữ, tổng lãi/lỗ đã chốt.

Kết quả giống hệt backtest (có test kiểm tra). **Chưa đặt lệnh thật**, không cần API
key Binance.

```bash
cp .env.example .env              # điền token bot (@BotFather) và chat id
python run_live.py --test         # gửi tin nhắn thử; thiếu chat id thì in ra để chép
python run_live.py --dry-run      # chạy một lần, in tin nhắn ra màn hình thay vì gửi
python run_live.py --loop         # chạy liên tục, kiểm tra mỗi 5 phút (--every để đổi)
```

- Lần chạy đầu tải lịch sử từ 2019 (để ADX ngày và σ giống hệt khi backtest) vào
  `live_data/`, các lần sau chỉ tải phần còn thiếu.
- Muốn dùng cron thay cho `--loop`: chạy `python run_live.py` mỗi 5 phút
  (`*/5 * * * *`). Chạy nhiều lần cũng không gửi trùng.
- Máy tắt một thời gian: lần chạy sau vẫn báo các vị thế đang giữ và lệnh bán của
  những vị thế đã được báo mua (ghi "Báo trễ"). Lệnh mua rồi bán trong lúc tắt máy
  thì bỏ qua.
- Muốn tài khoản mô phỏng bắt đầu lại: xóa `live_data/state_config.json`.

### Chạy 24/24 trên GitHub Actions

Workflow `.github/workflows/live.yml` chạy `run_live.py` mỗi 5 phút, không cần máy chủ riêng.

1. Vào repo trên GitHub > Settings > Secrets and variables > Actions, tạo 2 secret
   `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` (giá trị giống trong `.env`).
2. Tab Actions > "Bot Telegram" > Run workflow, tick "Chỉ gửi tin nhắn thử" để kiểm tra.

- Trạng thái (lệnh đã báo) được commit vào `live_data/state_config.json` mỗi khi có
  tin mới; nến được giữ trong bộ nhớ đệm của Actions.
- Máy của GitHub đặt ở Mỹ, nơi `api.binance.com` bị chặn; chương trình tự chuyển sang
  `data-api.binance.vision`.
- GitHub có thể chạy trễ hơn lịch khi đông máy, nên tin bán có thể đến muộn hơn
  5 phút. Cần đúng giờ hơn thì chạy `--loop` trên một VPS.
- Repo public không có hoạt động 60 ngày thì GitHub tự tắt lịch chạy; workflow tự
  tạo một commit trống mỗi 45 ngày để tránh việc này.

## Thử trên nhóm coin khác

```bash
python run_backtest.py --config config_midcap_now.yaml  --out results_midcap_now
python run_backtest.py --config config_midcap_2021.yaml --out results_midcap_2021
```

- `config_midcap_now.yaml`: 25 coin khoảng hạng 20-50 hiện nay (danh sách gần đúng).
- `config_midcap_2021.yaml`: 25 coin khoảng hạng 20-50 vào đầu 2021, gồm cả coin
  đã tụt hạng hoặc bị hủy niêm yết (MKR, WAVES). Đây là phép thử công bằng hơn,
  vì năm 2021 không ai biết coin nào sẽ còn trụ lại.

Kết quả 2021-2026: cả hai nhóm đều có lãi nhưng kém nhóm top 5 và sụt vốn sâu hơn
(-36% và -26%, so với -14% của nhóm top 5).

## Cấu trúc

```
config.yaml            tham số chiến lược, rủi ro, phí
download_data.py       tải dữ liệu từ Binance
run_backtest.py        chạy backtest và xuất báo cáo
run_live.py            theo dõi thời gian thực, nhắn Telegram khi mua/bán (mô phỏng)
bot/live.py            phát lại bộ máy backtest trên nến mới nhất, soạn tin nhắn
bot/telegram.py        gửi tin nhắn qua Telegram Bot API
.github/workflows/     chạy run_live.py mỗi 5 phút trên GitHub Actions
bot/indicators.py      ATR, mức tăng của nến so với σ, ADX ngày, đáy các nến trước
bot/strategy.py        tạo tín hiệu (dùng chung cho backtest và chạy thật)
bot/risk.py            tính khối lượng lệnh
backtest/engine.py     mô phỏng danh mục, có phí và trượt giá
backtest/report.py     chỉ số, bảng theo năm, biểu đồ
tests/                 kiểm tra không nhìn trước tương lai, luật mua bán, sổ sách, sizing
```

## Về dữ liệu đi kèm

Các file trong `data/` được gộp từ nến 1 phút của một kho lưu trữ bên thứ ba
trên GitHub (xem `scripts/build_data_from_github_mirror.py`), vì môi trường
viết project này không truy cập được API Binance. Các mốc giá lớn đã được đối
chiếu, nhưng bạn nên chạy `download_data.py` để lấy dữ liệu gốc từ sàn rồi
backtest lại.

## Giới hạn của backtest

- Giả định lệnh stop khớp đúng giá stop trừ 0,05%. Khi thị trường sập nhanh,
  trượt giá thực tế có thể lớn hơn nhiều. Ví dụ ngày 10/10/2025, nhiều altcoin
  rơi sâu hơn giá stop 50% chỉ trong một nến 4h.
- Kết quả phụ thuộc mốc chia nến. Với nến 4h của sàn (bắt đầu 00:00 UTC), 500 USDT
  thành 5.460 USDT; dời mốc đi 1, 2 và 3 giờ thì trung bình bốn mốc là 4.365 USDT.
- Chưa làm tròn khối lượng theo bước giá (lot size) của từng cặp.
- 5 cặp được chọn là những coin lớn của hiện tại, tức là đã "sống sót" -
  kết quả quá khứ vì thế đẹp hơn so với việc chọn coin tại thời điểm đó.
- Kết quả quá khứ không đảm bảo kết quả tương lai.
