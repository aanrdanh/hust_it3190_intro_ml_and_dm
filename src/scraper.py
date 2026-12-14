"""Mô-đun trích xuất dữ liệu cầu thủ từ kho lưu trữ HTML thô Transfermarkt (Kiến trúc 3)."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote, urljoin, urlparse

from bs4 import BeautifulSoup
import numpy as np
import pandas as pd
from tqdm import tqdm

from src.config import (
    ACTIVE_LEAGUES,
    CHECKPOINT_DIR,
    CURRENT_SEASON,
    LEAGUES,
    PREV_SEASON,
    RAW_PLAYERS_CSV,
    TM_HTML_DIR,
    TM_MANIFEST_JSON,
    TRANSFERMARKT_BASE_URL,
)


class TransfermarktScraper:
    """Bộ phân tích dữ liệu Transfermarkt cho Top-5 giải VĐQG châu Âu và 2 mùa giải."""

    def __init__(
        self,
        html_dir: Optional[Path] = None,
        checkpoint_dir: Optional[Path] = None,
        manifest_path: Optional[Path] = None,
    ) -> None:
        """Khởi tạo đường dẫn kho HTML thô và tệp manifest kiểm kê nguyên tử."""
        self.html_dir: Path = Path(html_dir) if html_dir is not None else TM_HTML_DIR
        self.checkpoint_dir: Path = (
            Path(checkpoint_dir) if checkpoint_dir is not None else CHECKPOINT_DIR
        )
        self.manifest_path: Path = (
            Path(manifest_path) if manifest_path is not None else TM_MANIFEST_JSON
        )

        self.html_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self.manifest: Dict[str, Any] = {}

    def _extract_source_url(
        self, html_text: str, soup: Optional[BeautifulSoup] = None
    ) -> Optional[str]:
        """Trích xuất URL gốc từ comment lưu trang của Chrome hoặc thẻ canonical/og:url."""
        saved_match = re.search(
            r"<!--\s*saved from url=\([^)]*\)\s*(https?://[^\s>]+)\s*-->",
            html_text,
            flags=re.IGNORECASE,
        )
        if saved_match:
            return saved_match.group(1).strip()

        parsed = soup if soup is not None else BeautifulSoup(html_text, "lxml")
        canonical = parsed.select_one('link[rel="canonical"][href]')
        if canonical and canonical.get("href"):
            return str(canonical["href"]).strip()

        og_url = parsed.select_one('meta[property="og:url"][content]')
        if og_url and og_url.get("content"):
            return str(og_url["content"]).strip()

        return None

    def _classify_html_file(self, file_path: Path) -> Dict[str, Any]:
        """Nhận diện loại trang, mã giải/CLB, mùa giải và chế độ plus/1 từ nội dung HTML."""
        html_text = file_path.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html_text, "lxml")
        source_url = self._extract_source_url(html_text, soup=soup)
        warnings: List[str] = []

        page_type = "unknown"
        key: Optional[str] = None
        season: Optional[int] = None
        is_detailed_plus1 = False

        if source_url:
            standings_match = re.search(r"/tabelle/wettbewerb/([A-Za-z0-9]+)", source_url)
            squad_match = re.search(r"/kader/verein/(\d+)", source_url)
            perf_match = re.search(r"/leistungsdaten/verein/(\d+)", source_url)

            if standings_match:
                page_type = "standings"
                key = standings_match.group(1).upper()
            elif squad_match:
                page_type = "squad"
                key = squad_match.group(1)
            elif perf_match:
                page_type = "performance"
                key = perf_match.group(1)

            decoded_url = unquote(unquote(source_url))
            season_match = (
                re.search(r"/saison_id/(\d{4})\b", decoded_url)
                or re.search(r"/reldata/(?:%2526|%26|&)(\d{4})\b", source_url)
                or re.search(r"/reldata/&?(\d{4})\b", decoded_url)
            )
            if season_match:
                season = int(season_match.group(1))
        else:
            warnings.append("Không tìm thấy URL gốc (saved from url / canonical / og:url).")

        # Fallback nhận diện mùa giải từ dropdown nếu canonical URL lược bỏ tham số mùa
        if season is None and page_type != "unknown":
            selected_opt = soup.select_one(
                'select[name="saison_id"] option[selected], '
                'select[name="reldata"] option[selected]'
            )
            if selected_opt and selected_opt.get("value"):
                yr_match = re.search(r"(\d{4})", str(selected_opt["value"]))
                if yr_match:
                    season = int(yr_match.group(1))

        if season is None and page_type == "standings":
            title_text = soup.title.get_text(" ", strip=True) if soup.title else ""
            if "26/27" in title_text or "2026/27" in title_text:
                season = CURRENT_SEASON
            elif "25/26" in title_text or "2025/26" in title_text:
                season = PREV_SEASON

        if page_type != "unknown" and season is None:
            warnings.append(f"Không xác định được mùa giải cho tệp {file_path.name}.")

        if page_type == "standings":
            is_detailed_plus1 = True
        elif page_type in ("squad", "performance"):
            has_plus1_url = bool(source_url and "/plus/1" in source_url)
            header_cols = len(soup.select("table.items thead th"))
            is_detailed_plus1 = has_plus1_url or header_cols >= 9
            if not is_detailed_plus1:
                warnings.append(
                    f"Trang {page_type} ({key}, mùa {season}) không ở chế độ chi tiết /plus/1."
                )

        stat = file_path.stat()
        return {
            "path": str(file_path.resolve()),
            "filename": file_path.name,
            "page_type": page_type,
            "key": key,
            "season": season,
            "source_url": source_url,
            "is_detailed_plus1": is_detailed_plus1,
            "mtime": stat.st_mtime,
            "size_bytes": stat.st_size,
            "warnings": warnings,
        }

    def _write_manifest_atomic(self, manifest: Dict[str, Any]) -> None:
        """Ghi manifest JSON theo cơ chế nguyên tử (tệp tạm + os.replace)."""
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.manifest_path.parent,
                prefix=".tm_manifest_",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                json.dump(manifest, tmp_file, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.manifest_path)
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    def index_html_archive(self, save_manifest: bool = True) -> Dict[str, Any]:
        """Quét kho HTML thô, tự động lập chỉ mục (page_type, key, season) và ghi manifest."""
        entries: Dict[str, Dict[str, Any]] = {}
        unknown_files: List[Dict[str, Any]] = []
        warnings: List[str] = []

        candidate_files = sorted(
            p
            for p in self.html_dir.rglob("*")
            if p.is_file()
            and p.suffix.lower() in (".html", ".htm")
            and not any(
                part.lower().endswith("_files")
                for part in p.relative_to(self.html_dir).parts[:-1]
            )
        )

        for file_path in candidate_files:
            meta = self._classify_html_file(file_path)
            warnings.extend(meta["warnings"])

            if meta["page_type"] == "unknown" or meta["key"] is None or meta["season"] is None:
                unknown_files.append(meta)
                continue

            entry_key = f"{meta['page_type']}:{meta['key']}:{meta['season']}"
            if entry_key in entries:
                existing = entries[entry_key]
                if meta["mtime"] > existing["mtime"]:
                    warnings.append(
                        f"Trùng khóa {entry_key}: giữ bản mới hơn '{meta['filename']}', "
                        f"bỏ qua '{existing['filename']}'."
                    )
                    entries[entry_key] = meta
                else:
                    warnings.append(
                        f"Trùng khóa {entry_key}: giữ bản mới hơn '{existing['filename']}', "
                        f"bỏ qua '{meta['filename']}'."
                    )
            else:
                entries[entry_key] = meta

        manifest: Dict[str, Any] = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "html_dir": str(self.html_dir.resolve()),
            "total_indexed": len(entries),
            "unknown_count": len(unknown_files),
            "warning_count": len(warnings),
            "entries": entries,
            "unknown_files": unknown_files,
            "warnings": warnings,
        }
        self.manifest = manifest

        if save_manifest:
            self._write_manifest_atomic(manifest)

        return manifest

    def load_html(self, page_type: str, key: str, season: int) -> str:
        """Nạp nội dung HTML đã lập chỉ mục theo (page_type, key, season)."""
        if not self.manifest:
            if self.manifest_path.exists():
                self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            else:
                self.index_html_archive(save_manifest=True)

        entry_key = f"{page_type}:{key}:{season}"
        entry = self.manifest.get("entries", {}).get(entry_key)
        if not entry:
            raise FileNotFoundError(
                f"Chưa tìm thấy tệp HTML cho '{entry_key}' trong {self.html_dir}. "
                f"Hãy lưu trang tương ứng từ {TRANSFERMARKT_BASE_URL} rồi chạy lại index_html_archive()."
            )

        file_path = Path(entry["path"])
        if not file_path.exists():
            raise FileNotFoundError(
                f"Tệp trong manifest không còn tồn tại trên đĩa: {file_path} (khóa '{entry_key}')."
            )

        return file_path.read_text(encoding="utf-8", errors="replace")

    def generate_standings_urls(
        self,
        leagues: Optional[List[str]] = None,
        season: int = CURRENT_SEASON,
    ) -> List[Dict[str, str]]:
        """Sinh danh sách URL bảng xếp hạng Transfermarkt cho các giải đang kích hoạt."""
        target_leagues = leagues or list(ACTIVE_LEAGUES)
        urls: List[Dict[str, str]] = []
        for code in target_leagues:
            league_cfg = LEAGUES[code]
            slug = league_cfg["slug"]
            urls.append(
                {
                    "league_code": code,
                    "league_name": league_cfg["name"],
                    "url": f"{TRANSFERMARKT_BASE_URL}/{slug}/tabelle/wettbewerb/{code}/saison_id/{season}",
                }
            )
        return urls

    def generate_club_urls(
        self,
        club_id: str,
        club_slug: str,
        seasons: Tuple[int, ...] = (CURRENT_SEASON, PREV_SEASON),
    ) -> Dict[str, str]:
        """Sinh bộ URL đội hình (2026/27) và thống kê hiệu suất (2 mùa) ở chế độ plus/1."""
        urls: Dict[str, str] = {
            f"squad_{CURRENT_SEASON}": (
                f"{TRANSFERMARKT_BASE_URL}/{club_slug}/kader/verein/{club_id}"
                f"/saison_id/{CURRENT_SEASON}/plus/1"
            )
        }
        for season in seasons:
            urls[f"perf_{season}"] = (
                f"{TRANSFERMARKT_BASE_URL}/{club_slug}/leistungsdaten/verein/{club_id}"
                f"/reldata/%26{season}/plus/1"
            )
        return urls

    def get_missing_report(
        self,
        standings_df: Optional[pd.DataFrame] = None,
        leagues: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Đối chiếu tập kỳ vọng với manifest để liệt kê chính xác các tệp HTML còn thiếu."""
        if not self.manifest:
            self.index_html_archive(save_manifest=True)

        entries = self.manifest.get("entries", {})
        missing_standings: List[Dict[str, str]] = []
        for item in self.generate_standings_urls(leagues=leagues, season=CURRENT_SEASON):
            key = f"standings:{item['league_code']}:{CURRENT_SEASON}"
            if key not in entries:
                missing_standings.append(item)

        missing_clubs: List[Dict[str, str]] = []
        if standings_df is not None and not standings_df.empty:
            required_cols = {"club_id", "club_slug"}
            if not required_cols.issubset(standings_df.columns):
                raise ValueError(
                    "standings_df cần có cột 'club_id' và 'club_slug' để kiểm tra tệp CLB còn thiếu."
                )
            for row in standings_df.itertuples(index=False):
                cid = str(row.club_id)
                cslug = str(row.club_slug)
                club_urls = self.generate_club_urls(cid, cslug)

                if f"squad:{cid}:{CURRENT_SEASON}" not in entries:
                    missing_clubs.append(
                        {
                            "page_type": "squad",
                            "club_id": cid,
                            "season": str(CURRENT_SEASON),
                            "url": club_urls[f"squad_{CURRENT_SEASON}"],
                        }
                    )
                for season in (CURRENT_SEASON, PREV_SEASON):
                    if f"performance:{cid}:{season}" not in entries:
                        missing_clubs.append(
                            {
                                "page_type": "performance",
                                "club_id": cid,
                                "season": str(season),
                                "url": club_urls[f"perf_{season}"],
                            }
                        )

        return {
            "total_indexed": len(entries),
            "missing_standings_count": len(missing_standings),
            "missing_standings": missing_standings,
            "missing_club_pages_count": len(missing_clubs),
            "missing_club_pages": missing_clubs,
            "warnings": list(self.manifest.get("warnings", [])),
        }

    @staticmethod
    def _parse_market_value(raw_text: str) -> float:
        """Chuẩn hóa chuỗi giá trị thị trường Transfermarkt (ví dụ '€30.00M', '€800k', '-') sang EUR."""
        text = (raw_text or "").strip()
        if not text or text.lower() in {"-", "n/a", "none"}:
            return float("nan")

        cleaned = text.replace("€", "").replace("£", "").replace("$", "").strip()
        match = re.search(
            r"([\d.,]+)\s*(bn|mio\.?|m|th\.?|tsd\.?|k)?",
            cleaned,
            flags=re.IGNORECASE,
        )
        if not match:
            return float("nan")

        num_str = match.group(1)
        unit = (match.group(2) or "").lower().rstrip(".")
        multipliers = {
            "bn": 1_000_000_000.0,
            "m": 1_000_000.0,
            "mio": 1_000_000.0,
            "k": 1_000.0,
            "th": 1_000.0,
            "tsd": 1_000.0,
        }
        mult = multipliers.get(unit, 1.0)
        if unit:
            normalized = num_str.replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num_str):
            normalized = re.sub(r"[.,]", "", num_str)
        else:
            normalized = num_str.replace(",", ".")

        try:
            return float(normalized) * mult
        except ValueError:
            return float("nan")

    @staticmethod
    def _parse_height_cm(raw_text: str) -> float:
        """Chuyển đổi chuỗi chiều cao ('1,86m' hoặc '186 cm') sang số thực cm."""
        text = (raw_text or "").strip()
        if not text or text == "-":
            return float("nan")

        meter_match = re.search(r"(\d+)[,.](\d+)\s*m", text, flags=re.IGNORECASE)
        if meter_match:
            meters = float(f"{meter_match.group(1)}.{meter_match.group(2)}")
            return round(meters * 100.0, 1)

        cm_match = re.search(r"(\d+)\s*cm", text, flags=re.IGNORECASE)
        if cm_match:
            return float(cm_match.group(1))
        return float("nan")

    @staticmethod
    def _parse_tm_date(raw_text: str) -> Optional[str]:
        """Chuẩn hóa ngày Transfermarkt ('15/09/1995 (31)' hoặc 'Sep 15, 1995') sang ISO YYYY-MM-DD."""
        cleaned = (raw_text or "").split("(")[0].strip()
        if not cleaned or cleaned.lower() in {"-", "n/a", "none", "?"}:
            return None

        for fmt in ("%d/%m/%Y", "%b %d, %Y", "%d.%m.%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(cleaned, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return None

    @classmethod
    def _parse_dob_and_age(cls, raw_text: str) -> Tuple[Optional[str], Optional[int]]:
        """Tách ngày sinh ISO và tuổi từ ô 'Date of birth/Age'."""
        dob = cls._parse_tm_date(raw_text)
        age_match = re.search(r"\((\d+)\)", raw_text or "")
        age = int(age_match.group(1)) if age_match else None
        return dob, age

    @staticmethod
    def _parse_numeric_stat(raw_text: str) -> float:
        """Chuyển đổi chỉ số đếm hoặc số phút ('4.620\'', '-', 'Not used...') sang float."""
        text = (raw_text or "").strip()
        low = text.lower()
        if not text or text == "-" or "not used" in low or "not in squad" in low:
            return 0.0
        digits = re.sub(r"\D", "", text)
        return float(int(digits)) if digits else 0.0

    @staticmethod
    def _parse_ppg(raw_text: str, appearances: float) -> float:
        """Chuẩn hóa điểm trung bình mỗi trận (PPG); trả NaN nếu appearances == 0."""
        if appearances <= 0:
            return float("nan")
        text = (raw_text or "").strip()
        if not text or text == "-":
            return float("nan")
        try:
            return float(text.replace(",", "."))
        except ValueError:
            return float("nan")

    @staticmethod
    def _detect_is_on_loan(td_player: Any, td_signed_from: Any) -> bool:
        """Cờ cho mượn: chỉ nhận title/alt BẮT ĐẦU bằng "On loan from"/"Leihe von"/"ausgeliehen von".

        Không nhận "Returned after loan spell ..." (cầu thủ vừa HẾT hạn cho mượn) — lỗi QA 14/12/2026.
        """
        texts: List[str] = [str(el.get("title")) for el in td_player.select("[title]")]
        for el in td_signed_from.select("[title], [alt]"):
            texts += [str(el.get(a)) for a in ("title", "alt") if el.get(a)]
        return any(re.match(r"\s*(on loan from|leihe von|ausgeliehen von)\b", t, re.I) for t in texts)

    def parse_league_table(self, league_code: str, season: int) -> pd.DataFrame:
        """Giai đoạn 1: Phân tích bảng xếp hạng giải đấu (club_id, club_slug, hạng, điểm, số trận)."""
        html = self.load_html("standings", league_code, season)
        soup = BeautifulSoup(html, "lxml")
        league_name = LEAGUES[league_code]["name"]

        rows: List[Dict[str, Any]] = []
        for tr in soup.select("table.items > tbody > tr"):
            tds = tr.find_all("td", recursive=False)
            if len(tds) < 10:
                continue

            # Chỉ lấy liên kết tới trang CLB (/verein/), bỏ qua icon danh hiệu
            club_link = tr.select_one('a[href*="/verein/"]')
            if not club_link or not club_link.get("href"):
                continue

            club_path = urlparse(str(club_link["href"])).path
            slug_match = re.search(r"^/([^/]+)/[^/]+/verein/(\d+)", club_path)
            if not slug_match:
                continue

            club_slug, club_id = slug_match.group(1), slug_match.group(2)
            club_name = str(club_link.get("title") or club_link.get_text(strip=True)).strip()
            rank_match = re.search(r"\d+", tds[0].get_text(strip=True))
            matches_match = re.search(r"\d+", tds[3].get_text(strip=True))
            points_match = re.search(r"-?\d+", tds[9].get_text(strip=True))

            rows.append(
                {
                    "league_code": league_code,
                    "league_name": league_name,
                    "club_id": club_id,
                    "club_slug": club_slug,
                    "club_name": club_name,
                    "club_league_rank": int(rank_match.group()) if rank_match else None,
                    "club_matches_played": int(matches_match.group()) if matches_match else None,
                    "club_points": int(points_match.group()) if points_match else None,
                }
            )

        return pd.DataFrame(rows)

    def parse_club_squad(
        self, club_id: str, club_name: str, league_code: str, season: int
    ) -> pd.DataFrame:
        """Giai đoạn 2: Phân tích đội hình 2026/27, hồ sơ cá nhân và giá trị thị trường."""
        html = self.load_html("squad", str(club_id), season)
        soup = BeautifulSoup(html, "lxml")
        league_name = LEAGUES[league_code]["name"]

        rows: List[Dict[str, Any]] = []
        # Chỉ lấy hàng ngoài (tr.odd / tr.even) để tránh các hàng lồng bên trong inline-table
        for tr in soup.select("table.items > tbody > tr.odd, table.items > tbody > tr.even"):
            tds = tr.find_all("td", recursive=False)
            if len(tds) < 10:
                continue

            player_link = tds[1].select_one('a[href*="/profil/spieler/"]')
            if not player_link or not player_link.get("href"):
                continue

            player_url = urljoin(TRANSFERMARKT_BASE_URL, str(player_link["href"]).strip())
            pid_match = re.search(r"/spieler/(\d+)", urlparse(player_url).path)
            if not pid_match:
                continue

            player_id = pid_match.group(1)
            name = player_link.get_text(" ", strip=True)
            inline_rows = tds[1].select("table.inline-table tr")
            position = (
                inline_rows[1].get_text(" ", strip=True)
                if len(inline_rows) >= 2
                else None
            )

            dob, age = self._parse_dob_and_age(tds[2].get_text(" ", strip=True))
            flag_imgs = [
                str(img.get("title") or img.get("alt") or "").strip()
                for img in tds[3].select("img")
                if (img.get("title") or img.get("alt"))
            ]
            nationality = flag_imgs[0] if len(flag_imgs) >= 1 else None
            second_nationality = flag_imgs[1] if len(flag_imgs) >= 2 else None

            height_cm = self._parse_height_cm(tds[4].get_text(" ", strip=True))
            foot_raw = tds[5].get_text(" ", strip=True).lower()
            foot = foot_raw if foot_raw in {"right", "left", "both"} else None

            joined_date = self._parse_tm_date(tds[6].get_text(" ", strip=True))
            is_on_loan = self._detect_is_on_loan(tds[1], tds[7])
            contract_expiry_date = self._parse_tm_date(tds[8].get_text(" ", strip=True))
            contract_expiry_year = (
                int(contract_expiry_date[:4]) if contract_expiry_date else None
            )

            market_value_raw = tds[9].get_text(" ", strip=True)
            market_value_eur = self._parse_market_value(market_value_raw)

            rows.append(
                {
                    "player_id": player_id,
                    "player_url": player_url,
                    "name": name,
                    "position": position,
                    "date_of_birth": dob,
                    "age": age,
                    "nationality": nationality,
                    "second_nationality": second_nationality,
                    "height_cm": height_cm,
                    "foot": foot,
                    "joined_date": joined_date,
                    "contract_expiry_date": contract_expiry_date,
                    "contract_expiry_year": contract_expiry_year,
                    "is_on_loan": is_on_loan,
                    "club_id": str(club_id),
                    "club_name": club_name,
                    "league_code": league_code,
                    "league_name": league_name,
                    "market_value_raw": market_value_raw,
                    "market_value_eur": market_value_eur,
                }
            )

        return pd.DataFrame(rows)

    def parse_club_performance(
        self, club_id: str, season: int
    ) -> pd.DataFrame:
        """Giai đoạn 3: Phân tích chỉ số thi đấu cấp CLB cho một mùa giải (2026/27 hoặc 2025/26)."""
        html = self.load_html("performance", str(club_id), season)
        soup = BeautifulSoup(html, "lxml")

        rows: List[Dict[str, Any]] = []
        for tr in soup.select("table.items > tbody > tr.odd, table.items > tbody > tr.even"):
            tds = tr.find_all("td", recursive=False)
            if len(tds) < 15:
                continue

            # Lọc đúng liên kết cầu thủ (tránh liên kết CLB /verein/ ở đầu ô với cầu thủ đã rời đội)
            player_link = tds[1].select_one('a[href*="/profil/spieler/"]')
            if not player_link or not player_link.get("href"):
                continue

            pid_match = re.search(r"/spieler/(\d+)", str(player_link["href"]))
            if not pid_match:
                continue

            appearances = self._parse_numeric_stat(tds[5].get_text(" ", strip=True))
            rows.append(
                {
                    "player_id": pid_match.group(1),
                    "club_id": str(club_id),
                    "season": int(season),
                    "in_squad": self._parse_numeric_stat(tds[4].get_text(" ", strip=True)),
                    "appearances": appearances,
                    "goals": self._parse_numeric_stat(tds[6].get_text(" ", strip=True)),
                    "assists": self._parse_numeric_stat(tds[7].get_text(" ", strip=True)),
                    "yellow_cards": self._parse_numeric_stat(tds[8].get_text(" ", strip=True)),
                    "second_yellow_cards": self._parse_numeric_stat(tds[9].get_text(" ", strip=True)),
                    "red_cards": self._parse_numeric_stat(tds[10].get_text(" ", strip=True)),
                    "subs_on": self._parse_numeric_stat(tds[11].get_text(" ", strip=True)),
                    "subs_off": self._parse_numeric_stat(tds[12].get_text(" ", strip=True)),
                    "ppg": self._parse_ppg(tds[13].get_text(" ", strip=True), appearances),
                    "minutes_played": self._parse_numeric_stat(tds[14].get_text(" ", strip=True)),
                }
            )

        return pd.DataFrame(rows)

    @staticmethod
    def _aggregate_performance(perf_df: pd.DataFrame, suffix: str) -> pd.DataFrame:
        """Gộp chỉ số cầu thủ đá cho >=2 CLB trong cùng mùa (cộng dồn và bình quân gia quyền PPG)."""
        count_cols = (
            "in_squad",
            "appearances",
            "goals",
            "assists",
            "yellow_cards",
            "second_yellow_cards",
            "red_cards",
            "subs_on",
            "subs_off",
            "minutes_played",
        )
        all_perf_cols = (
            "in_squad",
            "appearances",
            "goals",
            "assists",
            "yellow_cards",
            "second_yellow_cards",
            "red_cards",
            "subs_on",
            "subs_off",
            "ppg",
            "minutes_played",
        )
        out_cols = ["player_id"] + [f"{col}_{suffix}" for col in all_perf_cols]
        if perf_df is None or perf_df.empty:
            return pd.DataFrame(columns=out_cols)

        work = perf_df.copy()
        work["player_id"] = work["player_id"].astype(str)
        for col in count_cols:
            work[col] = pd.to_numeric(work[col], errors="coerce").fillna(0.0)
        work["ppg"] = pd.to_numeric(work["ppg"], errors="coerce")

        valid_ppg = work["ppg"].notna() & (work["appearances"] > 0)
        work["_ppg_weighted_num"] = np.where(valid_ppg, work["ppg"] * work["appearances"], 0.0)
        work["_ppg_valid_apps"] = np.where(valid_ppg, work["appearances"], 0.0)

        agg = work.groupby("player_id", as_index=False)[
            list(count_cols) + ["_ppg_weighted_num", "_ppg_valid_apps"]
        ].sum()
        agg["ppg"] = np.where(
            agg["_ppg_valid_apps"] > 0,
            np.round(agg["_ppg_weighted_num"] / agg["_ppg_valid_apps"], 4),
            np.nan,
        )
        agg = agg[["player_id"] + list(all_perf_cols)].rename(
            columns={col: f"{col}_{suffix}" for col in all_perf_cols}
        )
        return agg[out_cols]

    def merge_all_sources(
        self,
        standings_df: pd.DataFrame,
        squads_df: pd.DataFrame,
        perf_2627_df: pd.DataFrame,
        perf_2526_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Hợp nhất toàn bộ bảng thành tập raw_players theo lược đồ chuẩn hóa 46 cột."""
        perf_2627_agg = self._aggregate_performance(perf_2627_df, "2627")
        perf_2526_agg = self._aggregate_performance(perf_2526_df, "2526")

        expected_columns = [
            "player_id",
            "player_url",
            "scraped_at",
            "name",
            "position",
            "date_of_birth",
            "age",
            "nationality",
            "second_nationality",
            "height_cm",
            "foot",
            "joined_date",
            "contract_expiry_date",
            "contract_expiry_year",
            "is_on_loan",
            "club_id",
            "club_name",
            "league_code",
            "league_name",
            "club_league_rank",
            "club_points",
            "club_matches_played",
            "market_value_raw",
            "market_value_eur",
        ] + [c for c in perf_2627_agg.columns if c != "player_id"] + [
            c for c in perf_2526_agg.columns if c != "player_id"
        ]

        if squads_df is None or squads_df.empty:
            return pd.DataFrame(columns=expected_columns)

        merged = squads_df.copy()
        merged["player_id"] = merged["player_id"].astype(str)
        merged["club_id"] = merged["club_id"].astype(str)

        dup_count = int(merged.duplicated(subset=["player_id"]).sum())
        if dup_count > 0:
            print(
                f"[TransfermarktScraper] Cảnh báo: loại {dup_count} dòng trùng player_id trong squads_df."
            )
            merged = merged.drop_duplicates(subset=["player_id"], keep="first")

        if standings_df is not None and not standings_df.empty:
            st_cols = standings_df[
                ["club_id", "club_league_rank", "club_points", "club_matches_played"]
            ].copy()
            st_cols["club_id"] = st_cols["club_id"].astype(str)
            st_cols = st_cols.drop_duplicates(subset=["club_id"], keep="first")
            merged = merged.merge(st_cols, on="club_id", how="left")
        else:
            for col in ("club_league_rank", "club_points", "club_matches_played"):
                merged[col] = np.nan

        merged = merged.merge(perf_2627_agg, on="player_id", how="left")
        merged = merged.merge(perf_2526_agg, on="player_id", how="left")
        merged["scraped_at"] = self.manifest.get(
            "generated_at", datetime.now(timezone.utc).isoformat()
        )

        merged = merged.reindex(columns=expected_columns)
        merged = merged.sort_values(
            by=["league_code", "club_league_rank", "club_id", "player_id"],
            kind="mergesort",
        ).reset_index(drop=True)
        return merged

    def run(
        self,
        leagues: Optional[List[str]] = None,
        allow_incomplete: bool = False,
        output_path: Optional[Path] = None,
        snapshot_at: Optional[str] = None,
    ) -> pd.DataFrame:
        """Kiểm kê kho HTML thô và điều phối quy trình trích xuất ra data/raw/raw_players.csv.

        snapshot_at: mốc thời điểm chụp kho HTML (ISO 8601) ghi vào cột scraped_at; mặc định là giờ chạy.
        Dùng khi chạy lại trên kho cũ để tuổi/hợp đồng/thâm niên vẫn tính theo ngày lưu trang.
        """
        target_leagues = leagues or list(ACTIVE_LEAGUES)
        manifest = self.index_html_archive(save_manifest=True)
        entries = manifest.get("entries", {})

        initial_report = self.get_missing_report(leagues=target_leagues)
        print(
            f"[TransfermarktScraper] Đã lập chỉ mục {manifest['total_indexed']} tệp HTML "
            f"(chưa nhận diện: {manifest['unknown_count']}, cảnh báo: {manifest['warning_count']})."
        )
        if initial_report["missing_standings_count"] > 0:
            for item in initial_report["missing_standings"]:
                print(f"  [THIẾU BXH] {item['league_code']}: {item['url']}")
            if not allow_incomplete:
                raise FileNotFoundError(
                    f"Thiếu {initial_report['missing_standings_count']} tệp BXH. "
                    "Hãy lưu đủ tệp hoặc truyền --allow-incomplete."
                )

        standings_frames: List[pd.DataFrame] = []
        for code in target_leagues:
            if f"standings:{code}:{CURRENT_SEASON}" in entries:
                standings_frames.append(self.parse_league_table(code, CURRENT_SEASON))
        standings_df = (
            pd.concat(standings_frames, ignore_index=True)
            if standings_frames
            else pd.DataFrame()
        )

        club_report = self.get_missing_report(
            standings_df=standings_df, leagues=target_leagues
        )
        if club_report["missing_club_pages_count"] > 0:
            print(
                f"[TransfermarktScraper] Cảnh báo: thiếu {club_report['missing_club_pages_count']} "
                "trang CLB:"
            )
            for item in club_report["missing_club_pages"]:
                print(
                    f"  [THIẾU CLB] {item['page_type']} club_id={item['club_id']} "
                    f"season={item['season']} | {item['url']}"
                )
            if not allow_incomplete:
                raise FileNotFoundError(
                    f"Thiếu {club_report['missing_club_pages_count']} trang CLB. "
                    "Hãy lưu đủ tệp hoặc truyền --allow-incomplete."
                )

        squad_frames: List[pd.DataFrame] = []
        perf_2627_frames: List[pd.DataFrame] = []
        perf_2526_frames: List[pd.DataFrame] = []

        club_rows = list(standings_df.itertuples(index=False)) if not standings_df.empty else []
        for row in tqdm(club_rows, desc="Đang phân tích CLB Top-5", unit="CLB"):
            cid = str(row.club_id)
            cname = str(row.club_name)
            lcode = str(row.league_code)

            if f"squad:{cid}:{CURRENT_SEASON}" in entries:
                squad_frames.append(
                    self.parse_club_squad(cid, cname, lcode, CURRENT_SEASON)
                )
            if f"performance:{cid}:{CURRENT_SEASON}" in entries:
                perf_2627_frames.append(
                    self.parse_club_performance(cid, CURRENT_SEASON)
                )
            if f"performance:{cid}:{PREV_SEASON}" in entries:
                perf_2526_frames.append(
                    self.parse_club_performance(cid, PREV_SEASON)
                )

        squads_df = pd.concat(squad_frames, ignore_index=True) if squad_frames else pd.DataFrame()
        perf_2627_df = (
            pd.concat(perf_2627_frames, ignore_index=True)
            if perf_2627_frames
            else pd.DataFrame()
        )
        perf_2526_df = (
            pd.concat(perf_2526_frames, ignore_index=True)
            if perf_2526_frames
            else pd.DataFrame()
        )

        raw_df = self.merge_all_sources(
            standings_df=standings_df,
            squads_df=squads_df,
            perf_2627_df=perf_2627_df,
            perf_2526_df=perf_2526_df,
        )

        if snapshot_at:
            raw_df["scraped_at"] = snapshot_at
        target_path = Path(output_path) if output_path is not None else RAW_PLAYERS_CSV
        target_path.parent.mkdir(parents=True, exist_ok=True)
        raw_df.to_csv(target_path, index=False, encoding="utf-8")

        mv_rate = (
            float(raw_df["market_value_eur"].notna().mean() * 100.0)
            if len(raw_df)
            else 0.0
        )
        print(
            f"[TransfermarktScraper] Đã xuất {target_path}: "
            f"{len(raw_df)} dòng x {len(raw_df.columns)} cột | "
            f"{raw_df['league_code'].nunique()} giải | {raw_df['club_id'].nunique()} CLB | "
            f"market_value_eur={mv_rate:.2f}% | trùng ID={int(raw_df['player_id'].duplicated().sum())}."
        )
        return raw_df


def main() -> None:
    """Điểm chạy dòng lệnh cho quy trình trích xuất dữ liệu thô Sprint 1."""
    parser = argparse.ArgumentParser(
        description="Trích xuất kho HTML Transfermarkt thành data/raw/raw_players.csv."
    )
    parser.add_argument(
        "--leagues",
        nargs="+",
        default=None,
        help="Danh sách mã giải (mặc định: 5 giải ACTIVE_LEAGUES).",
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Cho phép tiếp tục xuất CSV khi thiếu một phần trang CLB.",
    )
    parser.add_argument(
        "--snapshot-at",
        default=None,
        help="Mốc thời điểm chụp kho HTML (ISO 8601) ghi vào scraped_at; mặc định là giờ chạy.",
    )
    args = parser.parse_args()

    scraper = TransfermarktScraper()
    scraper.run(leagues=args.leagues, allow_incomplete=args.allow_incomplete, snapshot_at=args.snapshot_at)


if __name__ == "__main__":
    main()
