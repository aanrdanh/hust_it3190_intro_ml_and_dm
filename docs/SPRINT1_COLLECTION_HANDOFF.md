# Bàn giao Thu thập HTML Thô Sprint 1 (Top-5 Giải đấu Châu Âu)

> **Mục tiêu:** Chia đều việc lưu các trang HTML thô còn lại từ Transfermarkt cho 4 giải (`ES1`, `L1`, `IT1`, `FR1`) để gộp với `GB1` (đã xong 100%) thành bộ dữ liệu `data/raw/raw_players.csv` (~2.500–2.700 cầu thủ).

---

## 1. Tiến độ Hiện tại (12/12/2026)
- **Đã hoàn thành 100%:**
  - Bảng xếp hạng 2026/27 của cả **5/5 giải Top-5** (`GB1`, `ES1`, `L1`, `IT1`, `FR1` — tổng **96 CLB**).
  - Toàn bộ **20/20 CLB Premier League (`GB1`)** (`60/60` trang HTML, đã chạy kiểm tra parse thực tế ra **548 cầu thủ**, `0` lỗi).
- **Còn lại 4 gói độc lập (chia mỗi người 1–2 giải):**

| Gói | Mã giải | Giải đấu | Số CLB | Số trang HTML cần lưu | Thời gian ước tính |
|---|---|---|---:|---:|---:|
| **Gói 1** | `ES1` | LaLiga (Tây Ban Nha) | 20 | **60** | ~15 phút |
| **Gói 2** | `L1` | Bundesliga (Đức) | 18 | **54** | ~12 phút |
| **Gói 3** | `IT1` | Serie A (Ý) | 20 | **60** | ~15 phút |
| **Gói 4** | `FR1` | Ligue 1 (Pháp) | 18 | **54** | ~12 phút |

---

## 2. Hướng dẫn Lưu HTML Nhanh (4 Bước — Không cần đổi tên tệp)

Trước tiên, đảm bảo bạn đã kéo nhánh mới nhất và cài `.venv` theo [`docs/HANDOFF_GUIDE.md`](HANDOFF_GUIDE.md).

### Bước 1 — Tạo 3 thư mục con chứa HTML thô
Tạo sẵn 3 thư mục con bên trong `data/raw/tm_html/` (bạn có thể chạy 1 lệnh PowerShell):
```powershell
mkdir data\raw\tm_html\squad, data\raw\tm_html\perf_2526, data\raw\tm_html\perf_2627 -Force
```
> *Tại sao chia 3 thư mục?* Khi lưu bằng Chrome, trang `2025/26` và `2026/27` có tiêu đề giống nhau. Chia thư mục riêng giúp bạn bấm `Ctrl+S` → `Enter` liên tục mà **không bị hỏi ghi đè và không cần gõ đổi tên tệp**.

### Bước 2 — Mở link và lưu `Webpage, HTML Only`
1. Mở từng **3–5 tab một** trong Chrome (tránh mở 20 tab cùng lúc dễ dính CAPTCHA).
2. Chờ trang tải xong bảng cầu thủ, bấm **`Ctrl+S`** → mục **Save as type** chọn **`Webpage, HTML Only`** → lưu vào đúng thư mục (`squad/`, `perf_2526/`, hoặc `perf_2627/`) → bấm **`Enter`**.
3. **Tuyệt đối giữ nguyên `/plus/1` ở cuối URL** (đây là chế độ xem chi tiết chứa đủ ngày sinh, chiều cao, chân thuận, hạn hợp đồng và số phút thi đấu).

### Bước 3 — Tự kiểm tra tự động sau khi lưu xong gói của bạn
Chạy đúng 1 lệnh sau tại thư mục gốc repo để bộ lập chỉ mục xác nhận mọi tệp đều sạch (`unknown: 0`, `warnings: 0`):
```powershell
.\.venv\Scripts\python.exe -c "from src.scraper import TransfermarktScraper; m = TransfermarktScraper().index_html_archive(save_manifest=False); print(m['total_indexed'], 'indexed | unknown:', m['unknown_count'], '| warnings:', m['warning_count'])"
```
- Nếu `warnings > 0` hoặc thiếu trang nào, gửi lại kết quả dòng thông báo để kiểm tra ngay.

### Bước 4 — Nén `.zip` gửi lại (KHÔNG push HTML thô lên Git)
- Thư mục `data/raw/tm_html/` đã bị chặn trong `.gitignore` (tránh làm phình repo ~90 MB).
- Sau khi kiểm tra bước 3 sạch, nén 3 thư mục `squad/`, `perf_2526/`, `perf_2627/` của giải bạn phụ trách thành một tệp nén (ví dụ `ES1_tm_html.zip`, `L1_tm_html.zip`, `IT1_tm_html.zip`, `FR1_tm_html.zip`) và gửi lên Google Drive / nhóm chat để tổng hợp chạy pipeline xuất `data/raw/raw_players.csv`.

---

## 3. Danh sách URL Chính xác Theo Từng Gói

### Gói 1: `ES1` — LaLiga (20 CLB = 60 trang)

#### ES1 — Đội hình 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/squad/`
 1. **FC Barcelona**: <https://www.transfermarkt.com/fc-barcelona/kader/verein/131/saison_id/2026/plus/1>
 2. **Real Madrid**: <https://www.transfermarkt.com/real-madrid/kader/verein/418/saison_id/2026/plus/1>
 3. **Atlético de Madrid**: <https://www.transfermarkt.com/atletico-madrid/kader/verein/13/saison_id/2026/plus/1>
 4. **Real Betis Balompié**: <https://www.transfermarkt.com/real-betis-sevilla/kader/verein/150/saison_id/2026/plus/1>
 5. **Sevilla FC**: <https://www.transfermarkt.com/fc-sevilla/kader/verein/368/saison_id/2026/plus/1>
 6. **Athletic Bilbao**: <https://www.transfermarkt.com/athletic-bilbao/kader/verein/621/saison_id/2026/plus/1>
 7. **Real Sociedad**: <https://www.transfermarkt.com/real-sociedad-san-sebastian/kader/verein/681/saison_id/2026/plus/1>
 8. **Villarreal CF**: <https://www.transfermarkt.com/fc-villarreal/kader/verein/1050/saison_id/2026/plus/1>
 9. **Deportivo Alavés**: <https://www.transfermarkt.com/deportivo-alaves/kader/verein/1108/saison_id/2026/plus/1>
10. **Racing Santander**: <https://www.transfermarkt.com/racing-santander/kader/verein/630/saison_id/2026/plus/1>
11. **CA Osasuna**: <https://www.transfermarkt.com/ca-osasuna/kader/verein/331/saison_id/2026/plus/1>
12. **Deportivo A Coruña**: <https://www.transfermarkt.com/deportivo-la-coruna/kader/verein/897/saison_id/2026/plus/1>
13. **Rayo Vallecano**: <https://www.transfermarkt.com/rayo-vallecano/kader/verein/367/saison_id/2026/plus/1>
14. **RCD Espanyol Barcelona**: <https://www.transfermarkt.com/espanyol-barcelona/kader/verein/714/saison_id/2026/plus/1>
15. **Valencia CF**: <https://www.transfermarkt.com/fc-valencia/kader/verein/1049/saison_id/2026/plus/1>
16. **Celta de Vigo**: <https://www.transfermarkt.com/celta-vigo/kader/verein/940/saison_id/2026/plus/1>
17. **Getafe CF**: <https://www.transfermarkt.com/fc-getafe/kader/verein/3709/saison_id/2026/plus/1>
18. **Levante UD**: <https://www.transfermarkt.com/ud-levante/kader/verein/3368/saison_id/2026/plus/1>
19. **Elche CF**: <https://www.transfermarkt.com/fc-elche/kader/verein/1531/saison_id/2026/plus/1>
20. **Málaga CF**: <https://www.transfermarkt.com/fc-malaga/kader/verein/1084/saison_id/2026/plus/1>

#### ES1 — Hiệu suất 2025/26 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2526/`
 1. **FC Barcelona**: <https://www.transfermarkt.com/fc-barcelona/leistungsdaten/verein/131/reldata/%262025/plus/1>
 2. **Real Madrid**: <https://www.transfermarkt.com/real-madrid/leistungsdaten/verein/418/reldata/%262025/plus/1>
 3. **Atlético de Madrid**: <https://www.transfermarkt.com/atletico-madrid/leistungsdaten/verein/13/reldata/%262025/plus/1>
 4. **Real Betis Balompié**: <https://www.transfermarkt.com/real-betis-sevilla/leistungsdaten/verein/150/reldata/%262025/plus/1>
 5. **Sevilla FC**: <https://www.transfermarkt.com/fc-sevilla/leistungsdaten/verein/368/reldata/%262025/plus/1>
 6. **Athletic Bilbao**: <https://www.transfermarkt.com/athletic-bilbao/leistungsdaten/verein/621/reldata/%262025/plus/1>
 7. **Real Sociedad**: <https://www.transfermarkt.com/real-sociedad-san-sebastian/leistungsdaten/verein/681/reldata/%262025/plus/1>
 8. **Villarreal CF**: <https://www.transfermarkt.com/fc-villarreal/leistungsdaten/verein/1050/reldata/%262025/plus/1>
 9. **Deportivo Alavés**: <https://www.transfermarkt.com/deportivo-alaves/leistungsdaten/verein/1108/reldata/%262025/plus/1>
10. **Racing Santander**: <https://www.transfermarkt.com/racing-santander/leistungsdaten/verein/630/reldata/%262025/plus/1>
11. **CA Osasuna**: <https://www.transfermarkt.com/ca-osasuna/leistungsdaten/verein/331/reldata/%262025/plus/1>
12. **Deportivo A Coruña**: <https://www.transfermarkt.com/deportivo-la-coruna/leistungsdaten/verein/897/reldata/%262025/plus/1>
13. **Rayo Vallecano**: <https://www.transfermarkt.com/rayo-vallecano/leistungsdaten/verein/367/reldata/%262025/plus/1>
14. **RCD Espanyol Barcelona**: <https://www.transfermarkt.com/espanyol-barcelona/leistungsdaten/verein/714/reldata/%262025/plus/1>
15. **Valencia CF**: <https://www.transfermarkt.com/fc-valencia/leistungsdaten/verein/1049/reldata/%262025/plus/1>
16. **Celta de Vigo**: <https://www.transfermarkt.com/celta-vigo/leistungsdaten/verein/940/reldata/%262025/plus/1>
17. **Getafe CF**: <https://www.transfermarkt.com/fc-getafe/leistungsdaten/verein/3709/reldata/%262025/plus/1>
18. **Levante UD**: <https://www.transfermarkt.com/ud-levante/leistungsdaten/verein/3368/reldata/%262025/plus/1>
19. **Elche CF**: <https://www.transfermarkt.com/fc-elche/leistungsdaten/verein/1531/reldata/%262025/plus/1>
20. **Málaga CF**: <https://www.transfermarkt.com/fc-malaga/leistungsdaten/verein/1084/reldata/%262025/plus/1>

#### ES1 — Hiệu suất 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2627/`
 1. **FC Barcelona**: <https://www.transfermarkt.com/fc-barcelona/leistungsdaten/verein/131/reldata/%262026/plus/1>
 2. **Real Madrid**: <https://www.transfermarkt.com/real-madrid/leistungsdaten/verein/418/reldata/%262026/plus/1>
 3. **Atlético de Madrid**: <https://www.transfermarkt.com/atletico-madrid/leistungsdaten/verein/13/reldata/%262026/plus/1>
 4. **Real Betis Balompié**: <https://www.transfermarkt.com/real-betis-sevilla/leistungsdaten/verein/150/reldata/%262026/plus/1>
 5. **Sevilla FC**: <https://www.transfermarkt.com/fc-sevilla/leistungsdaten/verein/368/reldata/%262026/plus/1>
 6. **Athletic Bilbao**: <https://www.transfermarkt.com/athletic-bilbao/leistungsdaten/verein/621/reldata/%262026/plus/1>
 7. **Real Sociedad**: <https://www.transfermarkt.com/real-sociedad-san-sebastian/leistungsdaten/verein/681/reldata/%262026/plus/1>
 8. **Villarreal CF**: <https://www.transfermarkt.com/fc-villarreal/leistungsdaten/verein/1050/reldata/%262026/plus/1>
 9. **Deportivo Alavés**: <https://www.transfermarkt.com/deportivo-alaves/leistungsdaten/verein/1108/reldata/%262026/plus/1>
10. **Racing Santander**: <https://www.transfermarkt.com/racing-santander/leistungsdaten/verein/630/reldata/%262026/plus/1>
11. **CA Osasuna**: <https://www.transfermarkt.com/ca-osasuna/leistungsdaten/verein/331/reldata/%262026/plus/1>
12. **Deportivo A Coruña**: <https://www.transfermarkt.com/deportivo-la-coruna/leistungsdaten/verein/897/reldata/%262026/plus/1>
13. **Rayo Vallecano**: <https://www.transfermarkt.com/rayo-vallecano/leistungsdaten/verein/367/reldata/%262026/plus/1>
14. **RCD Espanyol Barcelona**: <https://www.transfermarkt.com/espanyol-barcelona/leistungsdaten/verein/714/reldata/%262026/plus/1>
15. **Valencia CF**: <https://www.transfermarkt.com/fc-valencia/leistungsdaten/verein/1049/reldata/%262026/plus/1>
16. **Celta de Vigo**: <https://www.transfermarkt.com/celta-vigo/leistungsdaten/verein/940/reldata/%262026/plus/1>
17. **Getafe CF**: <https://www.transfermarkt.com/fc-getafe/leistungsdaten/verein/3709/reldata/%262026/plus/1>
18. **Levante UD**: <https://www.transfermarkt.com/ud-levante/leistungsdaten/verein/3368/reldata/%262026/plus/1>
19. **Elche CF**: <https://www.transfermarkt.com/fc-elche/leistungsdaten/verein/1531/reldata/%262026/plus/1>
20. **Málaga CF**: <https://www.transfermarkt.com/fc-malaga/leistungsdaten/verein/1084/reldata/%262026/plus/1>

### Gói 2: `L1` — Bundesliga (18 CLB = 54 trang)

#### L1 — Đội hình 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/squad/`
 1. **Borussia Dortmund**: <https://www.transfermarkt.com/borussia-dortmund/kader/verein/16/saison_id/2026/plus/1>
 2. **FC Bayern Munich**: <https://www.transfermarkt.com/fc-bayern-munchen/kader/verein/27/saison_id/2026/plus/1>
 3. **Bayer 04 Leverkusen**: <https://www.transfermarkt.com/bayer-04-leverkusen/kader/verein/15/saison_id/2026/plus/1>
 4. **SC Freiburg**: <https://www.transfermarkt.com/sc-freiburg/kader/verein/60/saison_id/2026/plus/1>
 5. **RB Leipzig**: <https://www.transfermarkt.com/rasenballsport-leipzig/kader/verein/23826/saison_id/2026/plus/1>
 6. **SV Werder Bremen**: <https://www.transfermarkt.com/sv-werder-bremen/kader/verein/86/saison_id/2026/plus/1>
 7. **Eintracht Frankfurt**: <https://www.transfermarkt.com/eintracht-frankfurt/kader/verein/24/saison_id/2026/plus/1>
 8. **FC Augsburg**: <https://www.transfermarkt.com/fc-augsburg/kader/verein/167/saison_id/2026/plus/1>
 9. **1.FSV Mainz 05**: <https://www.transfermarkt.com/1-fsv-mainz-05/kader/verein/39/saison_id/2026/plus/1>
10. **SV 07 Elversberg**: <https://www.transfermarkt.com/sv-07-elversberg/kader/verein/64/saison_id/2026/plus/1>
11. **Hamburger SV**: <https://www.transfermarkt.com/hamburger-sv/kader/verein/41/saison_id/2026/plus/1>
12. **VfB Stuttgart**: <https://www.transfermarkt.com/vfb-stuttgart/kader/verein/79/saison_id/2026/plus/1>
13. **1.FC Köln**: <https://www.transfermarkt.com/1-fc-koln/kader/verein/3/saison_id/2026/plus/1>
13. **SC Paderborn 07**: <https://www.transfermarkt.com/sc-paderborn-07/kader/verein/127/saison_id/2026/plus/1>
15. **TSG 1899 Hoffenheim**: <https://www.transfermarkt.com/tsg-1899-hoffenheim/kader/verein/533/saison_id/2026/plus/1>
16. **FC Schalke 04**: <https://www.transfermarkt.com/fc-schalke-04/kader/verein/33/saison_id/2026/plus/1>
17. **1.FC Union Berlin**: <https://www.transfermarkt.com/1-fc-union-berlin/kader/verein/89/saison_id/2026/plus/1>
18. **Borussia Mönchengladbach**: <https://www.transfermarkt.com/borussia-monchengladbach/kader/verein/18/saison_id/2026/plus/1>

#### L1 — Hiệu suất 2025/26 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2526/`
 1. **Borussia Dortmund**: <https://www.transfermarkt.com/borussia-dortmund/leistungsdaten/verein/16/reldata/%262025/plus/1>
 2. **FC Bayern Munich**: <https://www.transfermarkt.com/fc-bayern-munchen/leistungsdaten/verein/27/reldata/%262025/plus/1>
 3. **Bayer 04 Leverkusen**: <https://www.transfermarkt.com/bayer-04-leverkusen/leistungsdaten/verein/15/reldata/%262025/plus/1>
 4. **SC Freiburg**: <https://www.transfermarkt.com/sc-freiburg/leistungsdaten/verein/60/reldata/%262025/plus/1>
 5. **RB Leipzig**: <https://www.transfermarkt.com/rasenballsport-leipzig/leistungsdaten/verein/23826/reldata/%262025/plus/1>
 6. **SV Werder Bremen**: <https://www.transfermarkt.com/sv-werder-bremen/leistungsdaten/verein/86/reldata/%262025/plus/1>
 7. **Eintracht Frankfurt**: <https://www.transfermarkt.com/eintracht-frankfurt/leistungsdaten/verein/24/reldata/%262025/plus/1>
 8. **FC Augsburg**: <https://www.transfermarkt.com/fc-augsburg/leistungsdaten/verein/167/reldata/%262025/plus/1>
 9. **1.FSV Mainz 05**: <https://www.transfermarkt.com/1-fsv-mainz-05/leistungsdaten/verein/39/reldata/%262025/plus/1>
10. **SV 07 Elversberg**: <https://www.transfermarkt.com/sv-07-elversberg/leistungsdaten/verein/64/reldata/%262025/plus/1>
11. **Hamburger SV**: <https://www.transfermarkt.com/hamburger-sv/leistungsdaten/verein/41/reldata/%262025/plus/1>
12. **VfB Stuttgart**: <https://www.transfermarkt.com/vfb-stuttgart/leistungsdaten/verein/79/reldata/%262025/plus/1>
13. **1.FC Köln**: <https://www.transfermarkt.com/1-fc-koln/leistungsdaten/verein/3/reldata/%262025/plus/1>
13. **SC Paderborn 07**: <https://www.transfermarkt.com/sc-paderborn-07/leistungsdaten/verein/127/reldata/%262025/plus/1>
15. **TSG 1899 Hoffenheim**: <https://www.transfermarkt.com/tsg-1899-hoffenheim/leistungsdaten/verein/533/reldata/%262025/plus/1>
16. **FC Schalke 04**: <https://www.transfermarkt.com/fc-schalke-04/leistungsdaten/verein/33/reldata/%262025/plus/1>
17. **1.FC Union Berlin**: <https://www.transfermarkt.com/1-fc-union-berlin/leistungsdaten/verein/89/reldata/%262025/plus/1>
18. **Borussia Mönchengladbach**: <https://www.transfermarkt.com/borussia-monchengladbach/leistungsdaten/verein/18/reldata/%262025/plus/1>

#### L1 — Hiệu suất 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2627/`
 1. **Borussia Dortmund**: <https://www.transfermarkt.com/borussia-dortmund/leistungsdaten/verein/16/reldata/%262026/plus/1>
 2. **FC Bayern Munich**: <https://www.transfermarkt.com/fc-bayern-munchen/leistungsdaten/verein/27/reldata/%262026/plus/1>
 3. **Bayer 04 Leverkusen**: <https://www.transfermarkt.com/bayer-04-leverkusen/leistungsdaten/verein/15/reldata/%262026/plus/1>
 4. **SC Freiburg**: <https://www.transfermarkt.com/sc-freiburg/leistungsdaten/verein/60/reldata/%262026/plus/1>
 5. **RB Leipzig**: <https://www.transfermarkt.com/rasenballsport-leipzig/leistungsdaten/verein/23826/reldata/%262026/plus/1>
 6. **SV Werder Bremen**: <https://www.transfermarkt.com/sv-werder-bremen/leistungsdaten/verein/86/reldata/%262026/plus/1>
 7. **Eintracht Frankfurt**: <https://www.transfermarkt.com/eintracht-frankfurt/leistungsdaten/verein/24/reldata/%262026/plus/1>
 8. **FC Augsburg**: <https://www.transfermarkt.com/fc-augsburg/leistungsdaten/verein/167/reldata/%262026/plus/1>
 9. **1.FSV Mainz 05**: <https://www.transfermarkt.com/1-fsv-mainz-05/leistungsdaten/verein/39/reldata/%262026/plus/1>
10. **SV 07 Elversberg**: <https://www.transfermarkt.com/sv-07-elversberg/leistungsdaten/verein/64/reldata/%262026/plus/1>
11. **Hamburger SV**: <https://www.transfermarkt.com/hamburger-sv/leistungsdaten/verein/41/reldata/%262026/plus/1>
12. **VfB Stuttgart**: <https://www.transfermarkt.com/vfb-stuttgart/leistungsdaten/verein/79/reldata/%262026/plus/1>
13. **1.FC Köln**: <https://www.transfermarkt.com/1-fc-koln/leistungsdaten/verein/3/reldata/%262026/plus/1>
13. **SC Paderborn 07**: <https://www.transfermarkt.com/sc-paderborn-07/leistungsdaten/verein/127/reldata/%262026/plus/1>
15. **TSG 1899 Hoffenheim**: <https://www.transfermarkt.com/tsg-1899-hoffenheim/leistungsdaten/verein/533/reldata/%262026/plus/1>
16. **FC Schalke 04**: <https://www.transfermarkt.com/fc-schalke-04/leistungsdaten/verein/33/reldata/%262026/plus/1>
17. **1.FC Union Berlin**: <https://www.transfermarkt.com/1-fc-union-berlin/leistungsdaten/verein/89/reldata/%262026/plus/1>
18. **Borussia Mönchengladbach**: <https://www.transfermarkt.com/borussia-monchengladbach/leistungsdaten/verein/18/reldata/%262026/plus/1>

### Gói 3: `IT1` — Serie A (20 CLB = 60 trang)

#### IT1 — Đội hình 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/squad/`
 1. **SS Lazio**: <https://www.transfermarkt.com/lazio-rom/kader/verein/398/saison_id/2026/plus/1>
 2. **AS Roma**: <https://www.transfermarkt.com/as-rom/kader/verein/12/saison_id/2026/plus/1>
 3. **Inter Milan**: <https://www.transfermarkt.com/inter-mailand/kader/verein/46/saison_id/2026/plus/1>
 4. **AC Milan**: <https://www.transfermarkt.com/ac-mailand/kader/verein/5/saison_id/2026/plus/1>
 5. **Como 1907**: <https://www.transfermarkt.com/como-1907/kader/verein/1047/saison_id/2026/plus/1>
 6. **Frosinone Calcio**: <https://www.transfermarkt.com/frosinone-calcio/kader/verein/8970/saison_id/2026/plus/1>
 7. **Juventus FC**: <https://www.transfermarkt.com/juventus-turin/kader/verein/506/saison_id/2026/plus/1>
 8. **Bologna FC 1909**: <https://www.transfermarkt.com/fc-bologna/kader/verein/1025/saison_id/2026/plus/1>
 9. **SSC Napoli**: <https://www.transfermarkt.com/ssc-neapel/kader/verein/6195/saison_id/2026/plus/1>
10. **Atalanta BC**: <https://www.transfermarkt.com/atalanta-bergamo/kader/verein/800/saison_id/2026/plus/1>
11. **Genoa CFC**: <https://www.transfermarkt.com/genua-cfc/kader/verein/252/saison_id/2026/plus/1>
12. **Cagliari Calcio**: <https://www.transfermarkt.com/cagliari-calcio/kader/verein/1390/saison_id/2026/plus/1>
13. **Torino FC**: <https://www.transfermarkt.com/fc-turin/kader/verein/416/saison_id/2026/plus/1>
14. **AC Monza**: <https://www.transfermarkt.com/ac-monza/kader/verein/2919/saison_id/2026/plus/1>
15. **US Lecce**: <https://www.transfermarkt.com/us-lecce/kader/verein/1005/saison_id/2026/plus/1>
16. **ACF Fiorentina**: <https://www.transfermarkt.com/ac-florenz/kader/verein/430/saison_id/2026/plus/1>
17. **Venezia FC**: <https://www.transfermarkt.com/venezia-fc/kader/verein/607/saison_id/2026/plus/1>
18. **US Sassuolo**: <https://www.transfermarkt.com/us-sassuolo/kader/verein/6574/saison_id/2026/plus/1>
19. **Udinese Calcio**: <https://www.transfermarkt.com/udinese-calcio/kader/verein/410/saison_id/2026/plus/1>
20. **Parma Calcio 1913**: <https://www.transfermarkt.com/parma-calcio-1913/kader/verein/130/saison_id/2026/plus/1>

#### IT1 — Hiệu suất 2025/26 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2526/`
 1. **SS Lazio**: <https://www.transfermarkt.com/lazio-rom/leistungsdaten/verein/398/reldata/%262025/plus/1>
 2. **AS Roma**: <https://www.transfermarkt.com/as-rom/leistungsdaten/verein/12/reldata/%262025/plus/1>
 3. **Inter Milan**: <https://www.transfermarkt.com/inter-mailand/leistungsdaten/verein/46/reldata/%262025/plus/1>
 4. **AC Milan**: <https://www.transfermarkt.com/ac-mailand/leistungsdaten/verein/5/reldata/%262025/plus/1>
 5. **Como 1907**: <https://www.transfermarkt.com/como-1907/leistungsdaten/verein/1047/reldata/%262025/plus/1>
 6. **Frosinone Calcio**: <https://www.transfermarkt.com/frosinone-calcio/leistungsdaten/verein/8970/reldata/%262025/plus/1>
 7. **Juventus FC**: <https://www.transfermarkt.com/juventus-turin/leistungsdaten/verein/506/reldata/%262025/plus/1>
 8. **Bologna FC 1909**: <https://www.transfermarkt.com/fc-bologna/leistungsdaten/verein/1025/reldata/%262025/plus/1>
 9. **SSC Napoli**: <https://www.transfermarkt.com/ssc-neapel/leistungsdaten/verein/6195/reldata/%262025/plus/1>
10. **Atalanta BC**: <https://www.transfermarkt.com/atalanta-bergamo/leistungsdaten/verein/800/reldata/%262025/plus/1>
11. **Genoa CFC**: <https://www.transfermarkt.com/genua-cfc/leistungsdaten/verein/252/reldata/%262025/plus/1>
12. **Cagliari Calcio**: <https://www.transfermarkt.com/cagliari-calcio/leistungsdaten/verein/1390/reldata/%262025/plus/1>
13. **Torino FC**: <https://www.transfermarkt.com/fc-turin/leistungsdaten/verein/416/reldata/%262025/plus/1>
14. **AC Monza**: <https://www.transfermarkt.com/ac-monza/leistungsdaten/verein/2919/reldata/%262025/plus/1>
15. **US Lecce**: <https://www.transfermarkt.com/us-lecce/leistungsdaten/verein/1005/reldata/%262025/plus/1>
16. **ACF Fiorentina**: <https://www.transfermarkt.com/ac-florenz/leistungsdaten/verein/430/reldata/%262025/plus/1>
17. **Venezia FC**: <https://www.transfermarkt.com/venezia-fc/leistungsdaten/verein/607/reldata/%262025/plus/1>
18. **US Sassuolo**: <https://www.transfermarkt.com/us-sassuolo/leistungsdaten/verein/6574/reldata/%262025/plus/1>
19. **Udinese Calcio**: <https://www.transfermarkt.com/udinese-calcio/leistungsdaten/verein/410/reldata/%262025/plus/1>
20. **Parma Calcio 1913**: <https://www.transfermarkt.com/parma-calcio-1913/leistungsdaten/verein/130/reldata/%262025/plus/1>

#### IT1 — Hiệu suất 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2627/`
 1. **SS Lazio**: <https://www.transfermarkt.com/lazio-rom/leistungsdaten/verein/398/reldata/%262026/plus/1>
 2. **AS Roma**: <https://www.transfermarkt.com/as-rom/leistungsdaten/verein/12/reldata/%262026/plus/1>
 3. **Inter Milan**: <https://www.transfermarkt.com/inter-mailand/leistungsdaten/verein/46/reldata/%262026/plus/1>
 4. **AC Milan**: <https://www.transfermarkt.com/ac-mailand/leistungsdaten/verein/5/reldata/%262026/plus/1>
 5. **Como 1907**: <https://www.transfermarkt.com/como-1907/leistungsdaten/verein/1047/reldata/%262026/plus/1>
 6. **Frosinone Calcio**: <https://www.transfermarkt.com/frosinone-calcio/leistungsdaten/verein/8970/reldata/%262026/plus/1>
 7. **Juventus FC**: <https://www.transfermarkt.com/juventus-turin/leistungsdaten/verein/506/reldata/%262026/plus/1>
 8. **Bologna FC 1909**: <https://www.transfermarkt.com/fc-bologna/leistungsdaten/verein/1025/reldata/%262026/plus/1>
 9. **SSC Napoli**: <https://www.transfermarkt.com/ssc-neapel/leistungsdaten/verein/6195/reldata/%262026/plus/1>
10. **Atalanta BC**: <https://www.transfermarkt.com/atalanta-bergamo/leistungsdaten/verein/800/reldata/%262026/plus/1>
11. **Genoa CFC**: <https://www.transfermarkt.com/genua-cfc/leistungsdaten/verein/252/reldata/%262026/plus/1>
12. **Cagliari Calcio**: <https://www.transfermarkt.com/cagliari-calcio/leistungsdaten/verein/1390/reldata/%262026/plus/1>
13. **Torino FC**: <https://www.transfermarkt.com/fc-turin/leistungsdaten/verein/416/reldata/%262026/plus/1>
14. **AC Monza**: <https://www.transfermarkt.com/ac-monza/leistungsdaten/verein/2919/reldata/%262026/plus/1>
15. **US Lecce**: <https://www.transfermarkt.com/us-lecce/leistungsdaten/verein/1005/reldata/%262026/plus/1>
16. **ACF Fiorentina**: <https://www.transfermarkt.com/ac-florenz/leistungsdaten/verein/430/reldata/%262026/plus/1>
17. **Venezia FC**: <https://www.transfermarkt.com/venezia-fc/leistungsdaten/verein/607/reldata/%262026/plus/1>
18. **US Sassuolo**: <https://www.transfermarkt.com/us-sassuolo/leistungsdaten/verein/6574/reldata/%262026/plus/1>
19. **Udinese Calcio**: <https://www.transfermarkt.com/udinese-calcio/leistungsdaten/verein/410/reldata/%262026/plus/1>
20. **Parma Calcio 1913**: <https://www.transfermarkt.com/parma-calcio-1913/leistungsdaten/verein/130/reldata/%262026/plus/1>

### Gói 4: `FR1` — Ligue 1 (18 CLB = 54 trang)

#### FR1 — Đội hình 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/squad/`
 1. **Paris Saint-Germain**: <https://www.transfermarkt.com/fc-paris-saint-germain/kader/verein/583/saison_id/2026/plus/1>
 2. **Olympique Marseille**: <https://www.transfermarkt.com/olympique-marseille/kader/verein/244/saison_id/2026/plus/1>
 3. **Paris FC**: <https://www.transfermarkt.com/paris-fc/kader/verein/10004/saison_id/2026/plus/1>
 4. **Olympique Lyon**: <https://www.transfermarkt.com/olympique-lyon/kader/verein/1041/saison_id/2026/plus/1>
 5. **AS Monaco**: <https://www.transfermarkt.com/as-monaco/kader/verein/162/saison_id/2026/plus/1>
 6. **LOSC Lille**: <https://www.transfermarkt.com/losc-lille/kader/verein/1082/saison_id/2026/plus/1>
 7. **Stade Brestois 29**: <https://www.transfermarkt.com/stade-brest-29/kader/verein/3911/saison_id/2026/plus/1>
 8. **OGC Nice**: <https://www.transfermarkt.com/ogc-nizza/kader/verein/417/saison_id/2026/plus/1>
 9. **Stade Rennais FC**: <https://www.transfermarkt.com/fc-stade-rennes/kader/verein/273/saison_id/2026/plus/1>
10. **FC Lorient**: <https://www.transfermarkt.com/fc-lorient/kader/verein/1158/saison_id/2026/plus/1>
11. **FC Toulouse**: <https://www.transfermarkt.com/fc-toulouse/kader/verein/415/saison_id/2026/plus/1>
12. **RC Lens**: <https://www.transfermarkt.com/rc-lens/kader/verein/826/saison_id/2026/plus/1>
13. **Le Mans FC**: <https://www.transfermarkt.com/le-mans-fc/kader/verein/1164/saison_id/2026/plus/1>
14. **RC Strasbourg Alsace**: <https://www.transfermarkt.com/rc-strassburg-alsace/kader/verein/667/saison_id/2026/plus/1>
15. **AJ Auxerre**: <https://www.transfermarkt.com/aj-auxerre/kader/verein/290/saison_id/2026/plus/1>
16. **ESTAC Troyes**: <https://www.transfermarkt.com/es-troyes-ac/kader/verein/1095/saison_id/2026/plus/1>
17. **Angers SCO**: <https://www.transfermarkt.com/sco-angers/kader/verein/1420/saison_id/2026/plus/1>
18. **Le Havre AC**: <https://www.transfermarkt.com/ac-le-havre/kader/verein/738/saison_id/2026/plus/1>

#### FR1 — Hiệu suất 2025/26 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2526/`
 1. **Paris Saint-Germain**: <https://www.transfermarkt.com/fc-paris-saint-germain/leistungsdaten/verein/583/reldata/%262025/plus/1>
 2. **Olympique Marseille**: <https://www.transfermarkt.com/olympique-marseille/leistungsdaten/verein/244/reldata/%262025/plus/1>
 3. **Paris FC**: <https://www.transfermarkt.com/paris-fc/leistungsdaten/verein/10004/reldata/%262025/plus/1>
 4. **Olympique Lyon**: <https://www.transfermarkt.com/olympique-lyon/leistungsdaten/verein/1041/reldata/%262025/plus/1>
 5. **AS Monaco**: <https://www.transfermarkt.com/as-monaco/leistungsdaten/verein/162/reldata/%262025/plus/1>
 6. **LOSC Lille**: <https://www.transfermarkt.com/losc-lille/leistungsdaten/verein/1082/reldata/%262025/plus/1>
 7. **Stade Brestois 29**: <https://www.transfermarkt.com/stade-brest-29/leistungsdaten/verein/3911/reldata/%262025/plus/1>
 8. **OGC Nice**: <https://www.transfermarkt.com/ogc-nizza/leistungsdaten/verein/417/reldata/%262025/plus/1>
 9. **Stade Rennais FC**: <https://www.transfermarkt.com/fc-stade-rennes/leistungsdaten/verein/273/reldata/%262025/plus/1>
10. **FC Lorient**: <https://www.transfermarkt.com/fc-lorient/leistungsdaten/verein/1158/reldata/%262025/plus/1>
11. **FC Toulouse**: <https://www.transfermarkt.com/fc-toulouse/leistungsdaten/verein/415/reldata/%262025/plus/1>
12. **RC Lens**: <https://www.transfermarkt.com/rc-lens/leistungsdaten/verein/826/reldata/%262025/plus/1>
13. **Le Mans FC**: <https://www.transfermarkt.com/le-mans-fc/leistungsdaten/verein/1164/reldata/%262025/plus/1>
14. **RC Strasbourg Alsace**: <https://www.transfermarkt.com/rc-strassburg-alsace/leistungsdaten/verein/667/reldata/%262025/plus/1>
15. **AJ Auxerre**: <https://www.transfermarkt.com/aj-auxerre/leistungsdaten/verein/290/reldata/%262025/plus/1>
16. **ESTAC Troyes**: <https://www.transfermarkt.com/es-troyes-ac/leistungsdaten/verein/1095/reldata/%262025/plus/1>
17. **Angers SCO**: <https://www.transfermarkt.com/sco-angers/leistungsdaten/verein/1420/reldata/%262025/plus/1>
18. **Le Havre AC**: <https://www.transfermarkt.com/ac-le-havre/leistungsdaten/verein/738/reldata/%262025/plus/1>

#### FR1 — Hiệu suất 2026/27 (`plus/1`) — Lưu vào `data/raw/tm_html/perf_2627/`
 1. **Paris Saint-Germain**: <https://www.transfermarkt.com/fc-paris-saint-germain/leistungsdaten/verein/583/reldata/%262026/plus/1>
 2. **Olympique Marseille**: <https://www.transfermarkt.com/olympique-marseille/leistungsdaten/verein/244/reldata/%262026/plus/1>
 3. **Paris FC**: <https://www.transfermarkt.com/paris-fc/leistungsdaten/verein/10004/reldata/%262026/plus/1>
 4. **Olympique Lyon**: <https://www.transfermarkt.com/olympique-lyon/leistungsdaten/verein/1041/reldata/%262026/plus/1>
 5. **AS Monaco**: <https://www.transfermarkt.com/as-monaco/leistungsdaten/verein/162/reldata/%262026/plus/1>
 6. **LOSC Lille**: <https://www.transfermarkt.com/losc-lille/leistungsdaten/verein/1082/reldata/%262026/plus/1>
 7. **Stade Brestois 29**: <https://www.transfermarkt.com/stade-brest-29/leistungsdaten/verein/3911/reldata/%262026/plus/1>
 8. **OGC Nice**: <https://www.transfermarkt.com/ogc-nizza/leistungsdaten/verein/417/reldata/%262026/plus/1>
 9. **Stade Rennais FC**: <https://www.transfermarkt.com/fc-stade-rennes/leistungsdaten/verein/273/reldata/%262026/plus/1>
10. **FC Lorient**: <https://www.transfermarkt.com/fc-lorient/leistungsdaten/verein/1158/reldata/%262026/plus/1>
11. **FC Toulouse**: <https://www.transfermarkt.com/fc-toulouse/leistungsdaten/verein/415/reldata/%262026/plus/1>
12. **RC Lens**: <https://www.transfermarkt.com/rc-lens/leistungsdaten/verein/826/reldata/%262026/plus/1>
13. **Le Mans FC**: <https://www.transfermarkt.com/le-mans-fc/leistungsdaten/verein/1164/reldata/%262026/plus/1>
14. **RC Strasbourg Alsace**: <https://www.transfermarkt.com/rc-strassburg-alsace/leistungsdaten/verein/667/reldata/%262026/plus/1>
15. **AJ Auxerre**: <https://www.transfermarkt.com/aj-auxerre/leistungsdaten/verein/290/reldata/%262026/plus/1>
16. **ESTAC Troyes**: <https://www.transfermarkt.com/es-troyes-ac/leistungsdaten/verein/1095/reldata/%262026/plus/1>
17. **Angers SCO**: <https://www.transfermarkt.com/sco-angers/leistungsdaten/verein/1420/reldata/%262026/plus/1>
18. **Le Havre AC**: <https://www.transfermarkt.com/ac-le-havre/leistungsdaten/verein/738/reldata/%262026/plus/1>
