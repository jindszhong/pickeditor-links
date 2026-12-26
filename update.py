#!/usr/bin/env python3
"""픽에디터 링크페이지 업데이트: products.json + 정적 index.html 재생성.
검색창 없음. 페이지 열면 최신 상품 대카드 + 나머지 그리드가 바로 보임.
사용: python3 update.py --no 3 --name "..." --category 패션잡화 \
       --cover cover-no3.jpg --url https://... --platform 지그재그
삭제: python3 update.py --remove 2
재생성만: python3 update.py --regen
"""
import argparse, html, json, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p = argparse.ArgumentParser()
p.add_argument('--no', type=int); p.add_argument('--name')
p.add_argument('--category', default='패션잡화')
p.add_argument('--cover'); p.add_argument('--url'); p.add_argument('--platform', default='지그재그')
p.add_argument('--remove', type=int); p.add_argument('--regen', action='store_true')
a = p.parse_args()

d = json.load(open('products.json'))
if a.remove:
    d['products'] = [x for x in d['products'] if x['no'] != a.remove]
elif not a.regen:
    if not (a.no and a.name and a.cover and a.url):
        sys.exit('필수: --no --name --cover --url')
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
