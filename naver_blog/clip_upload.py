"""네이버 클립을 PC 웹(클립 크리에이터)으로 반자동 업로드 (24_clip_upload.bat / 창의 [클립 PC로 올리기]).

'클립_올리기' 폴더의 영상 하나를 골라 clipcreators.naver.com 업로드 화면을 열고
영상 파일·설명·해시태그·커버를 채워 둔다. [등록]은 누르지 않는다 — 사람이 영상을 보고 직접 누른다.
(클립은 올리는 즉시 공개되므로 마지막 확인은 사람이 한다)
화면 모양이 바뀌어 못 채운 칸은 그대로 두고, 무엇을 봤는지 output/clip_upload.txt 에 남긴다.
"""

import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
UPLOAD = ROOT / "클립_올리기"
URL = "https://clipcreators.naver.com"
LOG = ROOT / "output" / "clip_upload.txt"

# 보이는 버튼·메뉴를 글자로 찾아 표시한다 (클릭은 Playwright 로)
MARK = r"""(words) => {
    document.querySelectorAll("[data-cu-pick]").forEach(e => e.removeAttribute("data-cu-pick"));
    const vis = e => e.getClientRects().length > 0 && !e.disabled;
    const items = [...document.querySelectorAll("button, a, [role=button], [role=menuitem], li, label")].filter(vis);
    for (const w of words) {
        const want = w.replace(/\s+/g, "");
        const el = items.find(e => (e.innerText || e.getAttribute("aria-label") || "").replace(/\s+/g, "") === want)
            || items.find(e => (e.innerText || e.getAttribute("aria-label") || "").replace(/\s+/g, "").includes(want)
                               && (e.innerText || "").length < 30);
        if (el) { el.setAttribute("data-cu-pick", "1"); return (el.innerText || w).trim().slice(0, 20); }
    }
    return "";
}"""

# 화면에 보이는 입력 칸·버튼 모양 (기록용)
DUMP = r"""() => [...document.querySelectorAll("input, textarea, select, button, [contenteditable=true], label")]
    .filter(e => e.getClientRects().length > 0 || e.type === "file")
    .slice(0, 80).map(e => [e.tagName, e.type || "", e.getAttribute("accept") || "", e.getAttribute("placeholder") || "",
        (e.className || "").toString().slice(0, 40), (e.innerText || e.getAttribute("aria-label") || "").trim().slice(0, 25)].join(" | "))
    .join("\n")"""


def pick_clip(arg: str = "") -> Path | None:
    vids = sorted(UPLOAD.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True) if UPLOAD.exists() else []
    if not vids:
        return None
    if arg:
        hit = [v for v in vids if arg in v.stem]
        return hit[0] if hit else None
    print("올릴 클립을 고르세요:")
    for i, v in enumerate(vids[:15], 1):
        print(f"  {i:2}. {v.stem}")
    ans = input("번호 (엔터 = 1번): ").strip() or "1"
    return vids[int(ans) - 1] if ans.isdigit() and 1 <= int(ans) <= min(15, len(vids)) else None


LIMIT = 300  # 클립 설명 칸 글자 수 한도 (해시태그도 이 안에 쓴다 — 따로 해시태그 칸이 없다)

SWITCH = r"""(pat) => {
    // 글자(pat) 옆의 켜기/끄기 스위치를 찾아 표시한다. 이미 켜져 있으면 "on"
    // 눈에 보이는 토글을 누른다 (숨은 체크박스를 누르면 화면의 스위치는 그대로라 '켬'이라 해도 꺼져 있었다)
    document.querySelectorAll("[data-cu-ai]").forEach(e => e.removeAttribute("data-cu-ai"));
    const shown = e => e && e.getClientRects().length && e.offsetWidth > 4 && e.offsetHeight > 4
                       && getComputedStyle(e).visibility !== "hidden" && getComputedStyle(e).opacity !== "0";
    const hits = [...document.querySelectorAll("*")].filter(e => e.children.length <= 3 && shown(e) &&
        new RegExp(pat).test((e.innerText || "").trim()));
    hits.sort((a, b) => (a.innerText || "").length - (b.innerText || "").length);
    const label = hits[0];
    if (!label) return "";
    const SEL = "[role=switch], button[aria-pressed], button[aria-checked], input[type=checkbox], [class*=switch], [class*=toggle], [class*=Switch], [class*=Toggle]";
    let box = label;
    for (let i = 0; i < 8 && box; i++, box = box.parentElement) {
        const all = [...box.querySelectorAll(SEL)];
        if (!all.length) continue;
        // 눈에 보이는 것 → 그 안·주변의 진짜 상태(체크박스·aria)
        let sw = all.find(shown) || all.find(e => e.closest("label") && shown(e.closest("label")));
        if (sw && !shown(sw) && sw.closest("label")) sw = sw.closest("label");
        if (!sw) continue;
        const inp = sw.matches("input") ? sw : (sw.querySelector("input[type=checkbox]") || (sw.closest("label") || sw).querySelector("input[type=checkbox]")
                    || box.querySelector("input[type=checkbox]"));
        const aria = sw.matches("[aria-checked],[aria-pressed]") ? sw : sw.querySelector("[aria-checked],[aria-pressed]");
        let on = null;
        if (inp) on = inp.checked;
        else if (aria) on = aria.getAttribute("aria-checked") === "true" || aria.getAttribute("aria-pressed") === "true";
        if (on === true) return "on";
        sw.setAttribute("data-cu-ai", "1");
        return on === null ? "found-blind" : "found";
    }
    return "";
}"""


CAT_FILE = ROOT / "output" / "clip_category.json"  # 이 블로그에서 고른 클립 카테고리 (다음부터 자동으로)

# 드롭다운을 열기 전후로 보이는 글자를 비교해 '새로 나타난 선택지'를 찾는다
SNAP = r"""() => { window.__cuSeen = new Set([...document.querySelectorAll("li, button, a, span, div, [role=option]")]
    .filter(e => e.getClientRects().length && e.children.length === 0)); return true; }"""
NEW_OPTIONS = r"""() => [...document.querySelectorAll("li, button, a, span, div, [role=option]")]
    .filter(e => e.getClientRects().length && e.children.length === 0 && !(window.__cuSeen || new Set()).has(e))
    .map(e => (e.innerText || "").trim()).filter(t => t && t.length <= 20)"""
PICK_TEXT = r"""(t) => {
    document.querySelectorAll("[data-cu-opt]").forEach(e => e.removeAttribute("data-cu-opt"));
    const el = [...document.querySelectorAll("li, button, a, span, div, [role=option]")]
        .find(e => e.getClientRects().length && e.children.length === 0 && (e.innerText || "").trim() === t
                   && !(window.__cuSeen || new Set()).has(e));
    if (!el) return false;
    el.setAttribute("data-cu-opt", "1"); return true;
}"""
# 블로그 글 고르기 창: 제목이 맞는 카드의 [선택] 버튼
PICK_POST = r"""(want) => {
    // 블로그 글 고르기 창: 제목이 맞는 글의 [선택] 버튼. 버튼마다 '그 글 한 장'(선택 버튼이 하나뿐인 칸)만 보고 판단한다
    // (넓게 올라가면 여러 글이 든 목록 전체를 보게 되어 엉뚱한 첫 글을 고른다)
    document.querySelectorAll("[data-cu-post]").forEach(e => e.removeAttribute("data-cu-post"));
    const norm = s => (s || "").replace(/<[^>]+>/g, "").replace(/[^0-9A-Za-z가-힣]/g, "");
    const w = norm(want).slice(0, 14);
    const isBtn = b => (b.innerText || "").trim() === "선택" && b.getClientRects().length;
    for (const b of [...document.querySelectorAll("button")].filter(isBtn)) {
        let card = b;
        while (card.parentElement && [...card.parentElement.querySelectorAll("button")].filter(isBtn).length === 1) {
            card = card.parentElement;
            if (norm(card.innerText).includes(w)) { b.setAttribute("data-cu-post", "1");
                return (card.innerText || "").split("\n").find(t => norm(t).length > 4)?.slice(0, 40) || ""; }
        }
    }
    return "";
}"""


def compose(body: str, tags: list[str], limit: int = LIMIT, tail: str = "") -> str:
    """설명 + (tail) + 해시태그를 한도 안에서. 본문이 길면 문장 단위로 줄이고(tail 은 꼭 남긴다), 해시태그는 들어가는 만큼"""
    if tail:
        limit -= len(tail) + 1
    tag_line = ""
    for t in tags:
        if len(tag_line) + len(t) + 2 > 80:
            break
        tag_line += ("" if not tag_line else " ") + "#" + t
    room = limit - len(tag_line) - 2
    if len(body) > room:
        cut = body[:room]
        end = max(cut.rfind(". "), cut.rfind("요."), cut.rfind("\n"))
        body = (cut[:end + 2] if end > room // 2 else cut).rstrip()
    return (body + ("\n" + tail if tail else "") + ("\n\n" + tag_line if tag_line else "")).strip()[:limit + (len(tail) + 1 if tail else 0)]


def read_caption(video: Path) -> tuple[str, list[str]]:
    """(설명, 해시태그 목록). 설명_해시태그.txt = 제목 / 빈 줄 / 설명 / 빈 줄 / #태그들"""
    f = video.with_name(video.stem + "_설명.txt")
    if not f.exists():
        return "", []
    text = f.read_text(encoding="utf-8").strip()
    tags = re.findall(r"#([^\s#]+)", text)
    body = re.sub(r"(?m)^\s*(#[^\s#]+\s*)+$", "", text).strip()
    return body, tags


def upload(video: Path) -> None:
    from playwright.sync_api import sync_playwright
    from login import STATE_PATH
    class Log(list):  # 적을 때마다 검은 창에도 바로 보여 준다 (멈춘 것처럼 보이지 않게)
        def append(self, x):
            print(f"  · {x}", flush=True)
            super().append(x)
    log: list[str] = Log([f"영상: {video.name}"])
    print(f"이 영상 목소리: {clip_voice(video)}", flush=True)
    print("자동으로 채우는 중이에요. 끝났다고 나올 때까지 화면을 누르지 말고 기다려 주세요 (1~2분).", flush=True)
    body, tags = read_caption(video)
    tail = ""
    if shop_info(video):  # 쇼핑커넥트 영상: 맨 앞에 짧게 [광고] (목록에 보이는 첫 줄은 내용이 보이게), 자세한 안내는 끝에
        body = "[광고] " + body
        tail = "※ 쇼핑커넥트 활동으로 판매 시 수수료를 받을 수 있어요."
    desc = compose(body, tags, tail=tail)
    cover = video.with_name(video.stem + "_표지.jpg")

    def save_log(page=None):
        LOG.parent.mkdir(exist_ok=True)
        dump = ""
        if page:
            for fr in page.frames:
                try:
                    dump += fr.evaluate(DUMP) + "\n"
                except Exception:
                    pass
        LOG.write_text("\n".join(log) + "\n\n[화면에 보인 칸·버튼]\n" + dump, encoding="utf-8")

    def click(page, words: list[str], what: str, timeout: float = 15) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            for fr in page.frames:
                try:
                    got = fr.evaluate(MARK, words)
                except Exception:
                    got = ""
                if got:
                    fr.locator("[data-cu-pick]").first.click()
                    log.append(f"{what}: '{got}' 누름")
                    return True
            page.wait_for_timeout(700)
        log.append(f"{what}: 버튼을 못 찾음 ({', '.join(words)})")
        return False

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(storage_state=str(STATE_PATH) if STATE_PATH.exists() else None, locale="ko-KR",
                                  viewport={"width": 1400, "height": 900})
        page = ctx.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
        if "nid.naver.com" in page.url:
            print("네이버 로그인 화면이 떴어요. 이 창에서 로그인해 주세요 (로그인하면 자동으로 이어져요).")
            page.wait_for_url(lambda u: "nid.naver.com" not in u, timeout=300000)
            page.wait_for_timeout(3000)
        # 로그인은 됐는데 '먼저 클립 프로필을 만들어주세요' 가 뜨면: 이 폴더에 저장된 로그인이 클립 채널이 없는 아이디다.
        # [프로필 만들기]를 대신 누르면 엉뚱한 아이디에 새 채널이 생기므로 멈추고 알려 준다
        try:
            no_profile = "/signup" in page.url or page.get_by_text("클립 프로필을 만들어").count() > 0
        except Exception:
            no_profile = "/signup" in page.url
        if no_profile:
            log.append(f"클립 프로필 없음 화면: {page.url}")
            save_log(page)
            print("⚠ 클립 화면이 '먼저 클립 프로필을 만들어주세요' 라고 해요. [프로필 만들기]는 누르지 마세요.")
            print("  이 폴더 프로그램에 저장된 네이버 로그인이 클립 채널이 있는 아이디와 달라요 (또는 로그인이 반쯤 풀렸어요).")
            print("  → 이 폴더의 2_login.bat 을 눌러 이 블로그 아이디로 다시 로그인한 뒤 다시 해 주세요.")
            input("  창을 닫으려면 엔터...")
            browser.close()
            return

        # 1) 업로드 → 동영상 업로드 → 파일 넣기
        put = False
        if click(page, ["업로드", "+ 업로드"], "업로드 버튼"):
            page.wait_for_timeout(1200)
            try:
                with page.expect_file_chooser(timeout=8000) as fc:
                    click(page, ["동영상 업로드", "동영상"], "동영상 업로드", timeout=6)
                fc.value.set_files(str(video))
                put = True
                log.append("파일 고르는 창으로 영상 넣음")
            except Exception:
                page.wait_for_timeout(1500)
                for fr in page.frames:  # 파일 고르는 창 대신 숨은 파일 칸이 있으면 바로 넣는다
                    inp = fr.locator("input[type=file]")
                    for k in range(inp.count()):
                        acc = (inp.nth(k).get_attribute("accept") or "").lower()
                        if acc and "video" not in acc and "mp4" not in acc:
                            continue
                        try:
                            inp.nth(k).set_input_files(str(video))
                            put = True
                            log.append(f"파일 칸에 영상 넣음 (accept={acc or '없음'})")
                            break
                        except Exception as e:
                            log.append(f"파일 칸 실패: {str(e).splitlines()[0][:60]}")
                    if put:
                        break
        if not put:
            log.append("영상을 넣지 못했어요")
            save_log(page)
            print("⚠ 영상을 자동으로 넣지 못했어요. 열린 화면에서 [업로드 → 동영상 업로드]로 직접 고르세요.")
            print(f"  영상 위치: {video}")
        else:
            print("영상을 넣었어요. 올라가는 동안 설명·해시태그를 채워요...")
            page.wait_for_timeout(5000)

        # 2) 설명 (제목·설명), 3) 해시태그, 4) 커버
        filled = False
        for _ in range(30):
            for fr in page.frames:
                box = fr.locator("textarea, [contenteditable=true]")
                for k in range(box.count()):
                    b = box.nth(k)
                    try:
                        if not b.is_visible():
                            continue
                        ph = (b.get_attribute("placeholder") or "") + (b.get_attribute("aria-label") or "")
                        if re.search(r"태그|댓글|검색", ph):
                            continue
                        b.click()
                        if b.evaluate("e => e.tagName") == "TEXTAREA":
                            b.fill(desc)
                            if not b.input_value().strip():  # 화면이 fill 을 못 받으면 키보드로
                                page.keyboard.insert_text(desc)
                            got = len(b.input_value())
                        else:
                            page.keyboard.insert_text(desc)
                            got = len(b.inner_text())
                        filled = got > 0
                        log.append(f"설명 넣음 {got}자 / 한도 {LIMIT}자 (칸: {ph[:30] or '이름 없음'})")
                        break
                    except Exception:
                        continue
                if filled:
                    break
            if filled:
                break
            page.wait_for_timeout(1000)
        if not filled:
            log.append("설명 칸을 못 찾음")
        n_tag = 0
        for fr in page.frames:
            t = fr.locator("input[placeholder*='태그'], input[placeholder*='#'], input[aria-label*='태그']")
            if t.count() and t.first.is_visible():
                for tag in tags[:10]:
                    t.first.click()
                    page.keyboard.insert_text(tag)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(300)
                    n_tag += 1
                break
        log.append(f"해시태그: 설명 끝에 함께 넣음" if not n_tag else f"해시태그 칸에 {n_tag}개 넣음")
        # AI 활용 설정: 클립 그림·목소리를 AI로 만들었으므로 켠다 (네이버 안내에 맞게 투명하게)
        log.append("AI 활용 설정: " + (turn_on_visual(page, AI_PAT) or turn_on(page, AI_PAT)))
        shop = shop_info(video)
        if shop:  # 쇼핑 블로그: 광고 표시를 켜고, 쇼핑커넥트 상품을 정보 태그로 붙인다 (수수료를 받는 영상이므로)
            got = turn_on(page, AD_PAT)
            log.append("광고·협찬 설정: " + (got if "못 찾음" not in got else "쇼핑커넥트 태그를 붙이면 네이버가 자동으로 켜요"))
            try:
                tag_shop(page, shop, log, click)
            except Exception as e:
                log.append(f"쇼핑커넥트 태그 오류: {str(e).splitlines()[0][:60]}")
        if cover.exists():
            for fr in page.frames:
                inp = fr.locator("input[type=file][accept*='image']")
                if inp.count():
                    try:
                        inp.first.set_input_files(str(cover))
                        log.append("커버 이미지 넣음")
                    except Exception as e:
                        log.append(f"커버 넣기 실패: {str(e).splitlines()[0][:60]}")
                    break
            else:
                log.append("커버 칸을 못 찾음 (영상 첫 장면이 커버가 돼요)")
        # 카테고리 (1차·2차): 이 블로그에서 전에 고른 것이 있으면 그대로, 처음이면 목록을 보여 주고 번호로 고르게
        try:
            pick_category(page, log, click, post_title(video) + " " + video.stem, shop=bool(shop))
        except Exception as e:
            log.append(f"카테고리 오류: {str(e).splitlines()[0][:60]}")
        # 콘텐츠 링크 → 블로그: 이 영상을 만든 블로그 글을 찾아 연결 (클립을 본 사람이 글로 넘어오게)
        title = post_title(video)
        if title:
            try:
                link_blog(page, title, log, click, keyword=video.stem.split('_', 1)[-1])
            except Exception as e:
                log.append(f"블로그 연결 오류: {str(e).splitlines()[0][:60]}")
        else:
            log.append("블로그 연결: 글 제목을 몰라 건너뜀")
        # 마지막으로 설명이 정말 들어 있는지 다시 본다 (영상이 다 올라가면서 화면이 새로 그려져 지워지는 경우가 있다)
        try:
            ensure_desc(page, desc, log)
            # 영상 업로드가 끝나며 화면이 다시 그려지면 켜 둔 스위치가 꺼질 수 있다 → 마지막에 다시 확인
            again = turn_on_visual(page, AI_PAT) or turn_on(page, AI_PAT, recheck=True)
            try:  # 스위치 모양을 저장해 둔다 (안 켜졌을 때 이 파일을 보면 정확히 고칠 수 있다)
                html = page.main_frame.evaluate("""(pat) => { const l = [...document.querySelectorAll('*')].filter(e =>
                    e.children.length <= 3 && new RegExp(pat).test((e.innerText||'').trim()))
                    .sort((a,b)=>(a.innerText||'').length-(b.innerText||'').length)[0];
                    let b = l; for (let i = 0; i < 4 && b && b.parentElement; i++) b = b.parentElement;
                    return b ? b.outerHTML.slice(0, 6000) : ''; }""", AI_PAT)
                (ROOT / "output" / "clip_switch.html").write_text(html, encoding="utf-8")
            except Exception:
                pass
            log.append("AI 활용 다시 확인: " + ("켜져 있음" if again == "이미 켜져 있음" else again))
        except Exception as e:
            log.append(f"설명 다시 확인 오류: {str(e).splitlines()[0][:60]}")
        save_log(page)

        print("\n✅ 자동 채우기 끝! 이제 열린 화면에서 직접 확인해 주세요:")
        print("  ① 영상이 다 올라갔는지  ② 설명(해시태그 포함)  ③ 카테고리 1차·2차")
        print("  ④ AI 활용 설정이 켜졌는지  ⑤ 콘텐츠 링크에 블로그 글이 붙었는지 (안 붙었으면 [블로그]에서 직접 선택)")
        print("  확인했으면 화면의 [등록]을 누르세요. (프로그램은 등록을 누르지 않아요)")
        ans = input("\n등록을 마쳤으면 y + 엔터 (영상을 '올림' 폴더로 옮겨요) / 그냥 엔터 = 닫기: ").strip().lower()
        if ans == "y":
            done = UPLOAD / "올림"
            done.mkdir(exist_ok=True)
            for f in (video, video.with_name(video.stem + "_설명.txt"), cover):
                if f.exists():
                    f.replace(done / f.name)
            print("'올림' 폴더로 옮겼어요.")
        browser.close()


def ensure_desc(page, desc: str, log: list) -> None:
    """설명 칸이 비어 있으면 한 글자씩 직접 쳐서 넣는다 (화면이 붙여 넣기를 못 알아듣는 경우 대비)"""
    if not desc.strip():
        log.append("설명: 넣을 글이 없음 (_설명.txt 확인)")
        return
    for fr in page.frames:
        box = fr.locator("textarea[placeholder*='경험'], textarea")
        for k in range(box.count()):
            b = box.nth(k)
            if not b.is_visible():
                continue
            if len(b.input_value().strip()) >= 10:
                log.append(f"설명 확인: {len(b.input_value())}자 들어 있음")
                return
            b.scroll_into_view_if_needed()
            b.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.keyboard.type(desc, delay=8)
            page.wait_for_timeout(500)
            log.append(f"설명 다시 넣음 (직접 입력): {len(b.input_value())}자")
            return
    log.append("설명 칸을 못 찾음 — 직접 붙여 넣어 주세요")


AI_PAT = r"^AI\s*활용\s*설정"
AD_PAT = r"^(광고\s*[·ㆍ.,/]?\s*협찬|유료\s*광고|협찬\s*(표시|여부|설정)|광고\s*표시)"


# 화면에서 글자 줄의 오른쪽 끝에 있는 토글 상자 찾기 (HTML 모양을 몰라도 된다: 사람이 눈으로 찾는 방식)
FIND_TOGGLE = r"""(pat) => {
    const shown = e => e.getClientRects().length && e.offsetWidth > 4;
    const hits = [...document.querySelectorAll("*")].filter(e => e.children.length <= 3 && shown(e) &&
        new RegExp(pat).test((e.innerText || "").trim()));
    hits.sort((a, b) => (a.innerText || "").length - (b.innerText || "").length);
    const label = hits[0];
    if (!label) return null;
    label.scrollIntoView({block: "center"});
    const r = label.getBoundingClientRect();
    const y = r.top + r.height / 2;
    // 같은 줄을 오른쪽 끝에서 왼쪽으로 훑으며 토글 크기(가로 28~90, 세로 14~44)인 칸을 찾는다
    for (let x = Math.min(innerWidth - 5, r.right + 900); x > r.right; x -= 4) {
        for (const dy of [0, -6, 6, -12, 12, 18, -18, 24, 30, 36]) {
            let e = document.elementFromPoint(x, y + dy);
            for (let k = 0; k < 4 && e; k++, e = e.parentElement) {
                const b = e.getBoundingClientRect();
                if (b.width >= 28 && b.width <= 90 && b.height >= 14 && b.height <= 44 && !(e.innerText || "").trim())
                    return {x: b.left, y: b.top, w: b.width, h: b.height};
            }
        }
    }
    return null;
}"""


def _colorful(page, box: dict) -> bool | None:
    """토글 상자 색: 회색이면 꺼짐(False), 색이 있으면 켜짐(True), 모르겠으면 None"""
    import io
    from PIL import Image
    try:
        png = page.screenshot(clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]})
        im = Image.open(io.BytesIO(png)).convert("RGB")
        px = list(im.getdata())
        sat = sorted(max(c) - min(c) for c in px)
        top = sat[int(len(sat) * 0.8)]  # 가장 색이 진한 20% 기준
        return True if top >= 60 else False if top <= 25 else None
    except Exception:
        return None


def turn_on_visual(page, pat: str) -> str:
    """눈으로 보듯이: 글자 줄 오른쪽의 토글을 찾고, 색으로 켜짐을 판단해 꺼져 있을 때만 누른다"""
    box = page.main_frame.evaluate(FIND_TOGGLE, pat)
    if not box:
        return ""
    page.wait_for_timeout(300)
    box = page.main_frame.evaluate(FIND_TOGGLE, pat) or box  # 스크롤 뒤 자리 다시
    before = _colorful(page, box)
    if before is True:
        return "이미 켜져 있음"
    if before is None:
        return "켜졌는지 색으로 알 수 없어요 — 화면에서 봐 주세요"
    page.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] / 2)
    page.wait_for_timeout(700)
    after = _colorful(page, box)
    return "켬 (색으로 확인)" if after is True else "눌렀지만 켜진 게 안 보여요 — 직접 켜 주세요"


def turn_on(page, pat: str, recheck: bool = False) -> str:
    """글자(pat) 옆 스위치를 켠다. 결과 한마디"""
    for fr in page.frames:
        try:
            got = fr.evaluate(SWITCH, pat)
        except Exception:
            got = ""
        if got == "on":
            return "이미 켜져 있음"
        if got == "found-blind":
            if recheck:
                return "켜졌는지 읽을 수 없어요 — 화면에서 한 번 봐 주세요"
            try:
                fr.locator("[data-cu-ai]").first.click(timeout=5000)
                return "켬 (화면에서 한 번 확인해 주세요)"
            except Exception as e:
                return f"켜기 실패 ({str(e).splitlines()[0][:40]}) — 직접 켜 주세요"
        if got == "found":
            try:
                fr.locator("[data-cu-ai]").first.click()
                page.wait_for_timeout(500)
                if fr.evaluate(SWITCH, pat) != "on":  # 눌렀는데도 안 켜졌으면 한 번 더
                    fr.locator("[data-cu-ai]").first.click()
                    page.wait_for_timeout(500)
                    if fr.evaluate(SWITCH, pat) != "on":
                        return "켜기 확인 안 됨 — 직접 켜 주세요"
                return "켬"
            except Exception as e:
                return f"켜기 실패 ({str(e).splitlines()[0][:40]})"
    return "스위치를 못 찾음 — 직접 켜 주세요"


def shop_info(video: Path) -> dict:
    """쇼핑 글이면 {name, link}. 아니면 빈 dict"""
    import json
    try:
        post = json.loads(post_json(video).read_text(encoding="utf-8"))["post"]
    except Exception:
        return {}
    links = [u for u in post.get("shop_links") or [] if u.startswith("http")]
    return {"name": post.get("shop_name", ""), "link": links[0]} if links else {}


def visible(loc):
    """locator 중 화면에 보이는 첫 번째 (없으면 None) — 숨은 창의 같은 칸을 잘못 고르지 않게"""
    for k in range(loc.count()):
        try:
            if loc.nth(k).is_visible():
                return loc.nth(k)
        except Exception:
            continue
    return None


def tag_shop(page, shop: dict, log, click) -> None:
    """정보 태그 → [쇼핑커넥트]: '쇼핑 상품 검색'에 상품명을 넣고, 이름이 맞는 상품의 [선택]을 누른다.
    못 찾으면 '최근 링크 발급한 상품' 목록에서 한 번 더 찾고, 그래도 없으면 사람이 고르게 둔다"""
    if not click(page, ["쇼핑커넥트", "쇼핑 커넥트"], "정보 태그 [쇼핑커넥트]", timeout=6):
        return
    page.wait_for_timeout(1500)
    fr = page.main_frame
    name = (shop.get("name") or "").strip()
    if not name:
        log.append("쇼핑커넥트 태그: 상품명을 몰라 직접 선택해 주세요")
        return
    box = visible(fr.locator("input[placeholder*='상품'], input[placeholder*='검색']"))
    got = ""
    for q in ([name[:30], ""] if box else [""]):  # 검색 → 안 되면 검색어를 지우고 최근 발급 목록에서
        if box:
            box.fill(q)
            box.press("Enter")
            page.wait_for_timeout(2000)
        got = fr.evaluate(PICK_POST, name)
        if got:
            break
    if got:
        fr.locator("[data-cu-post]").first.click()
        log.append(f"쇼핑커넥트 상품 연결: {got}")
    else:
        log.append(f"쇼핑커넥트 상품: '{name[:20]}' 을(를) 목록에서 못 찾음 — 직접 선택해 주세요 (링크 발급한 상품만 나와요)")
        try:
            list.append(log, "[쇼핑커넥트 창 모양]\n" + fr.evaluate(DUMP)[:1500])
        except Exception:
            pass


def clip_voice(video: Path) -> str:
    """이 영상을 만들 때 쓴 목소리 (클립 폴더의 목소리.txt)"""
    for d in sorted((ROOT / "output").glob(f"{video.stem}_클립"), reverse=True):
        try:
            return (d / "목소리.txt").read_text(encoding="utf-8").strip()
        except Exception:
            pass
    return "기록 없음 (구글 목소리로 바꾸기 전에 만든 영상일 수 있어요)"


def post_json(video: Path) -> Path:
    """영상에 맞는 글 저장본. 글은 어제 쓰고 클립은 오늘 만들면 날짜가 달라서, 같은 키워드의 가장 최근 글을 찾는다"""
    out = ROOT / "output"
    f = out / f"{video.stem}.json"
    if f.exists():
        return f
    slug = video.stem.split("_", 1)[-1]
    same = sorted(out.glob(f"20??-??-??_{slug}.json"), key=lambda p: p.name, reverse=True)
    return same[0] if same else f


def post_title(video: Path) -> str:
    """영상 이름(날짜_키워드)과 같은 이름으로 저장된 글의 제목"""
    import json
    f = post_json(video)
    try:
        return json.loads(f.read_text(encoding="utf-8"))["post"]["title"]
    except Exception:
        return ""


def _choose(page, opener_words: list[str], want: str, what: str, log, click, words=(), fallback: str = "") -> str:
    """드롭다운을 열고 want 를 고른다. want 가 없으면 words(글 주제 말)가 든 선택지 → fallback(전에 고른 것)
    → 그래도 없으면 선택지를 보여 주고 번호로 고르게 한다. 고른 이름"""
    fr = page.main_frame
    fr.evaluate(SNAP)
    if not click(page, opener_words, f"{what} 열기", timeout=6):
        return ""
    page.wait_for_timeout(800)
    opts = list(dict.fromkeys(fr.evaluate(NEW_OPTIONS)))
    if not opts:
        log.append(f"{what}: 선택지를 못 읽음")
        return ""
    if not want and words:
        want = _first_match(opts, list(words))
    if not want and fallback in opts:
        want = fallback
    if not want:
        print(f"\n{what}를 골라 주세요 (한 번 고르면 다음부터 자동):")
        for i, o in enumerate(opts, 1):
            print(f"  {i:2}. {o}")
        ans = input("번호 (엔터 = 건너뛰고 화면에서 직접): ").strip()
        want = opts[int(ans) - 1] if ans.isdigit() and 1 <= int(ans) <= len(opts) else ""
    if want and fr.evaluate(PICK_TEXT, want):
        fr.locator("[data-cu-opt]").first.click()
        log.append(f"{what}: {want}")
        page.wait_for_timeout(700)
        return want
    page.keyboard.press("Escape")
    log.append(f"{what}: 고르지 않음 (선택지: {', '.join(opts[:20])})")
    return ""


# 글 주제 → 클립 카테고리에서 찾을 말 (1차, 2차). 위에서부터 먼저 맞는 것. 화면의 선택지 이름에 이 말이 들어 있으면 고른다
TOPIC_CATS = [
    ("명절·연휴", r"추석|설날|설 연휴|명절|연휴", ["이슈"], ["이슈"]),
    ("건강", r"병원|검진|예방접종|독감|백신|건강|약국|의료|효능|증상", ["건강", "의학"], ["생활건강", "건강"]),
    ("금융·세금", r"은행|카드|보험|증권|세금|홈택스|위택스|연금|대출|적금|예금|환급|연말정산|종부세|재산세|자동차세|부가세|"
                r"소득세|주담대|금리|지원금|장려금|수당|급여",
     ["경제", "금융", "재테크"], ["금융", "재테크", "경제", "세금"]),
    ("IT·통신", r"통신|인터넷|휴대폰|핸드폰|스마트폰|아이폰|갤럭시|앱|알뜰폰|OTT|넷플릭스|유튜브|KT|SKT|LG유플러스|카카오|"
              r"네이버|챗GPT|AI|구독",
     ["IT", "테크", "과학"], ["IT", "모바일", "인터넷", "앱", "테크"]),
    ("생활", r"택배|배송|렌탈|정수기|보일러|에어컨|AS|반품|교환|이사|전입|여권|면허|민원|고객센터|서비스센터",
     ["생활", "라이프", "노하우", "정보"], ["생활", "정보", "노하우", "팁"]),
]


def topic_group(text: str) -> tuple[str, list[str], list[str]]:
    for name, pat, w1, w2 in TOPIC_CATS:
        if re.search(pat, text or "", re.I):
            return name, w1, w2
    return "", [], []


def _first_match(opts: list[str], words: list[str]) -> str:
    for w in words:  # 말 순서가 우선
        for o in opts:
            if w.lower() in o.lower():
                return o
    return ""


def pick_category(page, log, click, topic: str = "", shop: bool = False) -> None:
    """1차·2차 카테고리. 글 주제에 맞는 것을 화면 선택지에서 찾아 고르고(주제별로 기억),
    못 찾으면 이 블로그에서 전에 고른 것 → 그래도 없으면 번호로 고르게"""
    import json
    try:
        saved = json.loads(CAT_FILE.read_text(encoding="utf-8"))
    except Exception:
        saved = {}
    group, w1, w2 = topic_group(topic)
    if shop:  # 쇼핑커넥트 상품 영상: 쇼핑 > 상품리뷰 (주제별 기억보다 먼저)
        group, w1, w2 = "쇼핑 상품", ["쇼핑"], ["상품리뷰", "리뷰"]
    mem = saved.get("groups", {}).get(group, {}) if group else {}

    def choose(opener, want, words, what, fallback=""):
        return _choose(page, opener, want, what, log, click, words, fallback)

    c1 = choose(["1차 카테고리"], mem.get("1", ""), w1, "1차 카테고리", saved.get("1", ""))
    if not c1:
        return
    want2 = mem.get("2", "") if mem.get("1") == c1 else (saved.get("2", "") if saved.get("1") == c1 and not w2 else "")
    c2 = choose(["2차 카테고리"], want2, w2, "2차 카테고리", saved.get("2", "") if saved.get("1") == c1 else "")
    if group:
        log.append(f"카테고리: 글 주제 '{group}' → {c1}" + (f" > {c2}" if c2 else ""))
    if c1 and c2:
        if group:  # 주제별로 따로 기억 (주제 없는 글이 고른 기본값을 덮어쓰지 않게)
            saved.setdefault("groups", {})[group] = {"1": c1, "2": c2}
        else:
            saved["1"], saved["2"] = c1, c2
        CAT_FILE.parent.mkdir(exist_ok=True)
        CAT_FILE.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")


def _queries(title: str, keyword: str = "") -> list[str]:
    """블로그 글 찾기 검색어: 글자 수로 자르면 '종아리 마'처럼 낱말이 잘려 아무것도 안 나온다 → 낱말 단위로"""
    words = [w for w in re.split(r"[^0-9A-Za-z가-힣]+", title) if w]
    # 먼저 검색 없이 최근 글 목록에서 (검색해서 고르면 제목에 '<em class="srch">' 같은 표시 글자가 섞여 붙는다)
    qs = ["", " ".join(words[:3]), keyword.strip(), " ".join(words[:2]), " ".join(words[-3:])]
    return [q for q in dict.fromkeys(qs) if q is not None]


def link_blog(page, title: str, log, click, keyword: str = "") -> None:
    if not click(page, ["블로그"], "콘텐츠 링크 [블로그]", timeout=6):
        return
    page.wait_for_timeout(1500)
    fr = page.main_frame
    got = ""
    for q in _queries(title, keyword):
        box = visible(fr.locator("input[placeholder*='블로그'], input[placeholder*='검색']"))
        if box and q:
            box.fill(q)
            box.press("Enter")
            page.wait_for_timeout(2000)
        got = fr.evaluate(PICK_POST, title)
        if got or not box:
            break
    if got:
        fr.locator("[data-cu-post]").first.click()
        log.append(f"블로그 글 연결: {got}")
    else:
        page.keyboard.press("Escape")
        log.append(f"블로그 글 연결: '{title[:20]}' 글을 목록에서 못 찾음 (아직 발행 전이면 발행 후 다시)")


def main():
    video = pick_clip(sys.argv[1] if len(sys.argv) > 1 else "")
    if not video:
        print("'클립_올리기' 폴더에 올릴 영상이 없어요. 글을 쓰면 영상이 생겨요.")
        return
    try:
        upload(video)
    except Exception as e:
        print(f"\n⚠ 멈췄어요: {str(e).splitlines()[0][:120]}")
        print(f"  {LOG} 를 캡처해 보내 주세요.")


if __name__ == "__main__":
    main()
