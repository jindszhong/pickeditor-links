#!/usr/bin/env python3
"""픽에디터 링크페이지 자동 업데이트: 새 상품 추가 후 git push까지.
사용: python3 update.py --no 3 --name "..." --price 29900 --rating 4.8 \
       --category 패션잡화 --cover cover-no3.jpg --url https://s.zigzag.kr/... --platform 지그재그
삭제: python3 update.py --remove 2
"""
import argparse, json, subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p = argparse.ArgumentParser()
p.add_argument('--no', type=int); p.add_argument('--name'); p.add_argument('--price', type=int)
p.add_argument('--rating', type=float, default=0); p.add_argument('--category', default='패션잡화')
p.add_argument('--cover'); p.add_argument('--url'); p.add_argument('--platform', default='지그재그')
p.add_argument('--remove', type=int); p.add_argument('--no-push', action='store_true')
a = p.parse_args()
d = json.load(open('products.json'))
if a.remove:
    d['products'] = [x for x in d['products'] if x['no'] != a.remove]
else:
    if not (a.no and a.name and a.price and a.cover and a.url):
        sys.exit('필수: --no --name --price --cover --url')
    if 's.zigzag.kr' not in a.url and 'abr/' not in a.url:
        print('경고: 전용 제휴 링크인지 확인하세요', a.url)
    d['products'] = [x for x in d['products'] if x['no'] != a.no]
    d['products'].append(dict(no=a.no, name=a.name, price=a.price, rating=a.rating,
        category=a.category, cover=a.cover, url=a.url, platform=a.platform))
d['products'].sort(key=lambda x: -x['no'])
json.dump(d, open('products.json', 'w'), ensure_ascii=False, indent=2)
print('products:', [(x['no'], x['name'][:20]) for x in d['products']])
if not a.no_push:
    subprocess.run(['git', 'add', '-A'], check=True)
    subprocess.run(['git', 'commit', '-m', f'linkpage update No.{a.no or a.remove}'], check=True)
    subprocess.run(['git', 'push'], check=True)
    print('pushed - GitHub Pages 자동 반영')
