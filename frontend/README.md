# Frontend StockScreener

Tab Xếp hạng được triển khai trước; năm route khác hiện là khung trang.

## Chạy local

1. Chạy backend từ thư mục gốc: `.\.venv\Scripts\python.exe -m uvicorn screener.api.main:app --port 8000`.
2. Trong `frontend/`: `npm ci`.
3. Tạo `.env.local` với `VITE_API_BASE_URL=http://127.0.0.1:8000`.
4. Chạy `npm run dev`, mở http://127.0.0.1:5173.

`npm test` chạy kiểm thử; `npm run build` kiểm tra TypeScript strict và tạo `dist/`.

## Deploy

Root Directory: `frontend`; Build Command: `npm run build`; Output: `dist`.
Đặt `VITE_API_BASE_URL` thành địa chỉ HTTPS công khai của backend. Backend cần database và bộ thu riêng; đặt `ALLOWED_ORIGINS` bằng origin frontend, phân cách bằng dấu phẩy. Không đặt khóa SSI/NEO trong biến `VITE_*`.

Chưa tự triển khai hạ tầng hoặc đưa ứng dụng lên mạng.
