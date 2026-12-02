# 9Office

Bộ soạn thảo văn bản, bảng tính, trình chiếu và PDF mang thương hiệu 9pos, build từ mã nguồn mở
**ONLYOFFICE Desktop Editors v9.4.1** (AGPLv3). Do Công ty TNHH Tổng hợp Ngọc Mỹ Kim sửa đổi và phát hành.

> 9Office là bản đã sửa đổi của ONLYOFFICE Desktop Editors do Ascensio System SIA phát triển gốc.
> ONLYOFFICE là nhãn hiệu của Ascensio System SIA. 9Office không liên kết và không được Ascensio System SIA bảo trợ.

| Màn hình khởi động | Trình cài đặt |
|---|---|
| ![splash](docs/img/splash.png) | ![installer](docs/img/installer-light.png) |

| Icon | Thanh tiêu đề | Trang giới thiệu (About) |
|---|---|---|
| ![icon](docs/img/icon.png) | ![title](docs/img/titlebar-light.png) ![title dark](docs/img/titlebar-dark.png) | ![about](docs/img/about-light.png) |

## Repo này chứa gì

Repo **không** chép lại toàn bộ mã nguồn ONLYOFFICE (vài GB). Repo chỉ chứa phần của 9Office:

```
branding/branding.json        tên sản phẩm, công ty, màu, URL, mã định danh ứng dụng
branding/overlay/             logo/icon đã sinh sẵn, đặt đúng đường dẫn như trong mã nguồn ONLYOFFICE
branding/tools/make_assets.py sinh lại toàn bộ logo/icon từ branding.json
scripts/build.py              tải mã nguồn đúng tag → áp branding → build → đóng gói
scripts/apply_branding.py     thay logo, tên, khóa registry, ghi công ONLYOFFICE (chạy lại nhiều lần vẫn an toàn)
scripts/fetch_sources.py      clone các repo ONLYOFFICE đúng tag (dùng logic của build_tools)
scripts/pack_source.py        đóng gói mã nguồn đầy đủ để kèm mỗi bản phát hành (nghĩa vụ AGPL)
build-windows.ps1             kiểm tra công cụ rồi build bộ cài .exe
build-linux.sh                build bản chạy thử trên Ubuntu
```

## Build bộ cài Windows

Cài một lần:

- Git, **Python 3.11** (V8 không chạy với Python 3.12 trở lên; giữ bản Python mới cũng được, script tự chọn 3.11) và Strawberry Perl (OpenSSL cần)
- Node.js 18+, rồi chạy `npm install -g grunt-cli`
- Visual Studio 2019, workload "Desktop development with C++" và Windows 10 SDK 10.0.19041
- Qt 5.15.2, bản "MSVC 2019 64-bit" (mặc định `C:\Qt\5.15.2`)
- Inno Setup 6

Máy cần ổ đĩa trống từ 60 GB và RAM từ 16 GB. Lần build đầu mất vài giờ.

```powershell
git clone https://github.com/nguyenhuy289/9Office_ONLYOFFICE.git C:\9Office
cd C:\9Office
powershell -ExecutionPolicy Bypass -File .\build-windows.ps1 -CheckOnly   # chỉ kiểm tra máy
powershell -ExecutionPolicy Bypass -File .\build-windows.ps1              # build thật
```

Lưu ý khi gõ lệnh PowerShell:
- Đường dẫn có dấu cách phải để trong ngoặc kép, và muốn chạy thì thêm `&` phía trước: `& "G:\Google Drive\...\build-windows.ps1"`. Chỉ gõ chuỗi trong ngoặc kép thì PowerShell chỉ in lại chuỗi đó, không chạy gì.
- `cd` vào thư mục có dấu cách cũng phải có ngoặc kép: `cd "G:\Google Drive\..."`.
- Không để mã nguồn tải về (`work`) nằm trong Google Drive/OneDrive: ~60 GB sẽ bị đồng bộ lên mạng. Nếu repo nằm trong Google Drive, script tự chuyển `work` sang `C:\9office-work` (đổi bằng `-Work D:\9office-work`).

Bộ cài nằm ở `dist\9Office_Setup.exe` (đổi tên trong `branding.json` → `product.installer_name`).

Build lại sau khi sửa logo/thông tin (không tải lại mã nguồn):

```powershell
.\build-windows.ps1 -Steps brand,make,package
```

## Build trên Ubuntu (chạy thử)

```bash
./build-linux.sh          # cần sudo: automate.py của ONLYOFFICE tự cài gói apt, Qt 5.9.9, sysroot
```

Kết quả: `work/build_tools/out/linux_64/onlyoffice/desktopeditors/DesktopEditors`.

## Đổi logo, màu, thông tin công ty

1. Sửa `branding/branding.json`. Hai mục còn trống là `company.email` và `company.phone`. Để trống thì trang About sẽ ẩn dòng email/điện thoại.
2. Nếu đổi tên, màu hoặc chữ trên logo: chạy `python3 branding/tools/make_assets.py` (cần Linux/WSL có `rsvg-convert`, `fonttools`, `Pillow` và font Poppins/Inter, đường dẫn font khai báo trong `branding.json`).
3. Commit `branding/overlay/` và `docs/img/`, rồi build lại với `-Steps brand,make,package`.

Muốn dùng đúng file logo 9pos gốc thay cho logo vẽ bằng script: thay hàm `mark()` trong `make_assets.py` bằng nội dung SVG gốc, chạy lại bước 2.

## 9Office thay đổi gì so với ONLYOFFICE

| Hạng mục | Thay đổi |
|---|---|
| Tên hiển thị | "ONLYOFFICE" → "9Office" (cửa sổ, About, file properties, trình cài đặt, lời chào trang đầu) |
| Logo, icon | Icon ứng dụng, logo thanh tiêu đề, splash, logo About trong editor, ảnh trình cài đặt, icon Linux |
| Mã định danh | Thư mục dữ liệu `%LOCALAPPDATA%\9Office`, registry `HKLM\Software\9Office\DesktopEditors`, mutex, AppUserModelID, ProgID liên kết file. Cài song song với ONLYOFFICE được, chỉ dùng chung giao thức `oo-office` |
| Tự cập nhật | **Tắt** (`updmodule`), để 9Office không tự tải bản ONLYOFFICE chính hãng đè lên. Muốn lên bản mới: đổi `upstream_tag` rồi build lại |
| Thông tin nhà phát hành | Ngọc Mỹ Kim, website 9pos.vn |
| Ghi công | About ở trang đầu và trong từng editor ghi rõ dựa trên ONLYOFFICE của Ascensio System SIA, đã sửa đổi, kèm link mã nguồn; cài thêm `9OFFICE-NOTICE.txt` cạnh `LICENSE.txt` |

Giữ nguyên: toàn bộ tính năng soạn thảo, `LICENSE.txt` gốc của ONLYOFFICE, mọi thông báo bản quyền Ascensio System SIA, tên định dạng "ONLYOFFICE Form" (tên định dạng file), kết nối tới các dịch vụ đám mây (ONLYOFFICE, Nextcloud, ownCloud).

## Mã nguồn đầy đủ của bản phát hành

Mỗi bản 9Office phát hành kèm mã nguồn đầy đủ (ONLYOFFICE đã sửa + thư viện bên thứ ba) ở trang
[Releases](https://github.com/nguyenhuy289/9Office_ONLYOFFICE/releases), chia thành nhiều phần `.001`, `.002`… vì GitHub giới hạn 2 GB mỗi file.

Tải hết các phần về cùng một thư mục rồi ghép lại:

```bat
copy /b 9Office-source-9.4.1.22.tar.gz.001+9Office-source-9.4.1.22.tar.gz.002+9Office-source-9.4.1.22.tar.gz.003 9Office-source-9.4.1.22.tar.gz
```

Trên Linux/macOS: `cat 9Office-source-9.4.1.22.tar.gz.* > 9Office-source-9.4.1.22.tar.gz`.

Ngoài ra có thể tự dựng lại đúng mã nguồn này bằng `python scripts/build.py --steps fetch,brand` (tải ONLYOFFICE tag `v9.4.1.22` rồi áp các thay đổi trong repo này).

## Nghĩa vụ giấy phép khi cài cho khách

ONLYOFFICE dùng AGPLv3 kèm điều khoản bổ sung (xem `LICENSE-ONLYOFFICE.txt`). Từ v9.4.0 không còn điều khoản bắt giữ logo ONLYOFFICE. Script đã làm sẵn phần kỹ thuật. Phần còn lại anh phải tự làm:

- [ ] **Chuyển repo này sang public** trước khi cài 9Office cho khách. Hiện repo đang private.
- [ ] Mỗi bản phát hành: chạy `python scripts/pack_source.py`, rồi `python scripts/split_file.py dist/9Office-source-<phiên bản>.tar.gz`, và đưa các phần `.001`, `.002`… lên GitHub Releases cùng file `9Office_Setup.exe`.
- [ ] Không xóa các dòng ghi công ONLYOFFICE, `LICENSE.txt`, `9OFFICE-NOTICE.txt`.
- [ ] Không dùng logo ONLYOFFICE, không dùng "ONLYOFFICE" làm tên sản phẩm hay tên quảng cáo. Nên cân nhắc đổi tên repo thành `9Office` cho gọn.
- [ ] Ghi mỗi lần sửa vào `CHANGELOG.md` (điều khoản bổ sung yêu cầu ghi ngày sửa đổi).
- [ ] Không cấm khách sao chép hoặc cài 9Office cho người khác (AGPL cho phép họ làm vậy).

Dùng nội bộ trong công ty thì không phát sinh nghĩa vụ công bố mã nguồn. Đây không phải tư vấn pháp lý.

## Trạng thái

- [x] Logo, icon, ảnh trình cài đặt đã sinh
- [x] Script branding đã chạy thử trên mã nguồn `v9.4.1.22` của `build_tools`, `desktop-apps`, `web-apps`: mọi chỗ sửa đều khớp, chạy lại lần 2 không đổi gì, `About.js` và `version.h` qua kiểm tra cú pháp
- [ ] Chưa build trọn bộ thành `.exe`: cần máy Windows có đủ công cụ ở trên
- [ ] Gói `.deb`/`.rpm` Linux chưa đổi thương hiệu, hiện chỉ có bản chạy thử

Repo `onlyoffice.github.io` (plugin) không có tag `v9.4.1.22`, nên `build_tools` tự lấy nhánh `master`. Đây là hành vi gốc của ONLYOFFICE.
