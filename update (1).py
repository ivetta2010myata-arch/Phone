import datetime,json,re,zlib,struct,urllib.request,urllib.parse,email.utils,xml.etree.ElementTree as ET
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'PhoneRating/1.0 (personal app)'}),timeout=30).read()
try:
    news=[]
    for i in ET.fromstring(get('https://www.gsmarena.com/rss-news-reviews.php3')).iter('item'):
        d=i.findtext('pubDate') or ''
        try: d=email.utils.parsedate_to_datetime(d).strftime('%d.%m.%Y')
        except Exception: pass
        news.append({'title':i.findtext('title'),'link':i.findtext('link'),'date':d})
    json.dump(news[:30],open('news.json','w'))
except Exception as e: print('news:',e)
db=json.load(open('phones.json'))
# Новинки из TechAPI (данные CC BY-SA 4.0)
BRANDS='apple samsung google xiaomi redmi poco honor oppo vivo oneplus motorola huawei nothing realme infinix tecno iqoo'.split()
def norm(n):
    n=re.sub(r'\(\d+\s*GB[^)]*\)','',n.lower().replace('+','plus'))
    return re.sub(r'\b(samsung|google|xiaomi|motorola|apple|5g)\b|[^a-z0-9]','',n)
def convert(p):
    d,s,soc=p.get('display') or {},p.get('score') or {},p.get('soc') or {}
    main=next((c for c in p.get('cameras') or [] if c.get('type')=='main'),{})
    mp=main.get('mp') or (re.match(r'\s*(\d+)',main.get('raw') or '') or [0,0])[1]
    hz=d.get('refresh_hz') or (re.search(r'(\d+)\s*Hz',str(d.get('type'))) or [0,60])[1]
    date=p.get('release_date') or ''
    need=[p.get('msrp_usd'),d.get('size_inch'),soc.get('name'),p.get('ram_gb'),p.get('storage_options_gb'),mp,
          p.get('battery_mah'),p.get('charging_wired_w'),p.get('weight_g'),s.get('performance'),s.get('camera')]
    if date<'2025' or not all(need) or 'TD-LTE' in p['name']: return None
    ip=re.search(r'\d\d',p.get('ip_rating') or '')
    return [p['name'],int(date[:4]),round(need[0]),need[1],int(hz),need[2],round(need[9]),need[3],min(need[4]),
            round(float(mp)),round(need[10]),need[6],round(need[7]),int(ip[0]) if ip else 0,round(need[8])]
found={}
for b in BRANDS:
    try:
        items=json.loads(get(f'https://gettechapi.github.io/TechAPI/v1/smartphones/all/{b}.json'))['results']
        items.sort(key=lambda p:not p.get('verified'))
        for p in items:
            r=convert(p)
            if r: found.setdefault(norm(r[0]),r)
    except Exception as e: print(b,e)
have={norm(r[0]):r for r in db['rows']}
# приводим их баллы мощности (6) и камеры (10) к шкале уже имеющихся телефонов
for i in (6,10):
    diff=sorted(have[k][i]-found[k][i] for k in found if k in have)
    shift=diff[len(diff)//2] if diff else 0
    for k,r in found.items():
        if k not in have: r[i]=max(0,min(100,r[i]+shift))
new=[r for k,r in found.items() if k not in have]
db['rows']+=new
print('Добавлено из TechAPI:',len(new))
# --- автозагрузка из TechAPI (данные CC BY-SA 4.0) ---
def norm(n):
    n=n.lower().replace('+',' plus ')
    n=re.sub(r'\b(samsung|apple|google|xiaomi|motorola|5g)\b','',n)
    return re.sub(r'[^a-z0-9]','',n)
have={norm(r[0]) for r in db['rows']}
soc_perf={r[5]:r[6] for r in db['rows']}
today=datetime.date.today().isoformat()
found=[]
for brand in 'samsung apple xiaomi redmi poco google honor oneplus oppo vivo motorola huawei nothing realme iqoo tecno infinix sony asus nubia redmagic'.split():
    try: items=json.loads(get('https://gettechapi.github.io/TechAPI/v1/smartphones/all/%s.json'%brand))['results']
    except Exception as e:
        print(brand,e); continue
    for p in items:
        try:
            name,date,price=p['name'],p.get('release_date') or '',p.get('msrp_usd')
            if not ('2023-01-01'<=date<=today) or not price: continue
            if re.search(r'\(\d+ ?GB|TD-LTE|Dual SIM|Edition Global',name): continue
            d,soc=p.get('display') or {},p.get('soc') or {}
            chip=re.sub('^MediaTek ','',soc.get('name') or '')
            perf=(p.get('score') or {}).get('performance') or soc_perf.get(chip)
            cams=[c for c in p.get('cameras') or [] if c.get('type')!='selfie']
            main=next((c for c in cams if c.get('type')=='main' and c.get('mp')),None)
            need=[chip,perf,main,d.get('size_inch'),d.get('refresh_hz'),p.get('ram_gb'),p.get('storage_options_gb'),p.get('battery_mah'),p.get('charging_wired_w'),p.get('weight_g')]
            if not all(need): continue
            types={c.get('type') for c in cams}
            cam=min(92,round(32+12*bool(main.get('ois'))+10*('telephoto' in types)+6*('ultrawide' in types)+min(price,1300)/45))
            ip=re.search(r'\d{2}',p.get('ip_rating') or '')
            found.append((date,[name,int(date[:4]),round(price),d['size_inch'],round(d['refresh_hz']),chip,round(perf),p['ram_gb'],min(p['storage_options_gb']),round(main['mp']),cam,p['battery_mah'],round(p['charging_wired_w']),int(ip.group()) if ip else 0,round(p['weight_g'])]))
        except Exception as e: print('skip',p.get('name'),e)
added=0
for date,row in sorted(found,key=lambda x:x[0],reverse=True):
    if norm(row[0]) in have or added>=400: continue
    have.add(norm(row[0])); db['rows'].append(row); added+=1
print('added',added)
db['images']={}
for row in db['rows']:
    try:
        q=urllib.parse.urlencode({'action':'query','prop':'pageimages','piprop':'thumbnail','pithumbsize':250,'redirects':1,'format':'json','titles':row[0]})
        for p in json.loads(get('https://en.wikipedia.org/w/api.php?'+q))['query']['pages'].values():
            if 'thumbnail' in p: db['images'][row[0]]=p['thumbnail']['source']
    except Exception as e: print(row[0],e)
json.dump(db,open('phones.json','w'))
def png(n):
    def px(x,y):
        u,v=x/n,y/n
        if .33<u<.67 and .2<v<.8:
            if any((u-.42)**2+(v-c)**2<.0025 for c in(.29,.42)): return (193,95,60)
            return (250,249,245)
        return (193,95,60)
    raw=b''.join(b'\0'+bytes(c for x in range(n) for c in px(x,y)) for y in range(n))
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(f'icon{n}.png','wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>2I5B',n,n,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
png(192);png(512)
