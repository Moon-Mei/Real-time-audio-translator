# Sơ đồ luồng của app

Code bám theo sơ đồ này. Muốn đổi luồng thì sửa sơ đồ trước, rồi mới sửa code.

```mermaid
flowchart TD
    subgraph START["Khởi động"]
        A1["Mở app"] --> A2{"Có GPU NVIDIA?"}
        A2 -->|Không| A4["Báo cần GPU NVIDIA<br/>rồi dừng"]
        A2 -->|Có| A5["Tải model large-v3 nếu chưa có,<br/>rồi nạp vào bộ nhớ"]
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

`audio.py`, `translate.py`, `overlay.py`, `main.py` đã chạy được. Lịch sử câu, phím tắt, bộ lọc và `settings.py` chưa làm.

| Phần | File | Ngày |
|---|---|---|
| Thu âm, tách câu | `audio.py` | 1 |
| Chọn ngôn ngữ, dịch | `translate.py` | 1 |
| Thanh phụ đề, nút Bật/Tắt | `overlay.py` | 2 |
| Lọc chữ bịa | `translate.py` | 3 |
| Lịch sử câu, phím tắt | `overlay.py` | 3 |
| Lưu cài đặt (người dùng tự viết) | `settings.py` | 3 |
| Khởi động, chọn và tải model | `main.py` | 1, hoàn thiện ngày 4 |

## Độ trễ

Tính từ lúc người nói dừng đến lúc phụ đề hiện: chờ VAD xác nhận hết câu, chờ trong hàng đợi, nhận ngôn ngữ, rồi dịch. Mục tiêu là tổng không quá 3 giây. Ngày 1 đo riêng từng đoạn để biết chỗ nào chậm.
