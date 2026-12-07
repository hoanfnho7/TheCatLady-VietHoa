# The Cat Lady — Bản Việt Hóa (v1.2.0)

[![Release v1.2.0](https://img.shields.io/github/v/release/hoanfnho7/TheCatLady-VietHoa?label=T%E1%BA%A3i%20b%E1%BA%A3n%20m%E1%BB%9Bi%20nh%E1%BA%A5t&color=crimson)](https://github.com/hoanfnho7/TheCatLady-VietHoa/releases/latest)

Bản Việt hóa hoàn chỉnh (text + font + đồ họa + menu trong game) cho tựa game kinh dị tâm lý **The Cat Lady** (Harvester Games / AGS 3.4.1), hỗ trợ cả **Steam** và **GOG**.

---

## Tính năng chính

- **Dịch trọn vẹn 7.048 dòng:** Toàn bộ hội thoại, độc thoại, mô tả vật phẩm, hành động tương tác, menu chính, tùy chọn, màn hình lưu/tải game và các mẹo phím tắt v1.7.
- **Chống crash khi `Alt+Tab` / `Win+Tab` (mới ở v1.2.0):** Tùy chọn tự động chuyển `driver=OGL` (OpenGL) thay cho `D3D9` nhằm khắc phục lỗi `IDirect3DSurface9::Present failed` trên Windows 10/11.
- **Đổi ngôn ngữ ngay trong game (mới ở v1.1.0):** Thêm trực tiếp mục **`NGÔN NGỮ: TIẾNG VIỆT`** vào menu **Tùy chọn (`Options`)** bên trong game (thay vào slot `Portuguese`), giúp bật/tắt Tiếng Việt bất cứ lúc nào khi đang ở menu.
- **14 font chữ Việt hóa đầy đủ dấu:** Tích hợp 134 ký tự tiếng Việt hoa/thường vào đủ 14 slot font (`Palatino Linotype`, `Linux Libertine`, `Noto Serif`, `Liberation Serif`), không ô vuông, không lỗi dấu.
- **Việt hóa đồ họa (30 sprite + 4 màn chơi):**
  - Màn hình cảnh báo 18+, Logo *Quý Bà Mèo* (menu & bìa), Màn hình *Bạn Đã Chết*, Credit mở đầu.
  - Sơ đồ chung cư & ghi chú căn hộ của Mitzi, Thông báo kết bạn, Bức tường thư tuyệt mệnh, Màn hình máy tính, Chữ máu trên tường & các biển báo bệnh viện / khu phố.
- **Không sửa `TheCatLady.exe` gốc (chống crash):** Hoạt động hoàn toàn qua cơ chế file rời (`loose file overrides`) của AGS (`Vietnamese.tra`, `game28.dta`, `agsfnt0..13.ttf`, `acsprset.spr`, `sprindex.dat`, `room*.crm`), giữ nguyên 100% file thực thi và plugin gốc.

---

## Tải về & Cài đặt (1-Click)

1. Tải tệp **`TheCatLady_VietHoa_Setup.exe`** tại **[GitHub Releases (v1.2.0)](https://github.com/hoanfnho7/TheCatLady-VietHoa/releases/latest)**.
2. Mở `TheCatLady_VietHoa_Setup.exe` — tool sẽ tự tìm thư mục game, hoặc bấm **Chọn thư mục...** trỏ vào thư mục chứa `TheCatLady.exe`.
3. Giữ nguyên tùy chọn mặc định rồi bấm **Cài Việt Hóa** (chờ khoảng 10–15 giây để đóng gói đồ họa rời). Sau đó bấm **Chơi Game**!

---

## Đổi ngôn ngữ & Gỡ cài đặt

### 3 cách đổi qua lại giữa Tiếng Việt / Tiếng Anh / Ngôn ngữ khác
1. **Ngay trong game (khuyên dùng cho Tiếng Việt / Tiếng Anh):** Vào **Tùy chọn (`Options`)** ở menu chính -> bấm dòng **Ngôn ngữ (`Language`)** để chuyển sang **`NGÔN NGỮ: TIẾNG VIỆT`** hoặc `ENGLISH`.
2. **Qua trình cài đặt `TheCatLady_VietHoa_Setup.exe`:** Chọn ngôn ngữ ở mục **3. Đổi ngôn ngữ nhanh** -> bấm **Áp dụng ngôn ngữ**. Cách này sẽ tự động tạm tắt/bật 14 font tiếng Việt để các ngôn ngữ khác (Nga, Ba Lan, Pháp...) không bị sai dấu.
3. **Qua `winsetup.exe`:** Có thể chọn `Vietnamese` ở mục *Language* (hoặc bấm nút **Mở winsetup.exe** ngay trong tool).

### Gỡ Việt hóa về nguyên bản
- Mở `TheCatLady_VietHoa_Setup.exe` -> bấm **Gỡ Việt Hóa (Về bản gốc)**.
- Tool sẽ xóa sạch toàn bộ file rời đã thêm (`Vietnamese.tra`, `game28.dta`, `agsfnt0..13.ttf`, `acsprset.spr`, `sprindex.dat`, `room*.crm`) và khôi phục `acsetup.cfg` ban đầu. **Save game được giữ nguyên.**

---

## Lịch sử phiên bản

- **v1.2.0:**
  - Sửa lỗi mất chữ / sọc ngang trên sprite Việt hóa (`acsprset.spr`) bằng bộ nén RLE chuẩn từng dòng quét (scanline-bounded) của AGS.
  - Bổ sung **14 chuỗi tiếng Anh còn sót** (màn hình Save/Load, mẹo F1-F8, Version 1.7, v.v.), nâng tổng số chuỗi dịch lên **7.048 dòng**.
  - Thêm tùy chọn tự động chuyển `driver=OGL` chống lỗi crash `IDirect3DSurface9::Present failed` khi bấm `Alt+Tab` / `Win+Tab` trên Windows 10/11.
- **v1.1.0:**
  - Thêm trực tiếp **`NGÔN NGỮ: TIẾNG VIỆT`** vào menu **Tùy chọn (`Options`)** bên trong game (qua file rời `game28.dta`, giữ nguyên `TheCatLady.exe`).
  - Nâng bản dịch lên **7.034 dòng** (bổ sung chuỗi hiển thị ngôn ngữ trong Options).
- **v1.0.0:**
  - Phát hành bản cài đặt 1-click đầu tiên với 7.033 dòng thoại, 14 font tiếng Việt, 30 sprite và 4 màn chơi đồ họa.

---

## Tự build từ mã nguồn

```bash
pip install pillow numpy pyinstaller
python build_exe.py
```
Kiểm tra logic cài/gỡ độc lập (không chạm file game thật):
```bash
python src/patcher_core.py --self-test
```

## Bản quyền
Repository này **không** chứa bất kỳ tệp thực thi, âm thanh, video hay tài nguyên gốc có bản quyền nào của *The Cat Lady*. Bộ cài đặt chỉ đóng gói dữ liệu Việt hóa và vá động từ tệp game hợp pháp trên máy người dùng.
