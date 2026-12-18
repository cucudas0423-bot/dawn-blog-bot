"""모든 글(발행·예약·임시저장) 목록: id, 상태, 날짜, 라벨, 제목, 주소."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blogger  # noqa: E402
from restyle_posts import all_posts  # noqa: E402
for p in all_posts(blogger.access_token()):
    print(f"POST|{p['id']}|{p['_status']}|{(p.get('published') or p.get('updated') or '')[:10]}|{','.join(p.get('labels', []))}|{p['title']}|{p.get('url','')}")
