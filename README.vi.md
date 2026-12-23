# Project Passport

[English](README.md)

Project Passport lưu dữ kiện, công việc và quyết định của một dự án phần mềm ở một nơi trên máy bạn, rồi xuất thành gói bàn giao mà bất kỳ ai hoặc trợ lý AI nào cũng đọc được.

- **Chỉ đọc repository Git và không bao giờ thay đổi nó.** Ứng dụng không lưu mã nguồn.
- **Cho biết mỗi thông tin đến từ đâu:** đã xác minh trong tệp, suy luận, do bạn ghi, hoặc do AI tạo.
- **Cảnh báo khi dữ kiện đã cũ** vì có commit mới.
- **Hoạt động không cần mạng** và không cần tài khoản. AI là tùy chọn, mặc định tắt.
- **Có tiếng Việt và tiếng Anh,** kể cả trong tài liệu được tạo.

## Cài đặt

Bạn cần Python 3.12 trở lên, Node.js 24 và Git 2.45 trở lên. Chạy các lệnh sau trong thư mục dự án (Windows PowerShell):

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -e ./backend
```

Trên macOS và Linux, dùng `python3` và thay `Scripts` bằng `bin`.

## Khởi động

```powershell
backend/.venv/Scripts/project-passport
```

Trình duyệt mở tại `http://localhost:8765`. Chọn **Thêm dự án** rồi nhập đường dẫn đầy đủ tới repository.

Dữ liệu nằm trong thư mục `.project-passport` ở thư mục cá nhân của bạn. Để sao lưu, hãy tắt ứng dụng rồi chép thư mục đó.

Các tài liệu chi tiết được viết bằng tiếng Anh; xem danh sách trong [README.md](README.md#documentation).

## Giấy phép

[MIT](LICENSE).
