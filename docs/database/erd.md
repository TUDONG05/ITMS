# ERD cơ sở dữ liệu ITMS

Schema PostgreSQL sau khi áp dụng migration `0021_vietnamese_table_names`. Tên bảng và cột khớp với schema ở revision này.

Các ký hiệu `PK`, `FK` và `UK` lần lượt chỉ khóa chính, khóa ngoại và khóa duy nhất trên một cột. Các khóa ngoại ghép xuất hiện trên cùng một đường nối. Các đường nối dùng ký pháp chân quạ.

```mermaid
erDiagram
    direction LR
    bai_kiem_tra {
        uuid id PK
        uuid giai_doan_id FK
        varchar tieu_de
        text mo_ta "NULL"
        integer thoi_luong_phut
        numeric diem_dat
        integer so_lan_lam_toi_da
        varchar status
        timestamp created_at
        timestamp updated_at
    }
    bai_nop_cong_viec {
        uuid id PK
        uuid cong_viec_id FK
        text noi_dung "NULL"
        text file_url "NULL"
        varchar status
        text nhan_xet "NULL"
        uuid nguoi_duyet_id FK "NULL"
        timestamp submitted_at
        timestamp reviewed_at "NULL"
        uuid thanh_vien_id FK "NULL"
    }
    binh_luan_cong_viec {
        uuid id PK
        uuid cong_viec_id FK
        uuid nguoi_dung_id FK
        text noi_dung
        timestamp created_at
    }
    cau_hoi {
        uuid id PK
        uuid bai_kiem_tra_id FK
        text noi_dung
        varchar loai
        jsonb lua_chon "NULL"
        jsonb dap_an_dung
        numeric diem
        integer thu_tu "NULL"
        timestamp created_at
    }
    cong_viec {
        uuid id PK
        uuid nguoi_tao_id FK
        varchar tieu_de
        text mo_ta "NULL"
        timestamp deadline "NULL"
        varchar uu_tien "NULL"
        varchar status
        timestamp created_at
        timestamp updated_at
        text url_tep "NULL"
        varchar assignment_mode
    }
    danh_gia {
        uuid id PK
        uuid thanh_vien_id FK
        uuid nguoi_huong_dan_id FK
        varchar loai_danh_gia
        jsonb diem_tieu_chi
        numeric tong_diem "NULL"
        text nhan_xet "NULL"
        varchar status
        timestamp published_at "NULL"
        timestamp created_at
        timestamp updated_at
        date tuan_bat_dau "NULL"
        date tuan_ket_thuc "NULL"
        varchar ket_luan "NULL"
        text ly_do_ket_luan "NULL"
    }
    tai_lieu {
        uuid id PK
        varchar tieu_de
        text mo_ta "NULL"
        text duong_dan UK
        varchar dinh_dang
        jsonb vi_tri_ap_dung
        varchar ten_tep_goc "NULL"
        bigint kich_thuoc_byte "NULL"
        uuid created_by FK "NULL"
        timestamp created_at
        timestamp updated_at
    }
    don_dang_ky_thuc_tap {
        uuid id PK
        uuid dot_thuc_tap_id FK
        uuid thuc_tap_sinh_id FK
        varchar trang_thai
        text ly_do "NULL"
        uuid nguoi_duyet_id FK "NULL"
        text ghi_chu_duyet "NULL"
        timestamp ngay_tao
        timestamp ngay_duyet "NULL"
        varchar position "NULL"
    }
    dot_thuc_tap {
        uuid id PK
        varchar ten UK
        text mo_ta "NULL"
        date ngay_bat_dau
        date ngay_ket_thuc
        varchar status
        uuid nguoi_tao_id FK "NULL"
        timestamp created_at
        timestamp updated_at
        uuid lo_trinh_id FK "NULL"
    }
    giai_doan {
        uuid id PK
        uuid lo_trinh_id FK
        varchar ten
        text mo_ta "NULL"
        integer thu_tu
        timestamp created_at
        timestamp updated_at
    }
    hoi_thoai_ai {
        uuid id PK
        uuid nguoi_dung_id FK
        varchar tieu_de "NULL"
        timestamp created_at
        timestamp updated_at
    }
    lo_trinh_thuc_tap {
        uuid dot_thuc_tap_id PK,FK
        varchar vi_tri PK,FK
        uuid lo_trinh_id FK
    }
    lan_lam_bai {
        uuid id PK
        uuid bai_kiem_tra_id FK
        uuid thanh_vien_id FK
        integer lan_lam
        jsonb cau_tra_loi "NULL"
        numeric diem "NULL"
        boolean dat "NULL"
        timestamp started_at
        timestamp submitted_at "NULL"
        varchar trang_thai_cham
        jsonb diem_chi_tiet "NULL"
    }
    tai_lieu_noi_dung_dao_tao {
        uuid noi_dung_id PK,FK
        uuid tai_lieu_id PK,FK
    }
    lo_trinh_dao_tao {
        uuid id PK
        varchar ten UK
        text mo_ta "NULL"
        varchar status
        uuid nguoi_tao_id FK "NULL"
        timestamp created_at
        timestamp updated_at
        varchar position "NULL"
    }
    luot_doc_thong_bao {
        uuid thong_bao_id PK,FK
        uuid nguoi_dung_id PK,FK
        timestamp read_at
    }
    nguoi_dung {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar ho_ten
        varchar so_dien_thoai "NULL"
        text avatar_url "NULL"
        varchar vai_tro
        varchar status
        integer token_version
        varchar password_reset_token_hash "NULL"
        timestamp password_reset_expires_at "NULL"
        timestamp password_changed_at "NULL"
        timestamp created_at
        timestamp updated_at
    }
    noi_dung_dao_tao {
        uuid id PK
        uuid giai_doan_id FK
        varchar tieu_de
        text mo_ta "NULL"
        varchar loai
        text noi_dung "NULL"
        text resource_url "NULL"
        integer thu_tu
        timestamp created_at
        timestamp updated_at
    }
    phan_cong_cong_viec {
        uuid cong_viec_id PK,FK
        uuid thanh_vien_id PK,FK
        varchar status
    }
    phien_dang_nhap {
        uuid id PK
        uuid user_id FK
        varchar refresh_token_hash
        boolean remember_me
        timestamp expires_at
        timestamp last_used_at
        timestamp revoked_at "NULL"
        timestamp created_at
    }
    thanh_vien_thuc_tap {
        uuid id PK
        uuid dot_thuc_tap_id FK
        uuid thuc_tap_sinh_id FK,UK
        uuid nguoi_huong_dan_id FK "NULL"
        uuid lo_trinh_id FK "NULL"
        date ngay_bat_dau "NULL"
        date ngay_ket_thuc "NULL"
        varchar status
        timestamp created_at
        timestamp updated_at
        varchar position "NULL"
    }
    thong_bao {
        uuid id PK
        varchar tieu_de
        text noi_dung
        varchar doi_tuong_nhan
        jsonb du_lieu_nguoi_nhan "NULL"
        uuid nguoi_tao_id FK
        timestamp created_at
    }
    tien_do_hoc_tap {
        uuid id PK
        uuid thanh_vien_id FK
        uuid noi_dung_id FK
        varchar status
        numeric phan_tram_tien_do
        timestamp completed_at "NULL"
        timestamp updated_at
    }
    tieu_chi_danh_gia {
        uuid id PK
        varchar ten UK
        text mo_ta "NULL"
        numeric diem_toi_da
        numeric trong_so
        varchar status
        timestamp created_at
        timestamp updated_at
    }
    tin_nhan_ai {
        uuid id PK
        uuid hoi_thoai_id FK
        varchar role
        text noi_dung
        jsonb trich_dan "NULL"
        timestamp created_at
    }
    yeu_cau_thuc_tap {
        uuid id PK
        uuid thanh_vien_id FK
        uuid nguoi_yeu_cau_id FK
        varchar loai
        text ly_do
        date ngay_ket_thuc_de_xuat "NULL"
        varchar status
        uuid nguoi_duyet_id FK "NULL"
        text ghi_chu_duyet "NULL"
        timestamp created_at
        timestamp reviewed_at "NULL"
    }
    bai_kiem_tra ||..o{ cau_hoi : "bai_kiem_tra_id"
    bai_kiem_tra ||..o{ lan_lam_bai : "bai_kiem_tra_id"
    cong_viec ||--o{ phan_cong_cong_viec : "cong_viec_id"
    cong_viec ||..o{ bai_nop_cong_viec : "cong_viec_id"
    cong_viec ||..o{ binh_luan_cong_viec : "cong_viec_id"
    tai_lieu ||--o{ tai_lieu_noi_dung_dao_tao : "tai_lieu_id"
    dot_thuc_tap ||--o{ lo_trinh_thuc_tap : "dot_thuc_tap_id"
    dot_thuc_tap ||..o{ don_dang_ky_thuc_tap : "dot_thuc_tap_id"
    dot_thuc_tap ||..o{ thanh_vien_thuc_tap : "dot_thuc_tap_id"
    giai_doan ||..o{ bai_kiem_tra : "giai_doan_id"
    giai_doan ||..o{ noi_dung_dao_tao : "giai_doan_id"
    hoi_thoai_ai ||..o{ tin_nhan_ai : "hoi_thoai_id"
    lo_trinh_dao_tao |o..o{ dot_thuc_tap : "lo_trinh_id"
    lo_trinh_dao_tao |o..o{ thanh_vien_thuc_tap : "lo_trinh_id"
    lo_trinh_dao_tao ||..o{ giai_doan : "lo_trinh_id"
    lo_trinh_dao_tao ||..o{ lo_trinh_thuc_tap : "lo_trinh_id, vi_tri"
    nguoi_dung |o..o{ bai_nop_cong_viec : "nguoi_duyet_id"
    nguoi_dung |o..o{ tai_lieu : "created_by"
    nguoi_dung |o..o{ don_dang_ky_thuc_tap : "nguoi_duyet_id"
    nguoi_dung |o..o{ dot_thuc_tap : "nguoi_tao_id"
    nguoi_dung |o..o{ lo_trinh_dao_tao : "nguoi_tao_id"
    nguoi_dung |o..o{ thanh_vien_thuc_tap : "nguoi_huong_dan_id"
    nguoi_dung |o..o{ yeu_cau_thuc_tap : "nguoi_duyet_id"
    nguoi_dung ||--o{ luot_doc_thong_bao : "nguoi_dung_id"
    nguoi_dung ||..o{ binh_luan_cong_viec : "nguoi_dung_id"
    nguoi_dung ||..o{ cong_viec : "nguoi_tao_id"
    nguoi_dung ||..o{ danh_gia : "nguoi_huong_dan_id"
    nguoi_dung ||..o{ don_dang_ky_thuc_tap : "thuc_tap_sinh_id"
    nguoi_dung ||..o{ hoi_thoai_ai : "nguoi_dung_id"
    nguoi_dung ||..o{ phien_dang_nhap : "user_id"
    nguoi_dung ||..o{ thong_bao : "nguoi_tao_id"
    nguoi_dung ||..o{ yeu_cau_thuc_tap : "nguoi_yeu_cau_id"
    nguoi_dung ||..o| thanh_vien_thuc_tap : "thuc_tap_sinh_id"
    noi_dung_dao_tao ||--o{ tai_lieu_noi_dung_dao_tao : "noi_dung_id"
    noi_dung_dao_tao ||..o{ tien_do_hoc_tap : "noi_dung_id"
    thanh_vien_thuc_tap |o..o{ bai_nop_cong_viec : "thanh_vien_id"
    thanh_vien_thuc_tap ||--o{ phan_cong_cong_viec : "thanh_vien_id"
    thanh_vien_thuc_tap ||..o{ danh_gia : "thanh_vien_id"
    thanh_vien_thuc_tap ||..o{ lan_lam_bai : "thanh_vien_id"
    thanh_vien_thuc_tap ||..o{ tien_do_hoc_tap : "thanh_vien_id"
    thanh_vien_thuc_tap ||..o{ yeu_cau_thuc_tap : "thanh_vien_id"
    thong_bao ||--o{ luot_doc_thong_bao : "thong_bao_id"
```

## Ràng buộc UNIQUE nhiều cột

- `don_dang_ky_thuc_tap` (`dot_thuc_tap_id`, `thuc_tap_sinh_id`)
- `giai_doan` (`lo_trinh_id`, `thu_tu`)
- `lo_trinh_thuc_tap` (`dot_thuc_tap_id`, `lo_trinh_id`)
- `lan_lam_bai` (`bai_kiem_tra_id`, `lan_lam`, `thanh_vien_id`)
- `lo_trinh_dao_tao` (`id`, `position`)
- `noi_dung_dao_tao` (`giai_doan_id`, `thu_tu`)
- `thanh_vien_thuc_tap` (`dot_thuc_tap_id`, `thuc_tap_sinh_id`)
- `tien_do_hoc_tap` (`noi_dung_id`, `thanh_vien_id`)

## Chấm bài kiểm tra

- `lan_lam_bai.trang_thai_cham` nhận `AUTO_GRADED`, `PENDING_GRADING` hoặc `GRADED`. Giá trị mặc định là `AUTO_GRADED`.
- `lan_lam_bai.diem_chi_tiet` là JSONB lưu điểm theo câu hỏi.
