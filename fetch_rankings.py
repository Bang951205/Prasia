"""서버별 결사 랭킹 1위를 모아 data.json 으로 저장합니다.

서버(월드 그룹/렐름) 목록은 따로 받지 않고 LIVE_W01_R1, LIVE_W01_R2 ... 처럼
직접 요청해 보면서 찾습니다. 그래서 3주마다 서버 이전으로 렐름 수가 바뀌어도
다음 실행 때 자동으로 반영됩니다.
"""
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

_log_count = 0


def log(msg):
    """실패 이유를 처음 8번만 화면에 출력합니다."""
    global _log_count
    if _log_count < 8:
        print(msg, flush=True)
    _log_count += 1

URL = "https://wp-api.nexon.com/v1/GameData/guildranking"
HEADERS = {
    "Content-Type": "application/json",
    "Origin": "https://wp.nexon.com",
    "Referer": "https://wp.nexon.com/",
    "User-Agent": "Mozilla/5.0",
}

MAX_GROUP = 40         # 월드 그룹 번호 탐색 상한
MAX_REALM = 12         # 그룹당 렐름 번호 탐색 상한
EMPTY_GROUPS_STOP = 6  # 빈 그룹이 이만큼 연속되면 탐색 종료
DELAY = 0.3            # 요청 사이 간격(초)

# 월드 선택 목록 순서를 W01, W02 ... 로 가정한 이름표입니다. 틀리면 여기만 고치세요.
GROUP_NAMES = [
    "아우리엘", "론도", "라인소프", "시길", "아민타", "로메네스", "이오스",
    "가리안", "벨세이즈", "사도바", "제롬", "아티산", "엘렌", "나세르",
    "필레츠", "타리아", "카렐", "나스카", "벤아트", "페넬로페", "마커스",
    "르비안트", "카시미르", "트렌체", "바이람", "하이퍼부스팅", "메르비스",
    "레전드부스팅", "올인원부스팅",
]


def fetch(group_no, realm_no):
    group_id = f"LIVE_W{group_no:02d}"
    body = json.dumps({"world_id": f"{group_id}_R{realm_no}", "world_group_id": group_id})
    req = urllib.request.Request(URL, data=body.encode(), headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            data = json.load(res)
    except urllib.error.HTTPError as e:
        log(f"{group_id}_R{realm_no}: HTTP {e.code} {e.read()[:200]!r}")
        return None
    except Exception as e:
        log(f"{group_id}_R{realm_no}: {type(e).__name__} {e}")
        return None
    if data.get("code") != "0000":
        log(f"{group_id}_R{realm_no}: code={data.get('code')} message={data.get('message')}")
        return None
    ranking = (data.get("result") or {}).get("guild_ranking") or []
    return ranking or None


def main():
    guilds = []
    servers = []
    empty_streak = 0
    for g in range(1, MAX_GROUP + 1):
        found = 0
        for r in range(1, MAX_REALM + 1):
            ranking = fetch(g, r)
            time.sleep(DELAY)
            if not ranking:
                break  # 렐름 번호는 이어진다고 보고 첫 실패에서 멈춤
            name = GROUP_NAMES[g - 1] if g - 1 < len(GROUP_NAMES) else f"W{g:02d}"
            label = f"{name} {r:02d}"
            servers.append(label)
            for x in ranking:
                guilds.append({
                    "server": label,
                    "rank": x["ranking"],
                    "change": x.get("ranking_change", 0),
                    "name": x["guild_name"],
                    "master": x["guild_master_gc_name"],
                    "level": x["guild_level"],
                    "members": x["guild_member_count"],
                    "max": x["max_guild_member_count"],
                    "territories": x.get("territory_name") or [],
                })
            found += 1
        empty_streak = 0 if found else empty_streak + 1
        if empty_streak >= EMPTY_GROUPS_STOP:
            break

    if not guilds:
        raise SystemExit("서버를 하나도 찾지 못해 data.json 을 덮어쓰지 않았습니다.")

    out = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "servers": servers,
        "guilds": guilds,
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(servers)}개 서버, 결사 {len(guilds)}개 저장")


if __name__ == "__main__":
    main()
