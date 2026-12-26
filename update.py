#!/usr/bin/env python3
"""픽에디터 링크페이지 업데이트: products.json + 정적 index.html 재생성.
검색창 없음. 페이지 열면 최신 상품 대카드 + 나머지 그리드가 바로 보임.
자동(권장): python3 update.py --no 3 --url <전용링크>  # 링크에서 상품명·공식 커버 자동 수집
수동: python3 update.py --no 3 --name "..." --cover cover-no3.jpg --url https://...
삭제: python3 update.py --remove 2
재생성만: python3 update.py --regen
"""
import argparse, html, json, os, re, sys, urllib.parse, urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p = argparse.ArgumentParser()
p.add_argument('--no', type=int); p.add_argument('--name')
p.add_argument('--category', default='패션잡화')
p.add_argument('--cover'); p.add_argument('--url'); p.add_argument('--platform', default='지그재그')
p.add_argument('--remove', type=int); p.add_argument('--regen', action='store_true')
a = p.parse_args()

def fetch_from_link(url, no):
    """전용링크를 따라가 상품 페이지 OG에서 정확한 상품명·공식 커버를 가져온다."""
    ua={'User-Agent':'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15'}
    def get(u):
        with urllib.request.urlopen(urllib.request.Request(u,headers=ua),timeout=25) as r:
            return r.geturl(), r.read(800000).decode('utf-8','ignore')
    final, page = get(url)
    # 지그재그 전용링크: airbridge 경유, product_id/shop_id 추출해 상품 페이지 직행
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(final).query)
    pid = (qs.get('product_id') or [None])[0]; shop = (qs.get('shop_id') or [None])[0]
    if pid and shop:
        _, page = get(f'https://store.zigzag.kr/bridges/creator-lounge/pdp?product_id={pid}&shop_id={shop}')
    def og(prop):
        m = re.search(r'<meta[^>]+property="'+prop+r'"[^>]+content="([^"]*)"', page)
        return html.unescape(m.group(1)) if m else None
    name, img = og('og:title'), og('og:image')
    if not name or not img or name == '지그재그':
        sys.exit(f'링크에서 상품 정보를 못 가져옴: name={name!r} img={img!r}')
    cover = f'cover-no{no}.jpg'
    with urllib.request.urlopen(urllib.request.Request(img,headers=ua),timeout=25) as r:
        raw = r.read()
    try:
        from PIL import Image; import io
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        im.thumbnail((800,1000)); im.save(cover, quality=85)
    except Exception:
        open(cover,'wb').write(raw)
    platform = '지그재그' if 'zigzag' in (url+final) else None
    print(f'fetched: {name} | cover {img} -> {cover}')
    return name, cover, platform


d = json.load(open('products.json'))
if a.remove:
    d['products'] = [x for x in d['products'] if x['no'] != a.remove]
elif not a.regen:
    if not (a.no and a.url):
        sys.exit('필수: --no --url (상품명·커버는 링크에서 자동 수집)')
    if not (a.name and a.cover):
        fname, fcover, fplatform = fetch_from_link(a.url, a.no)
        a.name = a.name or fname; a.cover = a.cover or fcover
        if fplatform: a.platform = fplatform
    d['products'] = [x for x in d['products'] if x['no'] != a.no]
    d['products'].append(dict(no=a.no, name=a.name, category=a.category,
        cover=a.cover, url=a.url, platform=a.platform))
for x in d['products']:
    x.pop('price', None); x.pop('rating', None)
d['products'].sort(key=lambda x: -x['no'])
json.dump(d, open('products.json', 'w'), ensure_ascii=False, indent=2)

def card(x, hero=False):
    e = lambda s: html.escape(str(s), quote=True)
    cls = 'hero' if hero else 'card'
    new = '<span class="new-badge">NEW</span>' if hero else ''
    meta = e(x['platform']) + (' · ' + e(x['category']) if x.get('category') else '')
    return (f'<a class="{cls}" href="{e(x["url"])}" target="_blank" rel="noopener noreferrer sponsored">'
            f'<div class="cover"><img src="{e(x["cover"])}" alt="{e(x["name"])}">'
            f'<span class="no-badge font-display">No.{x["no"]}</span>{new}</div>'
            f'<div class="body"><div class="meta">{meta}</div>'
            f'<div class="name">{e(x["name"])}</div><span class="buy">구매하기 →</span></div></a>')

prods = d['products']
body = card(prods[0], hero=True) if prods else ''
if len(prods) > 1:
    body += ('\n<section class="allpicks"><h2 class="font-display">All Picks</h2>'
             '<div class="grid">' + ''.join(card(x) for x in prods[1:]) + '</div></section>')

# 현재 index.html의 head/style/header/footer 유지, 상품 영역만 교체
tpl = open('index.html').read()
head, rest = tpl.split('<header>', 1)
header, tail = rest.split('</header>', 1)
footer = tail[tail.index('<footer>'):]
open('index.html', 'w').write(head + '<header>' + header + '</header>\n' + body + '\n' + footer)
print('products:', [(x['no'], x['name'][:20]) for x in prods])
print('index.html regenerated (static, no search)')
