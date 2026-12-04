"""Public URL identities shared with the YORU extension. No private player APIs."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode
DEFINITIONS=json.loads((Path(__file__).parent/'yoru_platforms.json').read_text(encoding='utf-8'))
def identify(value):
    try:
        url=urlsplit(value);host=url.hostname or ''
        if url.scheme!='https' or url.username or url.password or url.port not in (None,443):return None
        service=next((d for d in DEFINITIONS if any(host==h or host.endswith('.'+h) for h in d['domains'])),None)
        if not service:return None
        query=parse_qs(url.query);content=''
        if service['id']=='youtube':
            candidate=url.path.split('/')[1] if host=='youtu.be' else query.get('v',[''])[0] if url.path=='/watch' else ''
            if re.fullmatch(r'[a-zA-Z0-9_-]{11}',candidate):content=candidate
        if service['id']=='prime' and re.fullmatch(r'amzn1\.dv\.gti\.[a-zA-Z0-9-]+',query.get('gti',[''])[0]):content=query['gti'][0]
        if not content:
            for pattern in service['watch']:
                match=re.search(pattern,url.path,re.I)
                if match:content=match[1];break
        canonical='https://'+host+url.path.rstrip('/')
        if service['id']=='youtube' and content:canonical='https://www.youtube.com/watch?v='+content
        if service['id']=='prime' and content.startswith('amzn1.'):canonical+='?'+urlencode({'gti':content})
        return dict(id=service['id'],name=service['name'],watch=bool(content),key=service['id']+':'+content if content else '',url=canonical)
    except (ValueError,TypeError,AttributeError,IndexError):return None
def media_url(value):
    item=identify(value)
    return item['url'] if item and item['watch'] else None
def same_media(a,b):
    x,y=identify(a),identify(b)
    if x and y and x['watch'] and y['watch']:return x['key']==y['key']
    try:
        x,y=urlsplit(a),urlsplit(b)
        return (x.scheme,x.netloc,x.path.rstrip('/'))==(y.scheme,y.netloc,y.path.rstrip('/'))
    except (ValueError,TypeError):return False
