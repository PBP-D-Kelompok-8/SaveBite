# Food Rescue Planner

## Deskripsi

Food Rescue Planner merupakan modul pada aplikasi SaveBite yang membantu pengguna merencanakan penyelamatan bahan makanan agar tidak terbuang sia-sia. Pengguna dapat membuat rencana berdasarkan bahan makanan, jumlah, target tanggal, dan metode aksi yang akan dilakukan.

Setiap rencana memiliki status progres yang dapat diperbarui sesuai hasil pelaksanaannya. Modul ini juga terintegrasi dengan Jurnal Jejak Makanan untuk mencatat hasil akhir penyelamatan bahan makanan.

## Fitur

- **Create:** Membuat rencana penyelamatan bahan makanan.
- **Read:** Melihat daftar rencana milik pengguna yang sedang login.
- **Update:** Mengubah detail rencana dan status progres.
- **Delete:** Menghapus rencana penyelamatan bahan makanan.
- **Integrasi Jurnal:** Menyinkronkan rencana berstatus `success` atau `failed` dengan Jurnal Jejak Makanan.

## Model

Modul ini menggunakan model `FoodRescuePlan` dengan atribut:

| Atribut | Tipe | Keterangan |
|---|---|---|
| `user` | ForeignKey | Pengguna pemilik rencana |
| `nama_bahan` | CharField | Nama bahan makanan |
| `jumlah` | PositiveIntegerField | Jumlah bahan makanan |
| `satuan` | CharField | Satuan bahan makanan |
| `target_date` | DateField | Target tanggal penyelamatan |
| `metode_aksi` | CharField | Metode penyelamatan |
| `status` | CharField | Status progres rencana |
| `notes` | TextField | Catatan tambahan |
| `created_at` | DateTimeField | Waktu pembuatan rencana |
| `completed_at` | DateTimeField | Waktu penyelesaian rencana |

### Pilihan Nilai

**Satuan:**
- `kg`
- `gr`
- `pcs`
- `porsi`
- `liter`

**Metode aksi:**
- `cook` — Memasak bahan makanan.
- `preserve` — Mengawetkan bahan makanan.
- `share` — Membagikan bahan makanan.

**Status:**
- `ongoing` — Rencana masih berlangsung.
- `success` — Bahan makanan berhasil diselamatkan.
- `failed` — Rencana penyelamatan tidak berhasil.

## Web Routes

Modul menyediakan halaman berbasis Django Views dengan URL berikut:

| Method | URL | Fungsi |
|---|---|---|
| GET | `/food-rescue-planner/` | Menampilkan daftar rencana |
| POST | `/food-rescue-planner/create/` | Membuat rencana baru |
| GET, POST | `/food-rescue-planner/<plan_id>/edit/` | Menampilkan dan memperbarui rencana |
| POST | `/food-rescue-planner/<plan_id>/delete/` | Menghapus rencana |

Pengguna harus login untuk membuat, mengubah, dan menghapus rencana. Pengguna hanya dapat mengelola rencana miliknya sendiri.

## REST API

Modul menyediakan REST API menggunakan Django REST Framework.

Base path: `/api/v1/`

### Daftar Endpoint

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/v1/rescue-plans/` | Mengambil daftar rencana milik pengguna |
| POST | `/api/v1/rescue-plans/` | Membuat rencana baru |
| GET | `/api/v1/rescue-plans/<plan_id>/` | Mengambil detail rencana |
| PATCH | `/api/v1/rescue-plans/<plan_id>/` | Memperbarui rencana |
| DELETE | `/api/v1/rescue-plans/<plan_id>/` | Menghapus rencana |

### Autentikasi dan Hak Akses

- API menggunakan `SessionAuthentication` dan `SignedTokenAuthentication`.
- Semua endpoint API memerlukan autentikasi (`IsAuthenticated`).
- Pengguna hanya dapat melihat, mengubah, dan menghapus rencana miliknya sendiri.
- Request menggunakan format JSON.
- Endpoint DELETE tidak menerima request body.

## Integrasi dengan Jurnal Jejak Makanan

Food Rescue Planner terintegrasi dengan modul Jurnal Jejak Makanan melalui fungsi sinkronisasi pada `jurnal/services.py`.

Perilaku integrasinya adalah:

| Status Rescue Plan | Hasil pada Jurnal |
|---|---|
| `ongoing` | Tidak memiliki FoodLog terkait |
| `success` | Membuat atau memperbarui FoodLog dengan status `terselamatkan` |
| `failed` | Membuat atau memperbarui FoodLog dengan status `terbuang` |

FoodLog yang berasal dari Rescue Plan memiliki relasi melalui `rescue_plan_id`.

Ketika Rescue Plan dihapus, FoodLog yang terhubung juga dihapus agar tidak meninggalkan catatan yang tidak lagi memiliki rencana terkait.

## Struktur File

```text
food_rescue_planner/
├── migrations/
├── templates/
│   └── food_rescue_planner/
│       ├── index.html
│       └── edit.html
├── admin.py
├── api_serializers.py
├── api_urls.py
├── api_views.py
├── apps.py
├── models.py
├── tests.py
├── urls.py
└── views.py
```

## Menjalankan Modul

Jalankan perintah berikut dari root repository SaveBite setelah dependensi proyek terpasang:

```bash
python manage.py migrate
python manage.py runserver
```

Akses halaman modul melalui:

`http://127.0.0.1:8000/food-rescue-planner/`

## Testing

Untuk menjalankan pengujian modul Food Rescue Planner:

```bash
python manage.py test food_rescue_planner
```

Pengujian mencakup fitur CRUD, validasi data, hak akses pengguna, REST API, dan integrasi dengan Jurnal Jejak Makanan.