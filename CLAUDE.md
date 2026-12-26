# Hướng dẫn cho Claude

Đọc hết file này và [docs/FLOW.md](docs/FLOW.md) trước khi làm. Code phải bám theo sơ đồ trong FLOW.md. Đây là bản ghi các quyết định đã bàn với người dùng ngày 2026-12-25. Opus lên kế hoạch, Sonnet viết phần lớn code. Khi yêu cầu mới của người dùng khác với file này, làm theo yêu cầu mới rồi cập nhật file.

## Tình trạng hiện tại

Cập nhật lần cuối: 2026-12-26

- Đã có đủ tính năng bản đầu trên nhánh `v1`. Nhánh `main` và tag `day2` là bản cũ, giữ để quay lại.
- Việc còn lại: người dùng xem thử với stream thật, thử trên máy khác, quay demo, đưa repo lên GitHub và tạo Release. Remote là https://github.com/Moon-Mei/Real-time-audio-translator. Người dùng tự push. Không push khi chưa được người dùng đồng ý.
- Chạy kiểm tra: `.venv\Scripts\python.exe test_app.py`
- Đo trên file: `.venv\Scripts\python.exe main.py --file <video> --minutes 5`
- Tạo file cài: `packaging\build.ps1`, cần PyInstaller và Inno Setup 6

Cuối mỗi buổi làm, sửa mục này và thêm một dòng vào Nhật ký ở cuối file.

## Mục tiêu

App Windows nghe âm thanh hệ thống và hiện phụ đề tiếng Anh cho lời nói tiếng Nhật và các tiếng khác trên thanh nổi. Dùng cho video và livestream YouTube không có phụ đề, loại chính là VTuber và stream game.

Người dùng muốn dùng app hằng ngày và đưa repo vào profile. App cần đủ dễ để người không biết code cũng cài được.

## Quyết định người dùng đã chốt

| Việc | Quyết định |
|---|---|
| Đầu vào | Lời nói từ âm thanh, không lấy phụ đề của YouTube |
| Dạng app | Thanh phụ đề nổi trên Windows |
| Xử lý | Offline hoàn toàn ở bản đầu, cả nhận dạng lẫn dịch |
| Ngôn ngữ | Nhiều tiếng sang tiếng Anh, ưu tiên thử tiếng Nhật. Đầu ra chỉ có tiếng Anh, không dịch ra và không đi qua tiếng Việt |
| Nhận ngôn ngữ | Hai ngôn ngữ: chính (người dùng chọn, mặc định tiếng Nhật) và phụ là tiếng Anh, để xử lý code-switching |
| Phần cứng | Chỉ hỗ trợ máy có GPU NVIDIA. Chạy bằng CPU mất khoảng 6,7 giây mỗi câu với `small`, quá chậm |
| Model mặc định | `large-v3` |
| Cách hiện | Đợi hết câu mới hiện, không hiện bản tạm |
| Ưu tiên | Nhanh, trễ 1-3 giây |
| Tính năng bắt buộc | File cài .exe, xem lại câu trước, phím tắt toàn máy |
| Repo | Công khai, giấy phép MIT |
| Thời gian | 3-5 ngày, người dùng có hơn 3 giờ mỗi ngày |

Người dùng đã nghe về hướng tiện ích Chrome và API online, rồi chọn các hướng trên. Đừng tự đổi lại.

## Đề xuất kỹ thuật, có thể đổi nếu số đo cho thấy cần

| Phần | Lựa chọn |
|---|---|
| Ngôn ngữ | Python 3.11 |
| Lấy âm thanh | PyAudioWPatch (WASAPI loopback) |
| Tìm chỗ hết câu | Silero VAD |
| Nhận dạng và dịch | faster-whisper, `detect_language`, rồi `translate` hoặc `transcribe` |
| Giao diện | PySide6 |

- Whisper ra thẳng tiếng Anh nên chỉ cần một model.
- Với mỗi câu, gọi `detect_language` và chỉ so xác suất của ngôn ngữ chính với `en` trong `all_language_probs`. Chính thắng thì `task="translate"`, `en` thắng thì `task="transcribe"`, cả hai đều đặt `language` cố định.
- Không dùng cờ `multilingual=True` có sẵn, vì nó không giới hạn trong hai ngôn ngữ.
- Đoạn rất ngắn dễ nhận sai. Khi hai xác suất sát nhau thì ưu tiên ngôn ngữ chính.
- Bước nhận ngôn ngữ làm tăng độ trễ. Phải đo.
- Câu trộn hai tiếng được xử lý theo một ngôn ngữ cho cả câu. Chất lượng chưa đo.
- Không dùng `large-v3-turbo` để dịch. Model này không được huấn luyện cho việc dịch.
- Nếu bản dịch quá tệ, thử tách thành hai bước: nhận dạng tiếng gốc, rồi dịch sang tiếng Anh bằng model riêng. Hỏi người dùng trước khi đổi.
- Để phần nhận dạng và dịch sau một interface nhỏ, để sau này thêm API.
- Câu nói quá dài phải được cắt ở chỗ ngắt hơi gần nhất. Thử giới hạn 8 giây trước, rồi chỉnh theo số đo.
- Thu âm, nhận dạng và giao diện chạy ở các luồng riêng, nối nhau bằng queue. Khi nhận dạng không theo kịp, bỏ đoạn cũ để độ trễ không cộng dồn.
- Thanh phụ đề có hai chế độ: khóa thì chuột bấm xuyên qua, mở khóa thì kéo được.

## Máy của người dùng

- RTX 3050 Ti Laptop, 4 GB VRAM
- i7-12700H, RAM 16 GB, Windows 11
- Python 3.11.9 và Git đã cài
- Chưa có ffmpeg và GitHub CLI

GPU chạy được với `nvidia-cublas-cu12` cài bằng pip, không cần cài CUDA riêng. Ghim bản 12.9.2.10 vì bản 12.9.3.13 không có file cho Windows. `translate.py` thêm thư mục DLL vào PATH. Gói này giải nén ra khoảng 750 MB, cần tính khi đóng gói `.exe`.

## Ngoài phạm vi bản đầu

Không tự thêm những thứ sau:

- Đầu ra bằng tiếng khác ngoài tiếng Anh, kể cả tiếng Việt
- API online
- Song ngữ
- Lưu `.srt`
- Dịch chữ trên hình (OCR)
- Đọc bản dịch thành tiếng
- Máy không có GPU NVIDIA
- Mac và Linux

## Kế hoạch

Ngày 1 đến ngày 4 đã xong ngày 2026-12-26. Người dùng yêu cầu làm hết trong một ngày và giao Claude tự quyết, gồm cả phần lưu cài đặt trước đây để người dùng tự viết.

Còn lại của ngày 5, cần người dùng:

- [ ] Xem thử với stream thật và ghi lỗi
- [ ] Cài thử trên một máy khác có GPU NVIDIA
- [ ] Quay video demo
- [ ] Đưa repo lên GitHub, tạo Release kèm file cài. Commit đang mang tên và email Git của người dùng, nhắc họ trước khi công khai

## Bản đầu đạt khi

- Phần lớn câu hiện trong 3 giây sau khi người nói dừng, trên máy người dùng.
- Chạy liên tục 1 giờ không treo.
- Đọc phụ đề hiểu được ý chính của stream.

## Cách làm việc với người dùng

- Trả lời bằng tiếng Việt, ngắn gọn.
- Người dùng đọc hiểu Python ở mức ổn và biết dùng GitHub. Sau mỗi phần, giải thích ngắn code làm gì.
- Khi còn nhiều điều cần hỏi, hỏi từng câu một.
- Hỏi trước khi tải model, push lên GitHub hoặc thêm tính năng.
- Báo số đo thật. Chưa đo thì nói là chưa đo.
- Chỉ dùng model và thư viện hợp với việc phát hành MIT. PySide6 có giấy phép LGPL, cần kiểm tra điều kiện khi đóng gói.

## Khi nào nên dừng và gợi ý người dùng hỏi Opus

- Cần đổi một quyết định đã chốt.
- Không model nào đạt cả độ trễ lẫn chất lượng ở ngày 1.
- Đóng gói `.exe` cùng thư viện GPU vẫn hỏng sau 2 cách thử khác nhau.
- Kế hoạch trễ hơn một ngày.

## Bẫy đã gặp

- Không đóng gói thư viện `av`: bản cài bằng pip kèm x264 và x265 (GPL). `audio.py` có `Resampler` riêng, `main.py` thay `av` bằng module rỗng trong bản `.exe`.
- Trong `run()`, cài đặt phải lưu trước `os._exit(0)`.
- WASAPI loopback không gửi gì khi máy im lặng, nên `system_audio()` tự chèn khoảng lặng.
- Clip YouTube có thể bị quảng cáo chen vào. Xem ảnh chụp trước khi tin số đo.
- Đã thử dịch hai bước (Whisper chép tiếng Nhật, FuguMT hoặc OPUS-MT dịch sang Anh) trên hai clip. FuguMT hơn ở khoảng 6 câu, Whisper hơn ở khoảng 4 câu, còn lại ngang nhau. Không đáng thêm một bước chỉ dùng cho tiếng Nhật.

## Số đo trên video thật (2026-12-26)

Nghe trực tiếp 210 giây từ 4 clip hololive người dùng gửi (Sample.md, đã xóa), 41 câu, RTX 3050 Ti, int8_float16. Thời gian dưới đây gồm nhận ngôn ngữ và dịch, chưa gồm 0,5-0,7 giây chờ hết câu.

| Model | Giữa (từng video) | Lâu nhất | Chất lượng |
|---|---|---|---|
| small | 0,28-0,47 giây | 0,71 giây | Hay sai hẳn nghĩa |
| medium | 0,49-0,56 giây | 1,06 giây | Phần lớn hiểu được, sai tên riêng và câu la hét |

Đo lần hai cùng ngày, `medium` cạnh `large-v3`, 200 giây, 38 câu. Hai model chạy xen kẽ nên `medium` chậm hơn lần đầu.

| Model | Giữa (từng video) | Lâu nhất | VRAM | Chất lượng |
|---|---|---|---|---|
| medium | 0,50-0,76 giây | 1,22 giây | 0,9 GB | Như trên |
| large-v3 | 0,82-0,88 giây | 1,36 giây | 1,7 GB | Nhỉnh hơn ở câu nói rõ, vẫn bịa chữ khi có tiếng ồn, có lần ra chữ tiếng Việt vô nghĩa |

- Chất lượng do Claude tự đánh giá theo lời Nhật do chính Whisper chép ra (lần đầu `medium`, lần hai `large-v3`), chưa so với phụ đề gắn sẵn trong clip.
- Cả ba model bịa câu kiểu "Thank you for watching!" khi gặp nhạc hoặc hiệu ứng âm thanh, thường ở đoạn ngắn khoảng 1 giây. Ngày 3 xử lý.
- Trình duyệt trong app Claude không phát tiếng ra thiết bị âm thanh. Muốn đo trực tiếp thì mở video ở trình duyệt khác.

## Nhật ký

- 2026-12-25: chốt phạm vi, viết README.md, CLAUDE.md, MODELS.md. Chưa viết code.
- 2026-12-25: người dùng đổi phạm vi thành nhiều tiếng sang tiếng Anh, bỏ đầu ra tiếng Việt.
- 2026-12-25: người dùng chốt nhận hai ngôn ngữ (chính và tiếng Anh) để xử lý code-switching. Tên dự án tạm giữ.
- 2026-12-26: thêm FLOW.md, sơ đồ luồng của app.
- 2026-12-26: viết bản terminal. Thử `medium` int8_float16 với giọng đọc máy của Windows: dịch khoảng 0,5-0,7 giây mỗi câu ngắn, trong đó nhận ngôn ngữ khoảng 0,2 giây, VRAM cả máy khoảng 0,9 GB. Chưa đo trên stream thật tiếng Nhật.
- 2026-12-26: đo `small` và `medium` trên 4 clip trong Sample.md. `medium` tốt hơn rõ và vẫn đủ nhanh.
- 2026-12-26: đo `large-v3` cạnh `medium`. `large-v3` nhỉnh hơn một chút, chậm hơn khoảng 0,1-0,3 giây mỗi câu, vẫn trong mục tiêu.
- 2026-12-26: người dùng chốt `large-v3` làm mặc định khi có GPU.
- 2026-12-26: người dùng giới hạn app cho máy có GPU NVIDIA, bỏ chế độ CPU.
- 2026-12-26: làm thanh phụ đề nổi và đóng gói thử. Với giọng đọc máy, chữ hiện khoảng 2 giây sau khi câu kết thúc, tính cả phát âm thanh. Bản in ra terminal đã bỏ, `--file` vẫn còn để đo.
- 2026-12-26: làm xong ngày 3 và 4 trên nhánh `v1`: lịch sử, phím tắt Ctrl+Shift+F8/F9/F10, lưu cài đặt, chọn ngôn ngữ chính, tự tải model, lọc chữ bịa, file cài. Giao diện đổi sang tiếng Anh cho người dùng GitHub.
- 2026-12-26: đo trên livestream thật người dùng mở, 38 câu trong khoảng 2,5 phút: trễ giữa 1,75 giây, p95 2,19, lâu nhất 2,24 (gồm 0,5 giây chờ hết câu, lúc đó máy đang cài đặt và nén file nên có thể chậm hơn thường). Không câu nào bị bỏ vì hàng đợi đầy, bộ lọc không bỏ câu nào.
- 2026-12-26: chạy bền 1 giờ âm thanh (4 câu giọng đọc máy lặp lại, nhanh gấp 5): 664 câu, 0 lỗi, bộ nhớ không tăng.
- 2026-12-26: ngưỡng của `is_made_up` chọn từ 2 clip hololive (32 câu). Bộ lọc bỏ 6 dòng, đối chiếu phụ đề gắn sẵn thì cả 6 đều sai. Chưa thử trên clip khác ngoài livestream ở trên.
- 2026-12-26: file cài 595 MB. Đã thử cài, mở, phím tắt, khóa, ẩn, lưu cài đặt, mở hai lần, gỡ. Tải model có tải tiếp khi bị ngắt, mới thử với 58 MB đầu, chưa tải trọn 3,1 GB bằng app.
- 2026-12-26: gom file đóng gói vào `packaging/`, tài liệu phụ vào `docs/`. Người dùng xóa Sample.md và tự đưa repo lên GitHub.
- 2026-12-26: đổi tên app thành "Real-time Audio Translator" cho khớp repo GitHub, ghép lịch sử với README và LICENSE đã có trên đó. LICENSE ghi tên "moon". Thư mục trên máy vẫn tên `jp-live-subtitles`.
