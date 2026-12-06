"""手順2: 駅データ.jp の CSV から中国地方5県の駅・路線・接続を抽出し、geo.json の線形を付けて build/data.json に出力する"""
import re,json,collections
from common import act,ln,co,edges,area,gkey
lines=sorted(edges)
# ラインカラー。駅データ.jp に色があるのは東京メトロだけなので、他は公式の色に近い値を手で入れている（要確認）
# 2026-12-03: 一部の色を日本語版 Wikipedia「日本の鉄道ラインカラー一覧」の記載値に直した（路線自身の色と判断できたものだけ）
# 中国地方版（2026-12-07）: 九州版にもある路線（山陽新幹線・鹿児島本線）はその色。JR西日本の路線記号の色・広島電鉄の系統の色は
# 確かめられていないので、山陽本線・山陰本線は区間ごとに同じ色にしたうえで、隣り合う路線を見分けやすい仮の色を入れた（要確認）
COL={
'11609':'#0072BC','11610':'#0072BC','11611':'#0072BC','11612':'#0072BC','11616':'#2E8B57','11701':'#2E8B57','11702':'#2E8B57',
'11631':'#E46D1F','11634':'#8F5A2B','11703':'#F39800','11704':'#C47A2C','11705':'#E95295','11706':'#6F8F3A','11708':'#D7000F',
'11709':'#C9252F','11710':'#4C8BC9','11713':'#E4007F','11714':'#5E5CB8','11715':'#2BA6A0','11716':'#E8B000','11717':'#00A0E9',
'11720':'#9B59B6','11721':'#1D2B5C','11722':'#B5462F','11723':'#72BC4A','11724':'#6D8B2F','11902':'#E60012',
'99644':'#000099','99701':'#E05A1E','99702':'#F5A200','99703':'#F5A200','99704':'#1E90C8','99705':'#2E5FA8','99706':'#C8102E',
'99707':'#00A650','99709':'#EE7800','99718':'#3B9C9C',
'99710':'#F39800','99711':'#E60012','99712':'#00A650','99713':'#0072BC','99714':'#7B3F98','99715':'#8DC21F','99716':'#00A0E9',
'99717':'#A0522D','99719':'#E4007F'}
# 路線名の「(東京～熱海)」のような区間の注記は外す。外すと他の路線と同じ名前になる場合（八高線など）は残す
_short=lambda l:re.sub(r'\([^)]*～[^)]*\)','',ln[l]['line_name'])
_cnt=collections.Counter(_short(l) for l in edges)
def lname(l):
  n=_short(l)
  return n if _cnt[n]==1 else ln[l]['line_name']
used=set()
for l in lines:
  for a,b in edges[l]: used.add(a);used.add(b)
# 乗換駅のまとめ方: 駅データ.jp のグループコードが同じでも、駅名が違えば別の駅として扱う（common.gkey）
# （例: 御茶ノ水と新御茶ノ水、京成関屋と牛田）。〈〉内の副名と「ヶ/ケ」の表記ゆれは同じ名前とみなす
gm=collections.defaultdict(list)
for c in used: gm[gkey(c)].append(c)
gkeys=sorted(gm,key=lambda k:(int(k.split('|')[0]),min(int(c) for c in gm[k])))
gidx={g:i for i,g in enumerate(gkeys)}
# 駅の位置は、線路上の位置（geom.py の build/anchor.json）があればそれを使う。なければ駅データ.jp の座標
ANC=json.load(open('build/anchor.json',encoding='utf-8'))
pos=lambda c:ANC.get(c) or [float(act[c]['lat']),float(act[c]['lon'])]
G=[]
for g in gkeys:
  mem=sorted(gm[g]);nm=collections.Counter(act[c]['station_name'] for c in mem)
  s0=act[min(mem,key=lambda c:(-nm[act[c]['station_name']],len(act[c]['station_name']),int(c)))]  # 最も多い表記、同数なら短い表記
  ws=[area(act[c]) for c in mem];w=next((x for x in ws if x),'')
  G.append({'n':s0['station_name'],'w':w,'la':round(sum(pos(c)[0] for c in mem)/len(mem),5),'lo':round(sum(pos(c)[1] for c in mem)/len(mem),5),'l':[],'o':0 if w else 1})
L=[]
GEO=json.load(open('build/geo.json',encoding='utf-8'))
for li,l in enumerate(lines):
  cs=sorted({c for e in edges[l] for c in e},key=lambda c:(int(act[c]['e_sort'] or c),int(c)))
  ix={c:i for i,c in enumerate(cs)}
  L.append({'n':lname(l),'c':('#'+ln[l]['line_color_c']) if ln[l]['line_color_c'] else COL.get(l,'#888888'),'co':co[ln[l]['company_cd']]['company_name'],
    's':[[gidx[gkey(c)],round(pos(c)[0],5),round(pos(c)[1],5)] for c in cs],'e':[[ix[a],ix[b]] for a,b in edges[l]],'g':[[v for p in GEO[f'{l}|{a}|{b}'] for v in p] if f'{l}|{a}|{b}' in GEO else 0 for a,b in edges[l]]})
  for c in cs:
    gl=G[gidx[gkey(c)]]['l']
    if li not in gl: gl.append(li)
d={'L':L,'G':G}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('build/data.json','w',encoding='utf-8').write(s)
print(len(G),sum(1-g['o'] for g in G),len(s))
