#!/usr/bin/env python3
"""픽에디터 링크페이지: 효과图同版式, 링크에서 상품명/커버/가격/평점 자동 동기화.
python3 update.py --no 3 --url <전용링크>
수동 보정: --rating 4.8 --reviews 450 --discount-rate 25 --original-price 52900 --sale-price 49720 --final-price 39770
삭제: --remove 2 / 재생성: --regen
"""
import argparse, html, json, os, re, sys, urllib.parse, urllib.request, datetime
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p=argparse.ArgumentParser()
p.add_argument('--no',type=int);p.add_argument('--name');p.add_argument('--category',default='패션잡화')
p.add_argument('--cover');p.add_argument('--url');p.add_argument('--platform',default='지그재그')
p.add_argument('--remove',type=int);p.add_argument('--regen',action='store_true');p.add_argument('--sync-all',action='store_true',help='모든 상품 링크에서 가격/평점 재동기화')
p.add_argument('--rating',type=float);p.add_argument('--reviews',type=int)
p.add_argument('--discount-rate',type=int);p.add_argument('--original-price',type=int)
p.add_argument('--sale-price',type=int);p.add_argument('--final-price',type=int)
a=p.parse_args()
UA={'User-Agent':'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15'}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25) as r:
        return r.geturl(),r.read(2000000).decode('utf-8','ignore')
def num(page,patterns):
    for pat in patterns:
        m=re.search(pat,page,re.I)
        if m: return int(m.group(1).replace(',',''))
    return None
def fetch(url,no):
    final,page=get(url)
    qs=urllib.parse.parse_qs(urllib.parse.urlparse(final).query)
    pid=(qs.get('product_id') or [None])[0];shop=(qs.get('shop_id') or [None])[0]
    if pid and shop:
        _,page=get(f'https://store.zigzag.kr/bridges/creator-lounge/pdp?product_id={pid}&shop_id={shop}')
    def og(prop):
        m=re.search(r'<meta[^>]+property="'+prop+r'"[^>]+content="([^"]*)"',page)
        return html.unescape(m.group(1)) if m else None
    name,img=og('og:title'),og('og:image')
    if not name or not img or name=='지그재그': sys.exit(f'상품 정보 수집 실패 name={name!r} img={img!r}')
    cover=f'cover-no{no}.jpg'
    with urllib.request.urlopen(urllib.request.Request(img,headers=UA),timeout=25) as r: raw=r.read()
    try:
        from PIL import Image;import io
        im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1000,1000));im.save(cover,quality=88)
    except Exception: open(cover,'wb').write(raw)
    info=dict(name=name,cover=cover,platform='지그재그' if 'zigzag' in url+final else None)
    # 페이지 JSON/텍스트에 있으면 자동 동기화, 없으면 CLI 보정값 사용
    info['final_price']=num(page,[r'"discountPrice"\s*:\s*(\d+)',r'([\d,]+)\s*원\s*최저가'])
    info['original_price']=num(page,[r'"(?:originalPrice|regularPrice|listPrice)"\s*:\s*(\d+)'])
    info['sale_price']=num(page,[r'"(?:salePrice|sellingPrice|discountedPrice)"\s*:\s*(\d+)'])
    info['discount_rate']=num(page,[r'"(?:discountRate|discountPercent)"\s*:\s*(\d+)'])
    info['reviews']=num(page,[r'"(?:reviewCount|reviewsCount)"\s*:\s*(\d+)',r'리뷰\s*([\d,]+)'])
    m=re.search(r'"(?:rating|reviewScore|averageRating)"\s*:\s*([0-9.]+)',page) or re.search(r'★\s*([0-9.]+)',page)
    info['rating']=float(m.group(1)) if m else None
    print('fetched:',info)
    return {k:v for k,v in info.items() if v is not None}

d=json.load(open('products.json'))
if a.remove:
    d['products']=[x for x in d['products'] if x['no']!=a.remove]
elif a.sync_all:
    for old in d['products']:
        info=fetch(old['url'],old['no']);old.update(info)
elif not a.regen:
    if not(a.no and a.url): sys.exit('필수: --no --url')
    info=fetch(a.url,a.no) if not(a.name and a.cover) else {}
    old=next((x for x in d['products'] if x['no']==a.no),{})
    x={**old,**info,'no':a.no,'url':a.url,'category':a.category}
    for k in ['name','cover','platform','rating','reviews','discount_rate','original_price','sale_price','final_price']:
        v=getattr(a,k,None)
        if v is not None: x[k]=v
    x.setdefault('lowest_label','최저가도전')
    d['products']=[y for y in d['products'] if y['no']!=a.no]+[x]
d['products'].sort(key=lambda x:-x['no']);d['updated']=datetime.date.today().isoformat()
json.dump(d,open('products.json','w'),ensure_ascii=False,indent=2)
e=lambda s:html.escape(str(s),quote=True)
won=lambda v:f"{int(v):,}원" if v else ''
def price(x,hero=False):
    bits=[]
    if x.get('rating'): bits.append(f'<div class="rating">★ {x["rating"]} <span>리뷰 {int(x.get("reviews",0)):,}</span></div>')
    if x.get('discount_rate') or x.get('original_price'):
        bits.append(f'<div class="orig"><b>{x.get("discount_rate","")}%</b> <s>{won(x.get("original_price"))}</s></div>')
    if x.get('sale_price'): bits.append(f'<div class="sale">{won(x["sale_price"])}</div>')
    if x.get('final_price'): bits.append(f'<div class="final">{won(x["final_price"])} <small>{e(x.get("lowest_label","최저가도전"))}</small></div>')
    return ''.join(bits)
def card(x,hero=False,idx=1,total=1):
    cls='hero' if hero else 'card'
    badge='<span class="new">NEW ✦</span>' if hero else ''
    count=f'<span class="count">{idx:02d} / {total:02d}</span>' if hero else ''
    return f'''<a class="{cls}" data-no="{x['no']}" data-price="{x.get('final_price') or x.get('sale_price') or 0}" data-rating="{x.get('rating') or 0}" data-platform="{e(x.get('platform',''))}" data-category="{e(x.get('category',''))}" href="{e(x['url'])}" target="_blank" rel="noopener sponsored">
<div class="cover"><img src="{e(x['cover'])}" alt="{e(x['name'])}">{badge}{count}</div>
<div class="body"><div class="meta">{e(x.get('category',''))}</div>
<div class="name">{e(x['name'])}</div>{price(x,hero)}
<div class="row"><span class="platform">{e(x.get('platform',''))}</span><span class="buy">구매하기 ↗</span></div></div></a>'''
prods=d['products'];total=len(prods)
hero=card(prods[0],True,1,total) if prods else ''
grid=''.join(card(x,False,i+1,total) for i,x in enumerate(prods))
today=datetime.date.today().strftime('%Y. %m. %d')
page=f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>픽에디터 | PICK EDITOR</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;background:#f7f3ec;color:#171512}}
main{{max-width:560px;margin:auto;padding:28px 18px 34px}}header{{display:flex;justify-content:space-between;align-items:flex-start;padding:6px 2px 24px}}
h1{{font-family:"Playfair Display",serif;font-size:42px;font-weight:500;letter-spacing:-.02em}}h1 i{{font-style:normal;font-size:18px;vertical-align:middle}}
.tag{{font-size:13px;color:#777064;margin-top:5px}}.icons{{display:flex;gap:8px;padding-top:2px;position:relative}}.iconbtn{{width:44px;height:44px;border:0;background:transparent;font-size:24px;cursor:pointer;border-radius:50%}}.iconbtn:active{{background:#eee5d8}}
.menu{{position:absolute;right:0;top:50px;background:#fffdf9;border:1px solid #e7dfd2;border-radius:14px;box-shadow:0 14px 36px rgba(60,45,25,.16);padding:8px;min-width:190px;z-index:20}}.menu[hidden]{{display:none}}
.menu button{{display:block;width:100%;text-align:left;border:0;background:none;padding:11px 12px;font-size:14px;cursor:pointer;border-radius:9px}}.menu button:hover{{background:#f3ecdf}}
.toast{{position:fixed;left:50%;bottom:26px;transform:translateX(-50%) translateY(20px);background:#171512;color:#fff;padding:11px 18px;border-radius:999px;font-size:13px;opacity:0;pointer-events:none;transition:.25s;z-index:30}}.toast.show{{opacity:1;transform:translateX(-50%)}}
.section select{{margin-left:6px;border:0;background:transparent;font:inherit;color:#555;cursor:pointer}}.allbtn{{border:0;background:none;font:inherit;color:#8a8174;cursor:pointer;padding:6px 2px}}
.latest{{display:flex;align-items:center;gap:10px;font-size:13px;margin-bottom:12px}}.pill{{background:#171512;color:#fff;border-radius:999px;padding:5px 12px;font-size:11px;font-weight:800;letter-spacing:.08em}}
.latest time{{margin-left:auto;color:#8a8174;font-size:12px}}
a{{color:inherit;text-decoration:none}}.hero,.card{{display:block;background:#fffdf9;border:1px solid #e7dfd2;border-radius:18px;overflow:hidden;box-shadow:0 8px 28px rgba(60,45,25,.06)}}
.cover{{position:relative}}.cover img{{width:100%;height:auto;display:block;background:#eee}}
.new,.no{{position:absolute;top:14px;left:14px;background:#fff;border-radius:999px;padding:7px 13px;font-size:12px;font-weight:800}}
.count{{position:absolute;right:16px;bottom:13px;color:#fff;font-size:13px;text-shadow:0 1px 6px #0008}}
.body{{padding:18px}}.meta{{font-size:12px;color:#8a8174}}.name{{font-size:27px;font-weight:800;line-height:1.28;margin:7px 0 10px;letter-spacing:-.03em}}
.rating{{color:#f5a400;font-weight:700;font-size:14px}}.rating span{{color:#555;font-weight:500}}
.orig{{margin-top:8px;color:#999}}.orig b{{color:#222}}.sale{{font-size:20px;font-weight:700;margin-top:2px}}
.final{{font-size:24px;font-weight:900;color:#f04438;margin-top:1px}}.final small{{font-size:13px}}
.row{{display:flex;align-items:center;gap:10px;margin-top:14px}}.platform{{border:1px solid #ddd4c6;border-radius:8px;padding:7px 10px;font-size:12px;font-weight:700}}
.buy{{margin-left:auto;background:#111;color:#fff;border-radius:999px;padding:14px 34px;font-weight:700;font-size:15px}}
.section{{display:flex;align-items:center;margin:34px 2px 14px}}.section h2{{font-size:21px}}.section span{{margin-left:auto;color:#8a8174;font-size:12px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}}
.card .body{{padding:13px}}.card .name{{font-size:15px;line-height:1.35;min-height:41px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.card .rating{{font-size:12px}}.card .orig{{font-size:12px}}.card .sale{{font-size:15px}}.card .final{{font-size:17px}}
.card .row{{display:block}}.card .platform{{display:inline-block}}.card .buy{{display:block;text-align:center;margin:10px 0 0;padding:11px}}
footer{{text-align:center;color:#99917f;font-size:11px;margin-top:34px;line-height:1.7}}
@media(max-width:380px){{h1{{font-size:36px}}.name{{font-size:23px}}.buy{{padding:13px 22px}}}}
</style></head><body><main>
<header><div><h1>Pick Editor <i>•</i></h1><p class="tag">에디터가 직접 고른 쇼핑 링크</p></div>
<div class="icons"><button class="iconbtn" id="shareBtn" aria-label="공유하기">⇪</button><button class="iconbtn" id="menuBtn" aria-label="메뉴" aria-expanded="false">☰</button>
<nav class="menu" id="menu" hidden><button data-filter="all">전체 상품</button><button data-goto="latest">가장 최근 상품</button><button data-goto="grid">최신 상품 목록</button></nav></div></header>
<div class="latest" id="latest"><span class="pill">LATEST</span><span>✦ 가장 최근에 추가된 상품</span><time>{today} 업데이트</time></div>
{hero}
<div class="section" id="gridSection"><h2>최신 상품 •</h2><span><button class="allbtn" id="allBtn">전체 {total}개</button>|<select id="sortSel" aria-label="정렬"><option value="latest">최신순</option><option value="priceAsc">가격 낮은순</option><option value="priceDesc">가격 높은순</option><option value="rating">평점순</option></select></span></div>
<section class="grid" id="grid">{grid}</section><div class="toast" id="toast">링크가 복사됐어요</div>
<script>
const grid=document.getElementById('grid'),menu=document.getElementById('menu'),toast=document.getElementById('toast');
// 메뉴에 실제 카테고리/플랫폼 필터 자동 추가
[...new Set([...grid.children].map(c=>c.dataset.category).filter(Boolean))].forEach(v=>{{const b=document.createElement('button');b.textContent=v;b.dataset.filter=v;menu.appendChild(b)}});
[...new Set([...grid.children].map(c=>c.dataset.platform).filter(Boolean))].forEach(v=>{{const b=document.createElement('button');b.textContent=v+' 상품';b.dataset.filter=v;menu.appendChild(b)}});
function showToast(t){{toast.textContent=t;toast.classList.add('show');setTimeout(()=>toast.classList.remove('show'),2200)}}
document.getElementById('shareBtn').onclick=async()=>{{const d={{title:document.title,text:'Pick Editor 에디터가 직접 고른 쇼핑 링크',url:location.href}};
 if(navigator.share){{try{{await navigator.share(d)}}catch(e){{}}}}else{{try{{await navigator.clipboard.writeText(location.href);showToast('링크가 복사됐어요')}}catch(e){{prompt('링크를 복사하세요',location.href)}}}}}};
const menuBtn=document.getElementById('menuBtn');
menuBtn.onclick=e=>{{e.stopPropagation();menu.hidden=!menu.hidden;menuBtn.setAttribute('aria-expanded',!menu.hidden)}};
document.addEventListener('click',e=>{{if(!menu.contains(e.target))menu.hidden=true}});
function filter(v){{[...grid.children].forEach(c=>c.style.display=(v==='all'||c.dataset.category===v||c.dataset.platform===v)?'':'none');
 document.getElementById('gridSection').scrollIntoView({{behavior:'smooth'}});menu.hidden=true}}
menu.addEventListener('click',e=>{{const b=e.target.closest('button');if(!b)return;
 if(b.dataset.filter)filter(b.dataset.filter);
 if(b.dataset.goto==='latest'){{document.getElementById('latest').scrollIntoView({{behavior:'smooth'}});menu.hidden=true}}
 if(b.dataset.goto==='grid')filter('all')}});
document.getElementById('allBtn').onclick=()=>filter('all');
document.getElementById('sortSel').onchange=e=>{{const v=e.target.value,cards=[...grid.children];
 const key={{latest:c=>- +c.dataset.no,priceAsc:c=>+c.dataset.price||1e18,priceDesc:c=>-(+c.dataset.price||0),rating:c=>-(+c.dataset.rating||0)}}[v];
 cards.sort((a,b)=>key(a)-key(b)).forEach(c=>grid.appendChild(c));showToast(e.target.selectedOptions[0].textContent+'으로 정렬했어요')}};
</script>
<footer>가격은 각 플랫폼 기준이며 변동될 수 있어요.<br>Pick Editor가 엄선한 링크로 외부 쇼핑몰로 이동합니다.</footer>
</main></body></html>'''
open('index.html','w').write(page)
print('regenerated mockup layout, products',total)
