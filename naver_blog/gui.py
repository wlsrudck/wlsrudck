"""블로그 자동화 프로그램 창. 0_프로그램_창.bat 으로 연다.

- 실행: 지금까지 쓰던 bat 파일들을 버튼으로 (각각 새 검은 창에서 돌아가므로 번호 입력 같은 것도 그대로)
- 키워드 목록: keywords.csv 를 표로 보며 키워드·메모·카테고리를 넣고 고치기 (엑셀·메모장 칸 맞출 필요 없음)
- 글자 색: 소제목·인용구·핵심 한 줄·도입부 색을 색상표에서 골라 config.toml 에 저장
"""

import json
import os
import re
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, messagebox, ttk

ROOT = Path(__file__).parent
CONFIG = ROOT / "config.toml"

BUTTONS = [
    ("글쓰기", [
        ("글 1개 써서 임시저장", "4_run_save_draft.bat", "keywords.csv 에서 상태가 빈 키워드 하나로 글을 써서 임시저장해요"),
        ("검색 누락 확인", "25_search_check.bat", "최근 글 40개가 네이버 검색에 나오는지 확인해요 (누락 의심 글을 알려 줘요)"),
        ("잘 된 글 알려 주기", "@hit_title", "홈판·검색으로 많이 들어온 글 제목을 알려 주면, 새 글 제목을 그 모양을 참고해서 지어요"),
        ("내 블로그 빈틈 찾기", "28_gap_keywords.bat", "내 글 전체를 보고 다음에 쓸 글을 골라요 (쓴 회사의 다른 질문, 같은 업종 안 쓴 회사, 다가오는 시즌)"),
        ("지난 글 업데이트 확인", "26_update_check.bat", "블로그 전체 글 중 30일 넘은 글을 5개씩 차례로: 본문·그림 속 금액·날짜·번호가 지금도 맞는지 확인하고, 업데이트 문단과 바꿔 넣을 새 그림을 만들어 줘요"),
        ("구글용 글 목록 만들기", "27_google_index.bat", "내 글 전체 링크를 모은 '목록 글'을 만들어요. 붙여넣어 발행하면 구글이 내 글을 찾아가요 (구글 유입)"),
        ("내 글 목록 뽑기", "23_export_posts.bat", "내 블로그 글 전체 목록을 파일로 저장해요 (Claude 채팅에 올려 분석받기)"),
        ("모아보기 글 만들기", "22_curation_post.bat", "예전에 쓴 내 글 4~6개를 한 주제로 묶어 임시저장해요 (조회수·체류시간↑)"),
        ("미리보기만 (저장 안 함)", "3_test_write_only.bat", "블로그에 올리지 않고 output 폴더에 미리보기만 만들어요"),
        ("클립 영상 만들기", "8_make_clip.bat", "오늘 쓴 글로 네이버 클립용 세로 영상을 만들어요"),
        ("클립 올릴 폴더 열기", "@clip_folder", "네이버 클립에 올릴 세로 영상·설명·표지를 모아 둔 폴더를 열어요"),
        ("클립 PC로 올리기 (반자동)", "24_clip_upload.bat", "클립 크리에이터 웹에 영상·설명·해시태그를 채워 둬요. [등록]은 직접 눌러요"),
        ("클립 카톡으로 보내기", "@clip_kakao", "영상·설명을 복사해 카톡 '나와의 채팅'에 붙여 넣게 도와줘요 (휴대폰에서 바로 클립 올리기)"),
        ("글 캡처하기", "17_capture.bat", "글 주소를 넣으면(그냥 엔터는 최근 글) 휴대폰 화면 그대로 길게 찍어요"),
        ("함께 볼 글 링크 만들기 (딸깍용)", "31_sister_find.bat", "딸깍 글 제목을 넣으면 '함께 보면 좋은 글' 2~3개와 매인↔고객센터 상대 블로그의 이어 볼 글을 찾아, 글 끝에 붙일 링크를 복사해 줘요 + 구글용 목록 글 링크"),
        ("딸깍 사진 맞추기", "29_ddalkkak_photos.bat", "상품 페이지를 캡처한 뒤, 딸깍 초안을 복사하고 누르면 소제목마다 맞는 사진을 골라 hero·section 이름으로 넣어 줘요"),
    ]),
    ("키워드 찾기", [
        ("지금 뜨는 키워드", "11_trending_keywords.bat", "크리에이터 어드바이저 인기 유입 검색어 (이슈)"),
        ("터지기 전 선점 키워드", "30_recurring_keywords.bat", "3달 안에 매년 터지는 키워드를 D-몇 일로, 그 뒤에 이어 터질 말·방향을 뒤집은 말까지 작년 기록으로 확인해 찾아요 (글이 적을 때 먼저 써 두기)"),
        ("뉴스 화제 키워드", "21_news_keywords.bat", "네이버 뉴스 많이 본·댓글 많은 기사에서 '나랑 관련 있는' 생활·돈 글감을 골라요"),
        ("평생 키워드", "12_evergreen_keywords.bat", "1년 내내 꾸준히 검색되는 키워드 (연금형)"),
        ("주제로 키워드 찾기", "6_keyword_finder.bat", "큰 주제를 넣으면 롱테일 키워드를 찾아요"),
        ("시즌 키워드", "7_season_keywords.bat", "다가오는 계절·행사 키워드"),
        ("키워드 자동 채우기", "13_autofill_keywords.bat", "평생 + 지금 뜨는 키워드에서 좋은 것을 알아서 골라 넣어요"),
        ("키워드 비율 바꾸기", "19_keyword_mix.bat", "자동으로 고를 때 홈판용(지금 뜨는)·검색용(평생) 키워드 비율을 정해요"),
        ("상품 키워드 찾기", "15_find_products.bat", "사람들이 찾고 요즘 오르는 상품 키워드 (브랜드커넥트에서 검색할 말)"),
    ]),
    ("준비·설정", [
        ("업데이트 받기", "18_update.bat", "새 버전을 인터넷에서 받아 매인·쇼핑·생활메모지기 폴더에 한 번에 깔아요"),
        ("네이버 로그인", "2_login.bat", "로그인이 풀렸을 때 다시 로그인해요"),
        ("구글 AI 키 넣기", "@google_key", "Google AI Studio 에서 만든 키를 붙여 넣어 저장해요"),
        ("Pexels 키 넣기", "@pexels_key", "무료 사진 사이트 Pexels 키 (pexels.com/api 에서 무료로 받아요)"),
        ("구글 음성 키 넣기", "@gcp_tts_key", "클립 목소리용 구글 클라우드 Text-to-Speech 키 (상업적 이용 가능, 매달 무료량)"),
        ("AI 이미지 시험", "16_ai_image_test.bat", "이 블로그 캐릭터와 소제목 그림 한 장을 만들어 봐요"),
        ("그림 스타일 바꾸기", "20_image_style.bat", "AI 그림을 자동 / 카드형 일러스트 / 실사 사진 중에서 골라요 (이 블로그만)"),
        ("사진 폴더 만들기", "2-5_make_photo_folders.bat", "키워드별 내 사진 폴더를 만들어요"),
        ("목소리 테스트", "9_voice_test.bat", "클립 목소리를 미리 들어봐요"),
        ("설치 (처음 한 번)", "1_install.bat", "필요한 프로그램을 설치해요"),
    ]),
]

STYLE_KEYS = [
    ("heading_color", "소제목", "#00756a"),
    ("quote_color", "인용구(포스트잇) 글자", "#00756a"),
    ("highlight_color", "핵심 한 줄 형광펜(배경)", "#fff3bf"),
    ("key_color", "핵심 한 줄 (밑줄 방식일 때)", "#d9480f"),
    ("disclosure_color", "광고 표기 (쇼핑 블로그)", "#e03131"),
    ("cta_color", "지금 할 일 한 줄 (✔)", "#1971c2"),
    ("intro_color", "도입 3줄", "#777777"),
    ("q_color", "Q&A 질문", "#00756a"),
    ("a_color", "Q&A 답변", "#666666"),
]


def run_bat(name: str) -> None:
    """bat 파일을 새 검은 창에서 실행 (창 안에서 번호 입력·엔터가 그대로 된다)"""
    bat = ROOT / name
    if not bat.exists():
        messagebox.showerror("파일 없음", f"{name} 파일이 없어요. 최신 업데이트를 덮어써 주세요.")
        return
    if os.name == "nt":
        subprocess.Popen(["cmd", "/c", "start", "", str(bat)], cwd=ROOT)
    else:  # 윈도우가 아닌 곳에서 시험할 때
        subprocess.Popen(["sh", str(bat)], cwd=ROOT)


def save_google_key() -> None:
    """구글 AI 키를 붙여 넣어 google_key.txt 로 저장 (화면에는 키를 다시 보여 주지 않는다)"""
    from tkinter import simpledialog
    key = simpledialog.askstring("구글 AI 키 넣기", "Google AI Studio 에서 복사한 키를 붙여 넣으세요 (Ctrl+V 또는 마우스 오른쪽 → 붙여넣기)", show="*")
    if not key:
        return
    key = key.strip().strip('"').strip("'").strip()
    if len(key) < 20 or " " in key:
        messagebox.showerror("키 확인", f"키가 아닌 것 같아요 (글자 {len(key)}개). AI Studio 키 줄의 복사 아이콘을 눌러 다시 복사해 주세요.")
        return
    (ROOT / "google_key.txt").write_text(key, encoding="utf-8")
    messagebox.showinfo("저장", "저장했어요. [AI 이미지 시험]을 눌러 확인해 보세요.")


def save_gcp_tts_key() -> None:
    """구글 클라우드 Text-to-Speech 키를 붙여 넣어 gcp_tts_key.txt 로 저장 (클립 목소리)"""
    from tkinter import simpledialog
    key = simpledialog.askstring("구글 음성 키 넣기", "구글 클라우드 콘솔 → 사용자 인증 정보에서 만든 API 키를 붙여 넣으세요 (Ctrl+V)", show="*")
    if not key:
        return
    key = key.strip().strip('"').strip("'").strip()
    if len(key) < 20 or " " in key:
        messagebox.showerror("키 확인", f"키가 아닌 것 같아요 (글자 {len(key)}개). 키 옆 복사 버튼으로 다시 복사해 주세요.")
        return
    (ROOT / "gcp_tts_key.txt").write_text(key, encoding="utf-8")
    messagebox.showinfo("저장", "저장했어요. [목소리 테스트]를 눌러 구글 목소리 샘플을 들어 보세요.")


def save_pexels_key() -> None:
    """Pexels 무료 사진 키를 붙여 넣어 pexels_key.txt 로 저장"""
    from tkinter import simpledialog
    key = simpledialog.askstring("Pexels 키 넣기", "pexels.com/api 에서 받은 키를 붙여 넣으세요 (Ctrl+V)", show="*")
    if not key:
        return
    key = key.strip().strip('"').strip("'").strip()
    if len(key) < 20 or " " in key:
        messagebox.showerror("키 확인", f"키가 아닌 것 같아요 (글자 {len(key)}개). Pexels API 화면의 키를 다시 복사해 주세요.")
        return
    (ROOT / "pexels_key.txt").write_text(key, encoding="utf-8")
    messagebox.showinfo("저장", "저장했어요. 다음 글부터 Pixabay와 Pexels 두 곳에서 사진을 찾아요.")


def copy_file_to_clipboard(path: Path) -> bool:
    """파일 자체를 클립보드에 복사 (탐색기에서 Ctrl+C 한 것처럼) → 카톡 입력 칸에 Ctrl+V 하면 파일이 보내진다"""
    if os.name != "nt":
        return False
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", "Set-Clipboard -LiteralPath $env:CLIP_FILE"],
                           env={**os.environ, "CLIP_FILE": str(path)}, capture_output=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except Exception:
        return False


def open_kakao() -> bool:
    """PC 카카오톡 열기 (설치된 곳을 찾아서)"""
    if os.name != "nt":
        return False
    cands = [Path(os.environ.get(v, "")) / "Kakao" / "KakaoTalk" / "KakaoTalk.exe"
             for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA") if os.environ.get(v)]
    for exe in cands:
        if exe.exists():
            subprocess.Popen([str(exe)])
            return True
    return False


def clip_to_kakao() -> None:
    """최근 클립을 골라 ① 영상 복사 ② 설명 복사 → 카톡 '나와의 채팅'에 Ctrl+V. 휴대폰 카톡에서 저장해 클립에 올린다"""
    folder = ROOT / "클립_올리기"
    vids = sorted(folder.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True) if folder.exists() else []
    if not vids:
        messagebox.showinfo("클립", "아직 만든 클립 영상이 없어요. 글을 쓰면 '클립_올리기' 폴더에 영상이 생겨요.")
        return
    win = tk.Toplevel()
    win.title("클립 카톡으로 보내기")
    ttk.Label(win, text="① 영상을 고르고 [영상 복사] → 카톡 '나와의 채팅' 입력 칸에 Ctrl+V → 전송\n"
                        "② [설명 복사] → 같은 곳에 Ctrl+V → 전송\n"
                        "③ 휴대폰 카톡 '나와의 채팅'에서 영상 저장 → 네이버 블로그 앱 클립 만들기 → 설명 붙여 넣기",
              justify="left").pack(anchor="w", padx=12, pady=8)
    lb = tk.Listbox(win, width=60, height=min(10, len(vids)))
    for v in vids[:20]:
        lb.insert("end", v.stem)
    lb.selection_set(0)
    lb.pack(padx=12)
    note = ttk.Label(win, text="", foreground="#1971c2")
    note.pack(anchor="w", padx=12, pady=(6, 0))

    def chosen() -> Path:
        i = (lb.curselection() or (0,))[0]
        return vids[i]

    def copy_video():
        if copy_file_to_clipboard(chosen()):
            note.config(text="영상을 복사했어요. 카톡 '나와의 채팅' 입력 칸을 누르고 Ctrl+V → 전송하세요.")
        else:
            note.config(text="복사가 안 됐어요. [폴더 열기]에서 영상을 카톡 창으로 끌어다 놓아도 돼요.")

    def copy_desc():
        v = chosen()
        txt = v.with_name(v.stem + "_설명.txt")
        if not txt.exists():
            note.config(text="설명 파일이 없어요.")
            return
        win.clipboard_clear()
        win.clipboard_append(txt.read_text(encoding="utf-8"))
        note.config(text="설명을 복사했어요. 카톡에 Ctrl+V → 전송하세요.")

    def kakao():
        if not open_kakao():
            note.config(text="카톡을 못 찾았어요. 작업표시줄의 카톡을 직접 열어 주세요.")

    def done():  # 올린 영상은 '올림' 폴더로 (목록이 헷갈리지 않게)
        v = chosen()
        dst = folder / "올림"
        dst.mkdir(exist_ok=True)
        for f in (v, v.with_name(v.stem + "_설명.txt"), v.with_name(v.stem + "_표지.jpg")):
            if f.is_file():
                f.replace(dst / f.name)
        win.destroy()

    row = ttk.Frame(win)
    row.pack(pady=10)
    for label, cmd in (("카톡 열기", kakao), ("① 영상 복사", copy_video), ("② 설명 복사", copy_desc),
                       ("폴더 열기", open_clip_folder), ("올렸어요 → '올림'으로", done)):
        ttk.Button(row, text=label, command=cmd).pack(side="left", padx=3)


def open_clip_folder() -> None:
    folder = ROOT / "클립_올리기"
    folder.mkdir(exist_ok=True)
    open_path(folder)


def save_hit_title() -> None:
    """잘 된 글 제목 기억하기: 통계 > 조회수 순위에서 제목을 복사해 붙여 넣는다 (잘린 제목이면 전체 제목을 찾아 준다)"""
    from tkinter import simpledialog
    import hits
    typed = simpledialog.askstring("잘 된 글 알려 주기", "많이 들어온 글 제목을 붙여 넣어 주세요\n(통계의 조회수 순위에서 잘린 제목 그대로도 괜찮아요)")
    if not typed or not typed.strip():
        return
    try:
        import tomllib
        bid = tomllib.loads(CONFIG.read_text(encoding="utf-8-sig")).get("naver", {}).get("blog_id", "")
    except Exception:
        bid = ""
    title = hits.full_title(typed, bid)
    home = messagebox.askyesnocancel("어디서 들어왔나요?", f"{title}\n\n홈판(네이버 메인)으로 많이 들어왔나요?\n예 = 홈판 / 아니요 = 검색")
    if home is None:
        return
    n = hits.add(title, "홈판" if home else "검색")
    messagebox.showinfo("기억했어요", f"'{title}'\n\n이제 새 글 제목을 지을 때 이 제목 모양을 참고해요. (지금까지 {n}개)")


def open_path(p: Path) -> None:
    if os.name == "nt":
        os.startfile(p)  # noqa
    else:
        subprocess.Popen(["xdg-open", str(p)])


# ── 키워드 목록 ──────────────────────────────────────────────────

AUTO_KEYWORD = "(상품명 자동)"
from shop_categories import SHOP_CATEGORIES  # noqa: E402
SHOP_HIDDEN = {"30_recurring_keywords.bat", "11_trending_keywords.bat", "21_news_keywords.bat", "12_evergreen_keywords.bat", "7_season_keywords.bat", "13_autofill_keywords.bat",
               "@google_key", "@pexels_key", "16_ai_image_test.bat"}


def is_cs() -> bool:
    try:
        from main import load_config
        return bool(load_config().get("cs", {}).get("enabled"))
    except Exception:
        return False


def is_broadcast() -> bool:
    try:
        from main import load_config
        c = load_config()
        return bool(c.get("shopping", {}).get("enabled") and c.get("broadcast", {}).get("enabled"))
    except Exception:
        return False


def is_shop() -> bool:
    try:
        from main import load_config
        return bool(load_config().get("shopping", {}).get("enabled"))
    except Exception:
        return False


def known_categories(rows: list[dict]) -> list[str]:
    cats = []
    try:
        cats = list(json.loads((ROOT / "categories.json").read_text(encoding="utf-8")).keys())
    except Exception:
        pass
    for r in rows:
        if r.get("category") and r["category"] not in cats:
            cats.append(r["category"])
    try:
        from main import load_config
        bc = bool(load_config().get("broadcast", {}).get("enabled"))
    except Exception:
        bc = False
    if is_shop() and bc:  # 방송·연예 블로그
        from shop_categories import BROADCAST_CATEGORIES
        return BROADCAST_CATEGORIES
    if is_shop():  # 쇼핑 블로그: 블로그 카테고리 순서 그대로 (예전 이름·지운 카테고리는 빼고)
        from shop_categories import RENAMED
        extra = [c for c in cats if c not in SHOP_CATEGORIES and c not in RENAMED and c not in ("가성비템",)]
        return SHOP_CATEGORIES + extra
    return cats or ["생활정보", "경제·재테크", "IT·AI", "연예·이슈 기록"]


class KeywordTab(ttk.Frame):
    COLS = (("keyword", "키워드", 220), ("memo", "메모 (직접 겪은 일·궁금한 점)", 360),
            ("category", "카테고리", 120), ("status", "상태", 170))

    def __init__(self, master):
        super().__init__(master, padding=10)
        from main import load_config, load_rows, save_rows
        self._load, self._save = load_rows, save_rows
        self.rows: list[dict] = []
        try:
            self.shop = bool(load_config().get("shopping", {}).get("enabled"))
        except Exception:
            self.shop = False
        cols = self.COLS + ((("link", "상품 링크", 200),) if self.shop else ())

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="상태가 빈 줄부터 차례로 글을 써요. 줄을 누르면 아래에서 고칠 수 있어요.").pack(side="left")
        self.only_todo = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="아직 안 쓴 것만 보기", variable=self.only_todo, command=self.refresh).pack(side="right")

        box = ttk.Frame(self)
        box.pack(fill="both", expand=True, pady=6)
        self.tree = ttk.Treeview(box, columns=[c for c, _, _ in cols], show="headings", height=14)
        for c, title, w in cols:
            self.tree.heading(c, text=title)
            self.tree.column(c, width=w, anchor="w")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        form = ttk.LabelFrame(self, text="키워드 넣기 / 고치기", padding=8)
        form.pack(fill="x")
        self.kw, self.memo, self.cat, self.link = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.info, self.style = tk.StringVar(), tk.StringVar()
        ttk.Label(form, text="키워드").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.kw, width=30).grid(row=0, column=1, sticky="we", padx=4)
        ttk.Label(form, text="카테고리").grid(row=0, column=2, sticky="w")
        self.cat_box = ttk.Combobox(form, textvariable=self.cat, width=18)
        self.cat_box.grid(row=0, column=3, sticky="w", padx=4)
        ttk.Label(form, text="메모").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(form, textvariable=self.memo, width=80).grid(row=1, column=1, columnspan=3, sticky="we", padx=4)
        if self.shop:
            ttk.Label(form, text="제휴 링크").grid(row=2, column=0, sticky="w", pady=4)
            ttk.Entry(form, textvariable=self.link, width=80).grid(row=2, column=1, columnspan=3, sticky="we", padx=4)
            ttk.Label(form, text="정보 링크").grid(row=3, column=0, sticky="w", pady=4)
            ttk.Entry(form, textvariable=self.info, width=60).grid(row=3, column=1, sticky="we", padx=4)
            ttk.Label(form, text="글 스타일").grid(row=3, column=2, sticky="w")
            ttk.Combobox(form, textvariable=self.style, width=18, state="readonly",
                         values=["", "후기형", "추천형", "비교형", "정보형"]).grid(row=3, column=3, sticky="w", padx=4)
            ttk.Label(form, text="제휴 링크 = 쇼핑커넥트 링크(수익). 정보 링크 = 스마트스토어 상품 주소(상품명·사진·설명을 읽어 옴, 비우면 제휴 링크로 시도).\n"
                                 "후기형은 메모에 직접 써 본 경험이 있을 때만 써요. 키워드를 비우면 상품명으로 자동으로 정해요.",
                      foreground="#777").grid(row=5, column=1, columnspan=3, sticky="w")
        form.columnconfigure(1, weight=1)
        btns = ttk.Frame(form)
        btns.grid(row=4, column=0, columnspan=4, sticky="e", pady=(6, 0))
        if self.shop:
            ttk.Button(btns, text="링크 여러 개 한 번에", command=self.bulk_add).pack(side="left", padx=3)
        else:
            ttk.Button(btns, text="키워드 여러 개 한 번에", command=self.bulk_keywords).pack(side="left", padx=3)
        ttk.Button(btns, text="새로 추가", command=self.add).pack(side="left", padx=3)
        ttk.Button(btns, text="선택한 줄 고치기", command=self.update_row).pack(side="left", padx=3)
        ttk.Button(btns, text="다시 쓰게 하기 (상태 비우기)", command=self.reset_status).pack(side="left", padx=3)
        ttk.Button(btns, text="선택한 줄 지우기", command=self.delete).pack(side="left", padx=3)
        ttk.Button(btns, text="안 맞는 키워드 정리", command=self.prune).pack(side="left", padx=3)
        ttk.Button(btns, text="새로 고침", command=self.reload).pack(side="left", padx=3)
        self.reload()

    def reload(self):
        try:
            self.rows = self._load()
        except FileNotFoundError:
            self.rows = []
        except Exception as e:
            messagebox.showerror("읽기 실패", f"keywords.csv 를 읽지 못했어요.\n{e}")
            self.rows = []
        self.dedupe()
        self.cat_box["values"] = known_categories(self.rows)
        self.refresh()

    def dedupe(self):
        """똑같은 키워드가 두 줄 이상이면 한 줄만 남긴다 (아직 안 쓴 줄을 남긴다. 상품 링크가 다른 쇼핑 줄은 그대로)"""
        keep, seen, dropped = [], {}, 0
        for r in self.rows:
            k = (r["keyword"].replace(" ", ""), r.get("link", ""))
            if r["keyword"] == AUTO_KEYWORD or k not in seen:
                seen[k] = len(keep)
                keep.append(r)
                continue
            dropped += 1
            old = keep[seen[k]]
            if old["status"].strip() and not r["status"].strip():  # 쓴 줄과 안 쓴 줄이 겹치면 안 쓴 줄을 남긴다
                keep[seen[k]] = {**r, "memo": r["memo"] or old["memo"], "category": r["category"] or old["category"]}
        if dropped:
            self.rows = keep
            if self.save():
                messagebox.showinfo("정리", f"똑같은 키워드 {dropped}줄을 하나로 합쳤어요.")

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(self.rows):
            if self.only_todo.get() and r["status"].strip():
                continue
            self.tree.insert("", "end", iid=str(i), values=(r["keyword"], r["memo"], r["category"], r["status"], r.get("link", "")))

    def selected(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def on_select(self, _=None):
        i = self.selected()
        if i is not None:
            r = self.rows[i]
            self.kw.set(r["keyword"])
            self.memo.set(r["memo"])
            self.link.set(r.get("link", ""))
            self.info.set(r.get("info_link", ""))
            self.style.set(r.get("style", ""))
            self.cat.set(r["category"])

    def save(self):
        try:
            self._save(self.rows)
        except PermissionError:
            messagebox.showerror("저장 실패", "keywords.csv 가 엑셀이나 메모장에 열려 있으면 닫고 다시 해 주세요.")
            return False
        self.refresh()
        return True

    def add(self):
        kw = self.kw.get().strip()
        if "\n" in kw:  # 키워드 칸에 여러 줄을 붙여 넣으면 줄마다 하나씩 넣는다
            have = {r["keyword"].replace(" ", "") for r in self.rows}
            kws = [k.strip() for k in kw.splitlines() if k.strip() and k.strip().replace(" ", "") not in have]
            for k in dict.fromkeys(kws):
                self.rows.append({"keyword": k, "memo": "", "status": "", "category": self.cat.get().strip()})
            if kws and self.save():
                self.kw.set("")
                messagebox.showinfo("추가", f"{len(set(kws))}개를 한 줄씩 넣었어요.")
            return
        if not kw and self.shop and (self.info.get().strip() or self.link.get().strip()):
            kw = AUTO_KEYWORD
        if not kw:
            messagebox.showinfo("키워드", "키워드를 적어 주세요.")
            return
        if kw != AUTO_KEYWORD and any(r["keyword"].replace(" ", "") == kw.replace(" ", "") for r in self.rows):
            if not messagebox.askyesno("이미 있음", f"'{kw}' 은(는) 이미 목록에 있어요. 그래도 추가할까요?"):
                return
        self.rows.append({"keyword": kw, "memo": self.memo.get().strip(), "status": "",
                          "category": self.cat.get().strip(), "link": self.link.get().strip(),
                          "info_link": self.info.get().strip(), "style": self.style.get().strip()})
        if self.save():
            self.kw.set("")
            self.memo.set("")
            self.link.set("")

    def update_row(self):
        i = self.selected()
        if i is None:
            messagebox.showinfo("선택", "위 표에서 고칠 줄을 먼저 눌러 주세요.")
            return
        self.rows[i].update(keyword=self.kw.get().strip(), memo=self.memo.get().strip(), category=self.cat.get().strip(),
                            link=self.link.get().strip(), info_link=self.info.get().strip(), style=self.style.get().strip())
        self.save()

    def reset_status(self):
        i = self.selected()
        if i is not None:
            self.rows[i]["status"] = ""
            self.save()

    def prune(self):
        """아직 안 쓴 줄 중 가사·음원·연예·사람 이슈 키워드, 큰 키워드를 한 번에 지운다 (메모를 적은 줄은 남긴다)"""
        from evergreen_keywords import ISSUE_WORDS
        from trending_keywords import LYRICS
        bad = [r for r in self.rows if not r["status"].strip() and not r["memo"].strip()
               and (LYRICS.search(r["keyword"]) or ISSUE_WORDS.search(r["keyword"]) or "연예" in r["category"])]
        if not bad:
            messagebox.showinfo("정리", "지울 키워드가 없어요.")
            return
        names = ", ".join(r["keyword"] for r in bad[:15]) + (" ..." if len(bad) > 15 else "")
        if messagebox.askyesno("정리", f"아직 안 쓴 키워드 중 {len(bad)}개를 지울까요?\n(가사·음원, 연예·사람 이슈 / 메모 적은 줄은 남겨요)\n\n{names}"):
            self.rows = [r for r in self.rows if r not in bad]
            self.save()

    def bulk_keywords(self):
        """키워드 여러 개를 한 줄에 하나씩 붙여 넣어 한 번에 추가 (줄마다: 키워드 [| 메모])"""
        win = tk.Toplevel(self)
        win.title("키워드 여러 개 한 번에 넣기")
        win.transient(self.winfo_toplevel())
        ttk.Label(win, text="한 줄에 키워드 하나. 메모를 같이 넣으려면 키워드 뒤에 | 를 쓰고 이어서 쓰세요.\n"
                            "붙여넣기: Ctrl+V 또는 마우스 오른쪽 클릭 → 붙여넣기. 이미 목록에 있는 키워드는 건너뛰어요.").pack(anchor="w", padx=10, pady=6)
        box = tk.Text(win, width=80, height=16)
        box.pack(padx=10)
        box.bind("<Control-KeyPress>", clip_key)
        menu = tk.Menu(win, tearoff=0)
        menu.add_command(label="붙여넣기", command=lambda: box.event_generate("<<Paste>>"))
        menu.add_command(label="모두 지우기", command=lambda: box.delete("1.0", "end"))
        box.bind("<Button-3>", lambda e: (box.focus_set(), menu.tk_popup(e.x_root, e.y_root)))
        box.focus_set()
        opt = ttk.Frame(win)
        opt.pack(fill="x", padx=10, pady=6)
        cat = tk.StringVar(value=self.cat.get())
        ttk.Label(opt, text="카테고리").pack(side="left")
        ttk.Combobox(opt, textvariable=cat, values=known_categories(self.rows), width=18).pack(side="left", padx=4)

        def ok():
            have = {r["keyword"].replace(" ", "") for r in self.rows}
            n = skip = 0
            for line in box.get("1.0", "end").splitlines():
                kw, _, memo = line.partition("|")
                kw = re.sub(r"^\s*(\d+[.)]|[-•·*])\s*", "", kw).strip()  # 앞에 붙은 번호·점은 뗀다
                if not kw:
                    continue
                if kw.replace(" ", "") in have:
                    skip += 1
                    continue
                self.rows.append({"keyword": kw, "memo": memo.strip(), "status": "", "category": cat.get().strip()})
                have.add(kw.replace(" ", ""))
                n += 1
            if n and self.save():
                messagebox.showinfo("추가", f"{n}개를 넣었어요." + (f" (이미 있던 {skip}개는 건너뜀)" if skip else ""))
            elif skip:
                messagebox.showinfo("추가", f"모두 이미 목록에 있어요 ({skip}개).")
            win.destroy()
        ttk.Button(win, text="넣기", command=ok).pack(pady=(0, 10))

    def bulk_add(self):
        """링크 여러 개를 한 줄에 하나씩 붙여 넣어 한 번에 추가 (줄마다: 제휴링크 [정보링크])"""
        win = tk.Toplevel(self)
        win.title("링크 여러 개 한 번에 넣기")
        win.transient(self.winfo_toplevel())
        ttk.Label(win, text="한 줄에 상품 하나: 제휴 링크 (띄우고 정보 링크를 같이 써도 돼요)\n"
                            "키워드는 상품 페이지를 읽어 상품명으로 자동으로 정해요. 하루 글 수 설정만큼 차례로 써요.").pack(anchor="w", padx=10, pady=6)
        box = tk.Text(win, width=90, height=14)
        box.pack(padx=10)
        box.bind("<Control-KeyPress>", clip_key)
        opt = ttk.Frame(win)
        opt.pack(fill="x", padx=10, pady=6)
        cat, style = tk.StringVar(value=self.cat.get()), tk.StringVar(value="추천형")
        ttk.Label(opt, text="카테고리").pack(side="left")
        ttk.Combobox(opt, textvariable=cat, values=known_categories(self.rows), width=16).pack(side="left", padx=4)
        ttk.Label(opt, text="글 스타일").pack(side="left", padx=(12, 0))
        ttk.Combobox(opt, textvariable=style, values=["추천형", "비교형", "정보형"], width=10, state="readonly").pack(side="left", padx=4)

        def ok():
            n = 0
            for line in box.get("1.0", "end").splitlines():
                urls = [u for u in line.split() if u.startswith("http")]
                if not urls:
                    continue
                self.rows.append({"keyword": AUTO_KEYWORD, "memo": "", "status": "", "category": cat.get().strip(),
                                  "link": urls[0], "info_link": urls[1] if len(urls) > 1 else "", "style": style.get()})
                n += 1
            if n and self.save():
                messagebox.showinfo("추가", f"{n}개를 넣었어요. 글쓰기를 누를 때마다 차례로 써요.")
            win.destroy()
        ttk.Button(win, text="넣기", command=ok).pack(pady=(0, 10))

    def delete(self):
        i = self.selected()
        if i is not None and messagebox.askyesno("지우기", f"'{self.rows[i]['keyword']}' 줄을 지울까요?"):
            del self.rows[i]
            self.save()


# ── 글자 색 ──────────────────────────────────────────────────────

def read_style() -> dict:
    import tomllib
    try:
        return tomllib.loads(CONFIG.read_text(encoding="utf-8")).get("style", {})
    except Exception:
        return {}


def write_style_value(key: str, value: str) -> None:
    """config.toml 의 [style] 아래 key 줄만 바꾼다 (없으면 [style] 바로 아래에 넣는다). 다른 줄·설명은 그대로."""
    text = CONFIG.read_text(encoding="utf-8")
    line = f'{key} = "{value}"'
    sec = re.search(r"(?m)^\[style\][^\n]*\n", text)
    if not sec:
        text = text.rstrip("\n") + f"\n\n[style]\n{line}\n"
    else:
        end = re.search(r"(?m)^\[", text[sec.end():])
        body_end = sec.end() + (end.start() if end else len(text) - sec.end())
        body = text[sec.end():body_end]
        pat = re.compile(rf'(?m)^{re.escape(key)}\s*=\s*"[^"]*"')
        body = pat.sub(line, body, count=1) if pat.search(body) else line + "\n" + body
        text = text[:sec.end()] + body + text[body_end:]
    CONFIG.write_text(text, encoding="utf-8")


class ColorTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=14)
        ttk.Label(self, text="색 상자를 눌러 고르면 바로 저장돼요. 다음 글부터 그 색으로 써요.").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        style = read_style()
        self.swatches = {}
        for n, (key, label, default) in enumerate(STYLE_KEYS, 1):
            value = style.get(key) or (style.get("heading_color") if key == "quote_color" else None) or default
            ttk.Label(self, text=label, width=22).grid(row=n, column=0, sticky="w", pady=4)
            sw = tk.Label(self, text=value, width=12, bg=value, fg=self._ink(value), relief="groove", cursor="hand2")
            sw.grid(row=n, column=1, sticky="w")
            sw.bind("<Button-1>", lambda _e, k=key: self.pick(k))
            self.swatches[key] = sw
        self.note = ttk.Label(self, foreground="#666", justify="left")
        self.note.grid(row=len(STYLE_KEYS) + 1, column=0, columnspan=3, sticky="w", pady=(12, 0))
        self.refresh_note()

    @staticmethod
    def palette() -> list[str]:
        try:
            return json.loads((ROOT / "palette.json").read_text(encoding="utf-8"))
        except Exception:
            return []

    def refresh_note(self):
        pal = self.palette()
        if not pal:
            self.note.configure(text="글을 한 번 쓰면 네이버 글자색 목록을 읽어 와서, 다음부터는 그 색들 중에서 고르게 돼요.\n"
                                     "(네이버 목록에 없는 색은 가장 비슷한 색으로 들어가요)")
            return
        off = [lbl for key, lbl, _ in STYLE_KEYS if self.swatches[key].cget("text").lower() not in pal]
        self.note.configure(text="네이버 글자색 목록에 있는 색만 정확히 들어가요."
                                 + (f"\n⚠ 목록에 없는 색: {', '.join(off)} → 가장 비슷한 색으로 들어가요. 다시 골라 주세요." if off else ""))

    @staticmethod
    def _ink(hex_color: str) -> str:
        try:
            r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
            return "#000" if (r * 299 + g * 587 + b * 114) / 1000 > 140 else "#fff"
        except Exception:
            return "#000"

    def pick(self, key: str):
        sw = self.swatches[key]
        pal = self.palette()
        if pal:
            hx = self.pick_from_palette(pal, sw.cget("text"))
        else:
            _, hx = colorchooser.askcolor(color=sw.cget("text"), title="색 고르기")
        if not hx:
            return
        try:
            write_style_value(key, hx.lower())
        except PermissionError:
            messagebox.showerror("저장 실패", "config.toml 이 다른 프로그램에 열려 있으면 닫고 다시 해 주세요.")
            return
        sw.configure(text=hx.lower(), bg=hx, fg=self._ink(hx))
        self.refresh_note()

    def pick_from_palette(self, pal: list[str], current: str) -> str:
        """네이버 글자색 목록과 같은 색 칸을 보여 주고 하나를 고르게 한다"""
        win = tk.Toplevel(self)
        win.title("네이버 글자색 목록에서 고르기")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        chosen = {"v": ""}
        cols = 10
        for i, c in enumerate(pal):
            b = tk.Button(win, bg=c, activebackground=c, width=3, height=1, cursor="hand2",
                          relief="sunken" if c == current.lower() else "raised", bd=3 if c == current.lower() else 1,
                          command=lambda v=c: (chosen.update(v=v), win.destroy()))
            b.grid(row=i // cols, column=i % cols, padx=2, pady=2)
        ttk.Label(win, text="칸을 누르면 바로 저장돼요.", foreground="#666").grid(
            row=len(pal) // cols + 1, column=0, columnspan=cols, pady=6)
        win.wait_window()
        return chosen["v"]


# ── 창 ──────────────────────────────────────────────────────────

CLIP_KEYS = {86: "<<Paste>>", 67: "<<Copy>>", 88: "<<Cut>>"}  # V, C, X (윈도우 키 위치 번호)


def clip_key(e):
    """Ctrl+키: 한글 입력 상태라 글자가 v·c·x 가 아니어도 키 위치로 붙여넣기·복사·잘라내기"""
    ev = CLIP_KEYS.get(e.keycode)
    if ev and str(e.keysym).lower() not in ("v", "c", "x"):  # 영문 상태는 원래대로 동작
        e.widget.event_generate(ev)
        return "break"
    if e.keycode == 65:  # Ctrl+A 모두 선택
        try:
            e.widget.select_range(0, "end")
            e.widget.icursor("end")
        except Exception:
            pass
        return "break"
    return None


def enable_clipboard(root: tk.Tk) -> None:
    """입력 칸에서 복사·붙여넣기가 늘 되게 한다.
    - 한글 입력 상태에서는 Ctrl+V 가 'Ctrl+ㅍ' 로 들어가 붙여넣기가 안 되므로 키 위치(keycode)로 잡는다
    - 마우스 오른쪽 클릭 메뉴(잘라내기·복사·붙여넣기·모두 선택)를 붙인다"""
    on_ctrl = clip_key
    menu = tk.Menu(root, tearoff=0)
    target = {"w": None}
    for label, ev in (("잘라내기", "<<Cut>>"), ("복사", "<<Copy>>"), ("붙여넣기", "<<Paste>>")):
        menu.add_command(label=label, command=lambda ev=ev: target["w"] and target["w"].event_generate(ev))
    menu.add_command(label="모두 선택", command=lambda: target["w"] and target["w"].select_range(0, "end"))

    def on_right(e):
        target["w"] = e.widget
        e.widget.focus_set()
        menu.tk_popup(e.x_root, e.y_root)

    root.bind_class("Text", "<Control-KeyPress>", on_ctrl, add="+")
    for cls in ("TEntry", "Entry", "TCombobox"):
        root.bind_class(cls, "<Control-KeyPress>", on_ctrl, add="+")
        root.bind_class(cls, "<Button-3>", on_right, add="+")


def main():
    try:  # 메인 폴더를 업데이트했으면 쇼핑 블로그 폴더에도 자동으로 같은 버전을 넣는다
        from make_shop_copy import sync_shop
        msg = sync_shop()
    except Exception as e:
        msg = f"쇼핑 블로그 폴더 맞추기 실패: {e}"
    root = tk.Tk()
    enable_clipboard(root)
    if msg:
        root.after(500, lambda: messagebox.showinfo("업데이트", msg))
    try:
        from main import load_config
        name = load_config().get("naver", {}).get("blog_name", "")
    except Exception:
        name = ""
    try:  # 바탕화면에 '클립 올리기' 바로가기 (없을 때 한 번)
        import threading
        from shortcut import ensure_clip_shortcut
        threading.Thread(target=ensure_clip_shortcut, args=(name,), daemon=True).start()
    except Exception:
        pass
    from version import VERSION
    root.title(f"{name or '네이버 블로그'} 자동화  (버전 {VERSION})")
    # 화면 높이에 맞춰 창을 키운다 (버튼이 많아져도 아래가 잘리지 않게. 그래도 넘치면 스크롤)
    sh = root.winfo_screenheight()
    root.geometry(f"960x{max(560, min(900, sh - 110))}+40+20")
    try:
        ttk.Style().theme_use("vista" if os.name == "nt" else "clam")
    except Exception:
        pass

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=8, pady=8)

    # 실행 탭: 버튼이 창보다 길면 마우스 휠·오른쪽 막대로 내려 볼 수 있게
    outer = ttk.Frame(nb)
    nb.add(outer, text="  실행  ")
    canvas = tk.Canvas(outer, highlightthickness=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    run = ttk.Frame(canvas, padding=12)
    win = canvas.create_window((0, 0), window=run, anchor="nw")
    run.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))

    def _wheel(e):
        if nb.select() == str(outer) and run.winfo_height() > canvas.winfo_height():
            canvas.yview_scroll(-1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1, "units")
    root.bind_all("<MouseWheel>", _wheel, add="+")
    root.bind_all("<Button-4>", _wheel, add="+")
    root.bind_all("<Button-5>", _wheel, add="+")
    shop = is_shop()
    cs = is_cs()
    for col, (group, items) in enumerate(BUTTONS):
        if shop:  # 쇼핑 블로그는 이슈·정보 키워드 찾기 버튼을 숨긴다 (방송·연예 블로그는 지금 뜨는 키워드·자동 채우기를 쓴다)
            hidden = SHOP_HIDDEN - ({"11_trending_keywords.bat", "13_autofill_keywords.bat", "30_recurring_keywords.bat"}
                                    if is_broadcast() else set())
            items = [it for it in items if it[1] not in hidden]
        else:
            items = [it for it in items if it[1] != "15_find_products.bat"]
        if cs:  # 고객센터 블로그는 이슈·계절 키워드를 쓰지 않는다
            items = [it for it in items if it[1] not in ("11_trending_keywords.bat", "7_season_keywords.bat", "21_news_keywords.bat")]
        lf = ttk.LabelFrame(run, text=group, padding=10)
        lf.grid(row=0, column=col, sticky="nsew", padx=6)
        run.columnconfigure(col, weight=1)
        for label, bat, tip in items:
            cmd = {"@google_key": save_google_key, "@pexels_key": save_pexels_key, "@clip_folder": open_clip_folder,
                   "@clip_kakao": clip_to_kakao, "@hit_title": save_hit_title,
                   "@gcp_tts_key": save_gcp_tts_key}.get(bat) or (lambda b=bat: run_bat(b))
            ttk.Button(lf, text=label, command=cmd).pack(fill="x", pady=(6, 0))
            ttk.Label(lf, text=tip, foreground="#777", wraplength=250).pack(fill="x")
    bottom = ttk.Frame(run)
    bottom.grid(row=1, column=0, columnspan=3, sticky="w", pady=16, padx=6)
    ttk.Button(bottom, text="output 폴더 열기", command=lambda: open_path(ROOT / "output")).pack(side="left", padx=3)
    ttk.Button(bottom, text="설정 파일(config.toml) 열기", command=lambda: open_path(CONFIG)).pack(side="left", padx=3)
    ttk.Label(run, text="버튼을 누르면 검은 창이 새로 떠요. 거기서 번호 입력·엔터를 하면 되고, 끝나면 창을 닫아도 돼요.",
              foreground="#555").grid(row=2, column=0, columnspan=3, sticky="w", padx=6)

    kw_tab = KeywordTab(nb)
    nb.add(kw_tab, text="  키워드 목록  ")
    nb.add(ColorTab(nb), text="  글자 색  ")
    # 키워드 찾기 창에서 넣은 것이 보이도록, 탭을 열 때마다 다시 읽는다
    nb.bind("<<NotebookTabChanged>>", lambda _e: kw_tab.reload() if nb.select() == str(kw_tab) else None)
    root.mainloop()


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    main()
