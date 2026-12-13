# ITMS — Internship Training Management System

![Python 3.13+](https://img.shields.io/badge/Python-3.13%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI 0.141+](https://img.shields.io/badge/FastAPI-0.141%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![Angular 22](https://img.shields.io/badge/Angular-22-DD0031?style=flat-square&logo=angular&logoColor=white)
![PostgreSQL 16+](https://img.shields.io/badge/PostgreSQL-16%2B-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?style=flat-square&logo=vercel&logoColor=white)

ITMS là hệ thống quản lý thực tập sinh dành cho ba vai trò **Admin**,
**Mentor** và **Intern**. Dự án tích hợp quản lý đợt thực tập, đào tạo, công việc,
đánh giá, thông báo và trợ lý AI trong một ứng dụng web thống nhất.

[Demo](https://itms-two.vercel.app) · [Khởi chạy local](#khởi-chạy-local) ·
[Triển khai](#triển-khai) · [Tài liệu](#tài-liệu)

## Chức năng nổi bật

### Nền tảng chung

- Dashboard và số liệu tổng quan theo từng vai trò.
- Đăng nhập, ghi nhớ đăng nhập, đổi mật khẩu và khôi phục mật khẩu bằng OTP.
- Hồ sơ cá nhân, ảnh đại diện và trung tâm thông báo.
- Giao diện responsive trên các trang dashboard.
- Trợ lý AI lưu lịch sử hội thoại và trích dẫn nguồn dữ liệu. Các truy vấn qua
  9 công cụ tra cứu tuân theo quyền và phạm vi dữ liệu của người đang đăng nhập.

### Theo vai trò

- **Admin** quản lý tài khoản, phân quyền, đợt thực tập, thành viên và phân công
  Mentor. Admin duyệt đơn đăng ký và đề xuất thực tập, quản lý lộ trình theo vị
  trí, thư viện tài liệu, tiêu chí đánh giá và thông báo. Danh sách người dùng
  phân trang phía máy chủ. Admin có thể xóa đợt chưa có thành viên.
- **Mentor** theo dõi Intern phụ trách, tiến độ và kết quả bài kiểm tra, chấm câu
  tự luận, giao công việc cho một hoặc nhiều Intern theo chế độ làm chung hoặc
  độc lập, nhận xét bài nộp, trao đổi qua thông báo và công bố đánh giá. Mentor có
  thể đề xuất gia hạn hoặc dừng thực tập trước hạn và xem lịch sử trạng thái,
  phân công.
- **Intern** tự đăng ký đợt thực tập, học theo lộ trình của vị trí, xem trước tài
  liệu trong trang, cập nhật tiến độ và làm mỗi bài kiểm tra một lần. Intern có
  thể nộp, sửa, xóa bài nộp khi công việc và kỳ thực tập còn mở, bình luận, xem
  kết quả đã chấm, đánh giá đã công bố và thông báo cá nhân.

Dashboard của Intern chỉ thống kê công việc từ kỳ thực tập còn mở theo ngày tại Việt Nam.
Intern vẫn xem được công việc của kỳ đã đóng trong **Task của tôi**. Mentor ghi nhận kết
luận **Đạt** hoặc **Chưa đạt** trong đánh giá cuối kỳ.

### Xuất Excel và nhắc hạn nộp

- Nút **Xuất Excel** tải tệp `.xlsx` trực tiếp từ trình duyệt ở các danh sách hỗ
  trợ. Admin có thể xuất người dùng, đợt và thành viên thực tập, tài liệu, lộ
  trình và yêu cầu. Mentor có thể xuất danh sách Intern phụ trách, công việc, bài
  nộp và kết quả bài kiểm tra. Intern có thể xuất công việc, đơn đăng ký, nội dung học,
  bài kiểm tra, đánh giá và thông báo cá nhân. Danh sách người dùng và tài liệu lấy
  dữ liệu qua tất cả các trang theo bộ lọc hiện tại.
- Khi bật lịch nhắc, Intern đang thực tập hoặc được gia hạn sẽ nhận thông báo
  trong ứng dụng vào 08:00 giờ Việt Nam nếu có công việc quá hạn chưa nộp. Công
  việc nhóm dùng bài nộp chung, còn công việc độc lập xét bài nộp của từng Intern.
  Mỗi Intern nhận tối đa một lời nhắc cho mỗi công việc trong ngày.

## Kiến trúc

```mermaid
flowchart LR
    UI[Angular 22 + NG-ZORRO] -->|REST /api/v1| API[FastAPI + SQLAlchemy]
    API --> DB[(PostgreSQL)]
    API --> AI[OpenAI-compatible AI Gateway]
    API --> MAIL[Gmail SMTP]
    API --> BLOB[Vercel Blob]
    CRON[Vercel Cron] -->|Nhắc hạn nộp| API
```

- Angular dùng proxy `/api` và `/uploads` tới FastAPI khi phát triển local.
- FastAPI thực thi xác thực, RBAC, nghiệp vụ và cung cấp OpenAPI.
- PostgreSQL được quản lý schema bằng Alembic.
- Ảnh đại diện và tài liệu đào tạo tải lên Vercel được lưu trong Blob store
  công khai. Khi chạy local với cấu hình mặc định, ứng dụng lưu chúng trong
  `backend/uploads/`. Tệp đính kèm công việc dùng filesystem và chỉ tồn tại tạm
  thời khi lưu trong `/tmp` của Vercel.

## Công nghệ

| Lớp                   | Công nghệ                                                                         |
| --------------------- | --------------------------------------------------------------------------------- |
| Frontend              | Angular 22.1, TypeScript 6, RxJS 7, NG-ZORRO 22.1, docx-preview, write-excel-file |
| Backend               | Python 3.13+, FastAPI 0.141+, Uvicorn                                             |
| Data                  | SQLAlchemy 2, Pydantic 2, PostgreSQL 16+, psycopg 3, Alembic                      |
| AI & tích hợp         | OpenAI-compatible API, Vercel AI Gateway, Gmail SMTP, Vercel Blob                 |
| Kiểm thử              | Pytest, Angular Test Runner, Vitest, jsdom                                        |
| Chất lượng mã         | Ruff, ESLint, Prettier                                                            |
| Cài đặt và triển khai | uv, npm 11, Vercel Functions, Vercel Cron, GitHub Actions                         |

## Cấu trúc repository

- [`frontend/`](frontend/) chứa giao diện Angular và cấu hình proxy local.
- [`backend/`](backend/) chứa API, nghiệp vụ, models, migration, seed và bộ kiểm thử.
- [`api/`](api/) chứa entry point FastAPI cho Vercel.
- [`shared/`](shared/) chứa hợp đồng API và dữ liệu mẫu. [`docs/`](docs/) chứa tài liệu dự án.

## Khởi chạy local

### Yêu cầu

- Node.js 24 LTS và npm 11.
- Python 3.13+ và [uv](https://docs.astral.sh/uv/).
- PostgreSQL 16+.

Mở từng khối lệnh dưới đây từ thư mục gốc sau khi clone, trừ khi có ghi chú riêng.

### 1. Tạo cơ sở dữ liệu và cấu hình

Khởi động PostgreSQL và tạo database rỗng `itms`, ví dụ chạy lệnh sau nếu đã có
công cụ PostgreSQL trên `PATH` và role `postgres` có quyền tạo database.

```bash
createdb -h localhost -U postgres itms
```

```powershell
Copy-Item environment.local.example environment.local
```

Trên macOS/Linux, dùng `cp environment.local.example environment.local`. Điền
`ITMS_DATABASE_URL` theo database vừa tạo và thay giá trị mẫu của
`ITMS_JWT_SECRET` bằng chuỗi ngẫu nhiên dài. Backend và Alembic tự đọc
`environment.local`. Biến đã có trong môi trường được ưu tiên hơn giá trị trong
tệp.

| Nhóm            | Biến                                                               | Mức độ                                                                                           |
| --------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| Database        | `ITMS_DATABASE_URL` hoặc `DATABASE_URL`                            | Dùng URL dạng `postgresql+psycopg://` cho cả ứng dụng và Alembic                                 |
| Xác thực        | `ITMS_JWT_SECRET`                                                  | Đặt riêng cho từng môi trường                                                                    |
| Web             | `ITMS_ENVIRONMENT`, `ITMS_CORS_ORIGINS`                            | Local dùng `development` và `http://localhost:4200`                                              |
| Trợ lý AI       | `ITMS_AI_MODEL`, `ITMS_AI_API_KEY` hoặc `AI_GATEWAY_API_KEY`       | Đặt model và thông tin xác thực khi bật AI. Có thể đổi endpoint mặc định bằng `ITMS_AI_BASE_URL` |
| Email OTP       | `ITMS_SMTP_USERNAME`, `ITMS_SMTP_PASSWORD`, `ITMS_SMTP_FROM_EMAIL` | Cần khi gửi OTP                                                                                  |
| Blob production | `BLOB_READ_WRITE_TOKEN` hoặc cấu hình Blob qua OIDC                | Cần để tải ảnh đại diện và tài liệu lên Vercel Blob                                              |
| Nhắc hạn nộp    | `CRON_SECRET`                                                      | Xác thực yêu cầu của Vercel Cron                                                                 |

Xem đầy đủ giá trị mẫu trong [`environment.local.example`](environment.local.example).
Không commit `environment.local`, `.env*`, token, mật khẩu hoặc URL database thật.

### 2. Cài các gói phụ thuộc

```bash
cd backend
uv sync --locked

cd ../frontend
npm ci
```

### 3. Chạy migration và tạo dữ liệu mẫu

```bash
cd backend
uv run alembic upgrade head
uv run python scripts/seed_system_data.py
```

Lệnh seed là tùy chọn, có thể chạy lặp lại và chỉ hoạt động với
`ITMS_ENVIRONMENT=development`.

### 4. Chạy ứng dụng

Trong terminal thứ nhất, chạy backend.

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

Trong terminal thứ hai, chạy frontend.

```bash
cd frontend
npm start
```

| Dịch vụ         | Địa chỉ                                  |
| --------------- | ---------------------------------------- |
| Web client      | <http://localhost:4200>                  |
| API health      | <http://localhost:8000/api/v1/health>    |
| Database health | <http://localhost:8000/api/v1/health/db> |
| Swagger UI      | <http://localhost:8000/docs>             |

### Tài khoản demo

> Các tài khoản dưới đây chỉ dành cho dữ liệu seed ở môi trường development.

| Vai trò | Email               | Mật khẩu       |
| ------- | ------------------- | -------------- |
| Admin   | `admin@itms.local`  | `Admin@12345`  |
| Mentor  | `mentor@itms.local` | `Mentor@12345` |
| Intern  | `intern@itms.local` | `Intern@12345` |

## API và bảo mật

Tất cả endpoint nghiệp vụ dùng tiền tố `/api/v1`.

| Nhóm          | Endpoint chính                         | Phạm vi                                   |
| ------------- | -------------------------------------- | ----------------------------------------- |
| System        | `/health`, `/health/db`                | Kiểm tra dịch vụ và database              |
| Auth          | `/auth/*`, `/me`                       | Đăng nhập, refresh, đăng xuất, mật khẩu   |
| Profile       | `/profile`, `/profile/avatar`          | Hồ sơ và ảnh đại diện                     |
| Dashboard     | `/dashboard`                           | Số liệu theo vai trò                      |
| Users         | `/users`                               | Tài khoản, vai trò, trạng thái            |
| Documents     | `/documents`                           | Thư viện tài liệu, tải lên, thay tệp      |
| Internships   | `/internships`, `/internship-members`  | Đợt, thành viên, phân công và yêu cầu     |
| Mentor        | `/mentor/*`                            | Intern phụ trách, đề xuất và lịch sử      |
| Training      | `/training/*`                          | Roadmap, phase, nội dung, quiz, câu hỏi   |
| Learning      | `/learning/*`                          | Học nội dung, tiến độ và làm quiz         |
| Tasks         | `/tasks/*`                             | Task, bài nộp, review, bình luận, tệp     |
| Evaluations   | `/evaluation-criteria`, `/evaluations` | Tiêu chí và đánh giá                      |
| Notifications | `/notifications/*`                     | Gửi, nhận và đánh dấu đã đọc              |
| Assistant     | `/assistant/*`                         | Chat và lịch sử hội thoại AI              |
| Cron          | `/cron/overdue-task-reminders`         | Nhắc hạn nộp, xác thực bằng `CRON_SECRET` |

- Access token là JWT ngắn hạn và chỉ lưu trong bộ nhớ của Angular.
- Refresh token được xoay sau mỗi lần refresh. Database lưu hash SHA-256, còn
  trình duyệt nhận cookie `HttpOnly`, `SameSite=Lax` và `Secure` trên production.
- Đổi/đặt lại mật khẩu thu hồi toàn bộ phiên. Logout thu hồi phiên hiện tại.
- Backend kiểm tra vai trò, trạng thái tài khoản và phạm vi dữ liệu. Production
  dùng JWT để xác thực. Header `X-User-Id` chỉ dùng trong `development` và `test`.

## Kiểm tra chất lượng

Trong `backend`, chạy Ruff và Pytest.

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Trong `frontend`, chạy kiểm thử và build Angular.

```bash
npm test
npm run lint
npm run format:check
npm run build
```

GitHub Actions chạy khi mở pull request vào hoặc push lên `develop` và `main`.
Job backend chạy Ruff, Alembic và Pytest với PostgreSQL 16. Job frontend chạy
lint, kiểm tra format và build. Chạy `npm test` trong môi trường local.

## Triển khai

Dự án triển khai Angular và FastAPI trong cùng một Vercel project. Vercel build
frontend theo `vercel.json` và chuyển `/api/*` đến Python Function. Đăng nhập và
liên kết Vercel CLI với project `itms` từ thư mục gốc. [Cấu hình Vercel](vercel.json)

```bash
npm i -g vercel
vercel login
vercel link --yes --project itms
```

Trong môi trường Production trên Vercel, cấu hình URL PostgreSQL, đặt
`ITMS_ENVIRONMENT=production`, tạo `ITMS_JWT_SECRET` riêng và điền origin hợp lệ
vào `ITMS_CORS_ORIGINS`. Liên kết Blob store công khai với project để lưu ảnh
đại diện và tài liệu. Cấu hình AI và SMTP khi dùng chatbot hoặc email OTP.

Đặt `CRON_SECRET` bằng một chuỗi ngẫu nhiên để Vercel xác thực yêu cầu đến
`GET /api/v1/cron/overdue-task-reminders` vào 08:00 mỗi ngày theo giờ Việt Nam
(`01:00 UTC`).

Chạy migration production riêng từ thư mục `backend` với URL `postgresql+psycopg://`
của database đích. Review migration và sao lưu trước thay đổi có thể làm mất dữ liệu.

```bash
uv run alembic current
uv run alembic heads
uv run alembic upgrade head
uv run alembic current
```

Sau khi áp dụng migration, chạy `vercel --prod` từ thư mục gốc nếu triển khai
qua CLI. Kiểm tra `/api/v1/health` và `/api/v1/health/db` trên deployment.

## Tài liệu

- [Software Requirements Specification](docs/requirements/ITMS-SRS.md)
- [Quy ước API và kiểm soát quyền](docs/s0-01-api-access-control.md)
- [Tài liệu 9 tool của chatbot](docs/chatbot-tools.md)
- [Giao task cho nhiều Intern (GROUP / INDIVIDUAL)](docs/task-assignment-modes.md)
- [Mô hình cơ sở dữ liệu](docs/database/erd.md) và [sơ đồ PDF](docs/database/diagram.pdf)
- [Quy ước đóng góp](CONTRIBUTING.md)

## Đóng góp

Tạo nhánh từ `develop` cho thay đổi thông thường. Chạy các kiểm tra liên quan,
commit theo Conventional Commits và mở pull request vào `develop`. Chờ CI đạt
và review migration nếu có. Xem thêm tại [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Phạm vi sử dụng

Dự án phục vụ mục đích học tập và quản lý nội bộ. Repository hiện chưa công bố giấy
phép nguồn mở; vui lòng liên hệ chủ sở hữu trước khi tái sử dụng hoặc phân phối.
