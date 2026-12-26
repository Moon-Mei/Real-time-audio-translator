# Sơ đồ luồng của app

Code bám theo sơ đồ này. Muốn đổi luồng thì sửa sơ đồ trước, rồi mới sửa code.

```mermaid
flowchart TD
    subgraph START["Khởi động"]
        A1["Mở app"] --> A2{"Có GPU NVIDIA?"}
        A2 -->|Không| A4["Báo cần GPU NVIDIA<br/>rồi dừng"]
        A2 -->|Có| A3{"Đã có model?"}
        A3 -->|Chưa| A6["Người dùng bấm Download<br/>tải large-v3, 3,1 GB"]
        A3 -->|Có| A5["Nạp model vào bộ nhớ"]
        A6 --> A5
    end

    subgraph T1["Luồng 1: thu âm"]
        B1["Lấy âm thanh hệ thống<br/>PyAudioWPatch"] --> B2["Đổi sang 16 kHz mono"]
        B2 --> B3{"Hết câu, hoặc<br/>dài quá 8 giây?<br/>Silero VAD"}
        B3 -->|Chưa| B1
    end

    Q[["Hàng đợi câu nói<br/>đầy thì bỏ câu cũ nhất"]]

    subgraph T2["Luồng 2: nhận dạng và dịch (faster-whisper)"]
        C1{"Ngôn ngữ chính<br/>hay tiếng Anh?"}
        C1 -->|"Chính (mặc định Nhật)"| C2["translate<br/>dịch sang tiếng Anh"]
        C1 -->|Tiếng Anh| C3["transcribe<br/>chép lại lời nói"]
        C2 --> C4{"Chữ bịa do nhạc<br/>hoặc tiếng game?"}
        C3 --> C4
        C4 -->|Có| C5["Bỏ"]
    end

    subgraph T3["Luồng 3: giao diện (PySide6)"]
        D1["Thanh phụ đề nổi"]
        D2["Lịch sử câu"]
        D3["Nút và phím tắt<br/>Bật/Tắt, ẩn/hiện"]
    end

    A5 --> B1
    B3 -->|Rồi| Q
    Q --> C1
    C4 -->|Không| D1
    C4 -->|Không| D2
    D3 -.->|Bật/Tắt| B1
```

## Làm phần nào vào ngày nào

Tất cả đã làm xong.

| Phần | File | Ngày |
|---|---|---|
| Thu âm, tách câu | `audio.py` | 1 |
| Chọn ngôn ngữ, dịch | `translate.py` | 1 |
| Thanh phụ đề, nút Bật/Tắt | `overlay.py` | 2 |
| Lọc chữ bịa | `translate.py` | 3 |
| Lịch sử câu | `overlay.py` | 3 |
| Phím tắt toàn máy | `hotkeys.py` | 3 |
| Lưu cài đặt | `settings.py` | 3 |
| Tìm và tải model | `model.py` | 4 |
| Khởi động | `main.py`, `overlay.py` | 1, 2 |
| Đóng gói, file cài | `packaging/build.ps1`, `packaging/installer.iss` | 4 |

## Độ trễ

Tính từ lúc người nói dừng đến lúc phụ đề hiện: chờ VAD xác nhận hết câu, chờ trong hàng đợi, nhận ngôn ngữ, rồi dịch. Mục tiêu là tổng không quá 3 giây.
