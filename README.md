# The Cat Lady — Bản Việt Hóa (Installer 1-Click)

Bản Việt hóa hoàn chỉnh cho tựa game kinh dị tâm lý **The Cat Lady** (Harvester Games / AGS 3.4.1).

## Tính năng chính
- **Dịch trọn vẹn 7.034 dòng** hội thoại, mô tả vật phẩm, menu chính, tùy chọn, màn hình lưu/tải game.
- **Đổi ngôn ngữ ngay trong game (mới từ v1.1.0):** Thêm trực tiếp mục **`NGÔN NGỮ: TIẾNG VIỆT`** vào menu **Tùy chọn (`Options`)** bên trong game (thay vào slot `Portuguese`), giúp bật/tắt Tiếng Việt ngay khi đang chơi mà vẫn giữ nguyên 100% file `TheCatLady.exe` gốc.
- **14 font chữ Việt hóa đầy đủ dấu** (`Palatino Linotype`, `Linux Libertine`, `Noto Serif`, `Liberation Serif`), hiển thị chuẩn không ô vuông hay lỗi ký tự.
- **Việt hóa đồ họa (30 sprite + 4 màn chơi):** Màn hình cảnh báo 18+, Logo *Quý Bà Mèo*, Màn hình *Bạn Đã Chết*, Credit mở đầu, Sơ đồ chung cư & ghi chú của Mitzi, Thông báo kết bạn, Bức tường thư tuyệt mệnh, Màn hình máy tính và các biển báo trong bệnh viện/khu phố.
- **An toàn tuyệt đối, không sửa `TheCatLady.exe` gốc:** Toàn bộ bản dịch hoạt động bằng cơ chế file rời (`loose file overrides`) của Adventure Game Studio nên giữ nguyên 100% tính ổn định của game và plugin.
- **Tiện ích 1-Click:**
  - Tự động tìm thư mục game (Steam / GOG) hoặc cho phép tự chọn đường dẫn.
  - Bấm 1 nút **Cài Việt Hóa** là xong.
  - Hỗ trợ **Gỡ Việt Hóa** sạch sẽ về nguyên bản bất cứ lúc nào (giữ nguyên file save).
  - Hỗ trợ **Đổi ngôn ngữ nhanh** giữa *Tiếng Việt*, *English (Gốc)* hoặc các ngôn ngữ khác (tự động tắt/bật font tiếng Việt tránh xung đột ký tự), hoặc mở trực tiếp `winsetup.exe`.

## Tải về & Sử dụng
1. Tải tệp **`TheCatLady_VietHoa_Setup.exe`** mới nhất tại trang **[Releases](https://github.com/hoanfnho7/TheCatLady-VietHoa/releases)**.
2. Mở `TheCatLady_VietHoa_Setup.exe`, chọn thư mục chứa `TheCatLady.exe` (nếu tool chưa tự nhận diện).
3. Bấm **Cài Việt Hóa**, chờ khoảng 10–15 giây để đóng gói đồ họa rời, sau đó bấm **Chơi Game**!

> **Lưu ý khi dùng `winsetup.exe`:** Bạn có thể đổi ngôn ngữ ngay trong công cụ này (mục **3. Đổi ngôn ngữ nhanh**) hoặc trong `winsetup.exe` -> *Language* -> `Vietnamese`. Nếu chuyển sang tiếng Anh hoặc tiếng khác qua `winsetup.exe`, nên dùng nút **Đổi ngôn ngữ** trên tool để tạm tắt font Việt hóa cho các ngôn ngữ khác hiển thị chuẩn dấu gốc.

## Tự build từ mã nguồn
```bash
pip install pillow numpy pyinstaller
python build_exe.py
```

## Bản quyền
Repository này **không** chứa bất kỳ tệp thực thi, âm thanh, video hay dữ liệu gốc có bản quyền nào của *The Cat Lady*. Toàn bộ bản dịch và bộ cài đặt được chia sẻ miễn phí cho cộng đồng người sở hữu game bản quyền (Steam / GOG).
