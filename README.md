# Cô Đồng Bổ Cau — TikTok Live Interactive Overlay

Hệ thống tự động đọc dữ liệu **TikTok Live** theo thời gian thực, xử lý hàng đợi xem quẻ / phong thủy / réo tên tri ân, tổng hợp giọng nói tiếng Việt (**TTS**) và phát overlay dọc `9:16` (`1080x1920`) kèm nhạc nền tự động giảm âm lượng (**auto-ducking**) cho **TikTok LIVE Studio**.

---

## Kiến trúc hệ thống

- **Server xử lý (Ubuntu Server / LAN / Tailscale):** Chạy backend `FastAPI` + `Uvicorn` (`server.py`), kết nối trực tiếp tới phiên live qua `TikTokLive` (`ingest.py`), tạo giọng đọc bằng `edge-tts` / `gTTS` (`tts.py`) và lưu nhạc nền cục bộ.
- **Máy phát live (Windows + TikTok LIVE Studio):**
  - Nguồn Web / Browser Source trỏ tới `http://<IP-Server>:8000/` để hiển thị overlay và phát âm thanh.
  - Bảng điều khiển từ xa tại `http://<IP-Server>:8000/admin` (mở trên trình duyệt laptop hoặc điện thoại).

---

## Tính năng chính

- **Điều khiển hoàn toàn qua Web (`/admin`):**
  - Nhập `username` TikTok để kết nối / ngắt kết nối phiên live trực tiếp, hỗ trợ tự động kết nối lại khi server khởi động.
  - Theo dõi **số mắt xem**, **lượt thả tim**, **số người đang chờ**, trạng thái kết nối.
  - **Bật / Tắt bảng hướng dẫn luật** trên màn hình live (`/`) khi muốn dùng title có sẵn của TikTok LIVE Studio.
  - Điều khiển hàng đợi: nói ngẫu nhiên lúc rảnh (`IDLE`), bỏ qua lượt đang đọc (`skip`), xóa hàng đợi (`clear`), test réo tên 10 hoa hồng.
- **Luật tương tác tự động (`state.py`):**
  - **Xem Quẻ (`que`):** Tặng **1 hoa hồng** (`Rose`) + bình luận ngày sinh `@dd/mm/yyyy` (hỗ trợ dấu `/`, `-`, `.`, khoảng trắng; thời gian giữ điểm `TTL = 300s`).
  - **Xem Phong Thủy (`phongthuy`):** Tặng **5 hoa hồng** hoặc quà từ **5 xu** trở lên + bình luận `@dd/mm/yyyy` (luận Can Chi, Ngũ Hành, màu hợp, hướng tốt, số may mắn).
  - **Réo tên tri ân:** Tặng đủ **10 hoa hồng** (tính cả cộng dồn trong `TTL`) để được ưu tiên réo tên chúc mừng.
  - **Cảm ơn tương tác:** Tự động cảm ơn mỗi mốc **500 lượt tim** và nhắc cảm ơn mắt xem định kỳ mỗi **3–5 phút** vào lúc rảnh (không ngắt quẻ khách đang xem).
- **Giọng đọc & Văn phong (`fortune.py`, `lines.py`, `tts.py`):**
  - Văn phong giải trí *"cô đồng bổ cau — đúng nhận sai cãi"*, lọc từ nhạy cảm trước khi hiển thị và đọc (`textsafe.py`).
  - Sử dụng `edge-tts` (giọng `vi-VN-HoaiMyNeural`), tự động chuyển dự phòng sang `gTTS` khi cần, cache file `.mp3` tại `audio/`.
- **Nhạc nền Auto-ducking (`music/`):**
  - Tự phát lặp danh sách nhạc trong thư mục `music/` (`.mp3`, `.m4a`, `.webm`, `.ogg`, `.wav`).
  - Tự động hạ nhỏ âm lượng nhạc khi cô đồng cất giọng và tăng lại mượt mà sau khi đọc xong.
  - Hỗ trợ tải audio từ link YouTube bằng `yt-dlp` ngay trên `/admin`.

---

## Cấu trúc thư mục

```text
tiktok-bot-codong/
├── server.py         # FastAPI server, WebSocket, hàng đợi TTS, API /admin & nhạc nền
├── ingest.py         # Kết nối TikTokLive (Comment, Gift, Like, RoomUserSeq)
├── state.py          # Bộ đếm điểm, tích lũy hoa hồng & phân tích ngày sinh
├── fortune.py        # Logic tính cung hoàng đạo, số chủ đạo, Can Chi - Ngũ Hành & lời đọc
├── lines.py          # Kho câu thoại lúc rảnh & câu cảm ơn tim / mắt xem
├── tts.py            # Tổng hợp giọng nói edge-tts / gTTS & dọn cache audio
├── textsafe.py       # Chuẩn hóa nickname & lọc nội dung nhạy cảm
├── index.html        # Giao diện overlay 1080x1920 chiếu lên TikTok Studio
├── admin.html        # Bảng điều khiển web tại /admin
├── static/           # Hình nền SVG (bg.svg) & CSS/JS bổ sung
├── sim.py            # Script mô phỏng gift/comment offline để test luồng
├── test_state.py     # Unit test cho state.py
└── test_tts.py       # Script test TTS
```

---

## Cài đặt & Chạy

### 1. Tạo môi trường ảo và cài thư viện
```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn pydantic httpx TikTokLive==7.0.1 edge-tts gTTS yt-dlp python-multipart
```

### 2. Chạy server
```bash
uvicorn server:app --host 0.0.0.0 --port 8000
```
- Màn hình live (nhúng vào TikTok LIVE Studio): `http://<IP-Server>:8000/`
- Trang điều khiển: `http://<IP-Server>:8000/admin`

*(Tùy chọn: có thể chạy độc lập bộ đọc CLI bằng `python ingest.py <tiktok_username>` khi `server.py` đang chạy ở cổng `8000`.)*

### 3. Thêm nhạc nền
Copy các file nhạc (`.mp3`, `.m4a`, `.webm`, `.ogg`, `.wav`) vào thư mục `music/` cùng cấp với `server.py`, hoặc dán link YouTube trong mục **Nhạc nền** trên `/admin`.

### 4. Chạy tự động trên Ubuntu Server (`systemd`)
Tạo file `/etc/systemd/system/tiktok-bot.service`:

```ini
[Unit]
Description=TikTok Live Bot Web Server
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=nvh
WorkingDirectory=/home/nvh/tiktok-bot
ExecStart=/home/nvh/tiktok-bot/venv/bin/uvicorn server:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

Kích hoạt service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now tiktok-bot
sudo systemctl status tiktok-bot
```

---

## Kiểm thử offline

```bash
python sim.py
python test_state.py
```

---

## Lưu ý

- Không đẩy các thư mục/file cục bộ như `venv/`, `music/`, `audio/`, `config.json`, `*.mp3` lên Git repository.
- Nếu kết nối thử nhiều kênh liên tiếp quá nhanh, TikTok có thể tạm chặn (`WebcastBlockedError: DEVICE_BLOCKED`); hệ thống sẽ tự giãn thời gian chờ trước khi thử lại.
- Nội dung quẻ và phong thủy chỉ mang tính chất giải trí trên phiên live.# tiktok-bot-codong