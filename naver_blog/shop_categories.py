"""쇼핑 블로그(생활템 고르는 기준) 카테고리 이름. 생활가전·건강·선물·주방·욕실 뷰티까지 다룬다. 상품 키워드 찾기의 상품군과 같은 이름을 쓴다.

네이버 블로그에도 같은 이름의 카테고리가 있어야 글이 그 카테고리로 저장된다
(블로그 관리 → 메뉴·글·동영상 관리 → 블로그 → 카테고리 추가). 띄어쓰기·가운뎃점 차이는 상관없다.
"""

# 블로그 카테고리 순서 그대로 (돈 되는 칸부터). 하위 카테고리 없이 한 줄로
SHOP_CATEGORIES = ["생활가전", "건강·홈케어", "선물 추천", "주방템", "욕실·뷰티템", "청소·세탁템", "수납·정리템",
                   "계절템", "1인가구템"]
# 예전 이름 → 새 이름 (키워드 목록에 예전 이름이 남아 있어도 새 카테고리로 저장되게)
RENAMED = {"욕실·생활용품": "욕실·뷰티템", "자취 꿀템 모음": "1인가구템"}

# 방송·연예 블로그로 바꾼 뒤 ([broadcast] enabled = true): 방송 정보 글 + 방송에 나온 제품 글
BROADCAST_CATEGORIES = ["드라마", "예능·방송", "OTT·영화", "연예이슈", "촬영지·방송맛집", "방송 속 그 제품", "지난 생활템"]
PRODUCT_CATEGORY = "방송 속 그 제품"
# 크리에이터 어드바이저 '지금 뜨는 키워드'에서 읽을 주제와 → 이 블로그 카테고리 (이것만 쓴다)
BROADCAST_TOPICS = ["드라마", "방송", "스타·연예인", "영화"]
BROADCAST_MAP = {"드라마": "드라마", "방송": "예능·방송", "스타": "연예이슈", "영화": "OTT·영화"}


def broadcast_overrides(cfg: dict) -> dict:
    """방송·연예 블로그면 '지금 뜨는 키워드'·자동 채우기가 드라마·방송·스타·영화만 읽어 이 블로그 카테고리로 넣게 cfg 를 고친다"""
    if cfg.get("shopping", {}).get("enabled") and cfg.get("broadcast", {}).get("enabled"):
        cfg.setdefault("trending", {}).update({"map": BROADCAST_MAP, "map_only": True, "topics": BROADCAST_TOPICS})
        cfg.setdefault("autofill", {}).update({"enabled": True, "entertainment": True, "mix": "trending", "gaps": False,
                                              "hot_issue": False})
    return cfg
