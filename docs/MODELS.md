# Tải model từ Hugging Face

Dự án dùng model Whisper đã chuyển sang định dạng của faster-whisper, do Systran đăng. Cả ba model dưới đây tải miễn phí, không cần tài khoản, giấy phép MIT.

| Model | Link | Dung lượng | Dùng khi |
|---|---|---|---|
| small | [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small/tree/main) | 0,5 GB | Nhanh nhất nhưng hay dịch sai |
| medium | [Systran/faster-whisper-medium](https://huggingface.co/Systran/faster-whisper-medium/tree/main) | 1,5 GB | Muốn nhanh và nhẹ hơn |
| large-v3 | [Systran/faster-whisper-large-v3](https://huggingface.co/Systran/faster-whisper-large-v3/tree/main) | 3,1 GB | Mặc định, dùng khoảng 1,7 GB VRAM |

App cần GPU NVIDIA. Chỉ cần tải `large-v3`, hai model còn lại là tùy chọn.

App tự tải `large-v3` khi bạn bấm Download trong lần mở đầu tiên, và đặt ở `%LOCALAPPDATA%\RealTimeAudioTranslator\models`. Các cách dưới đây chỉ cần khi chạy từ mã nguồn và muốn tải tay.

Bản nén (int8) không có link riêng. faster-whisper tự nén lúc mở model, nên bạn vẫn tải các file ở trên.

## Cách 1: tải bằng lệnh

Mở PowerShell trong thư mục `Real-time-audio-translator`, rồi chạy lần lượt:

```powershell
py -3.11 -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install huggingface_hub
```

```powershell
.\.venv\Scripts\hf.exe download Systran/faster-whisper-large-v3 --local-dir models/faster-whisper-large-v3
```

Với model khác, thay `large-v3` bằng `small` hoặc `medium` ở cả hai chỗ.

## Cách 2: tải bằng trình duyệt

1. Mở link trong bảng.
2. Bấm biểu tượng tải ở từng file cần thiết.
3. Đặt các file vào đúng thư mục như bên dưới, giữ nguyên tên file.

`small` và `medium` cần 4 file:

```
models/faster-whisper-medium/
  config.json
  model.bin
  tokenizer.json
  vocabulary.txt
```

`large-v3` cần 5 file:

```
models/faster-whisper-large-v3/
  config.json
  model.bin
  preprocessor_config.json
  tokenizer.json
  vocabulary.json
```

## Kiểm tra sau khi tải

File `model.bin` phải có dung lượng gần đúng như sau. Nhỏ hơn nhiều nghĩa là tải chưa xong.

| Model | model.bin |
|---|---|
| small | 484 MB |
| medium | 1.528 MB |
| large-v3 | 3.087 MB |

Windows Explorer tính theo đơn vị khác nên số hiện ra nhỏ hơn khoảng 5-7%.

## Dễ tải nhầm

- `openai/whisper-medium` và các repo khác của OpenAI dùng định dạng khác, faster-whisper không mở trực tiếp được.
- `large-v3-turbo` chạy nhanh nhưng không được huấn luyện để dịch sang tiếng Anh.
- Model có đuôi `.en` chỉ nghe được tiếng Anh.

Không đưa thư mục `models` lên GitHub. GitHub chặn file lớn hơn 100 MB.
