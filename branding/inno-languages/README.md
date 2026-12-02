# File ngôn ngữ Inno Setup không chính thức

Trình cài đặt ONLYOFFICE (`desktop-apps/package/inno/common.iss`) dùng thêm 16 ngôn ngữ (có tiếng Việt) không có sẵn trong bản cài Inno Setup. Máy build của ONLYOFFICE chép sẵn các file này vào `C:\Program Files (x86)\Inno Setup 6\Languages`.

Để không phải chép vào Program Files (cần quyền admin), `scripts/apply_branding.py` chép các file trong thư mục này vào `desktop-apps/package/inno/languages/` và trỏ `MessagesFile` tới đó.

Nguồn: https://github.com/jrsoftware/issrc/tree/main/Files/Languages/Unofficial (commit `778ec14b`), phân phối theo giấy phép Inno Setup và ghi công người dịch ở đầu mỗi file.
