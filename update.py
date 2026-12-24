import json,re,zlib,struct,urllib.request,urllib.parse,email.utils,xml.etree.ElementTree as ET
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
