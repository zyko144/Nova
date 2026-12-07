import base64,re
from functools import lru_cache
from pathlib import Path
from html import escape
from urllib.parse import urlsplit,urlunsplit
from PySide6.QtGui import QImage
from PySide6.QtCore import QByteArray,QBuffer,QIODevice,Qt

def canonical_url(url):
    parts=urlsplit(url)
    return urlunsplit((parts.scheme.lower(),parts.netloc.lower(),'' if parts.path=='/' else parts.path,parts.query,parts.fragment))

@lru_cache(maxsize=4)
def data_image(name,width):
    image=QImage(str(Path(__file__).parent/'assets'/name))
    if image.isNull():return ''
    if name=='nova-controls.png':
        alpha=image.createAlphaMask().convertToFormat(QImage.Format.Format_Grayscale8)
        alpha.invertPixels()
        image.setAlphaChannel(alpha)
    image=image.scaledToWidth(width,Qt.TransformationMode.SmoothTransformation)
    array=QByteArray();buffer=QBuffer(array);buffer.open(QIODevice.OpenModeFlag.WriteOnly);image.save(buffer,'PNG')
    return 'data:image/png;base64,'+base64.b64encode(bytes(array)).decode()

def build_home(template,shortcuts,data):
    brands=data_image('nova-shortcuts.png',384);controls=data_image('nova-controls.png',384)
    hidden={canonical_url(u) for u in data.get('hidden_shortcuts',[])}
    items=[{'title':n,'url':u,'index':i,'fallback':s} for i,(n,u,s) in enumerate(shortcuts[:-1]) if canonical_url(u) not in hidden]
    for entry in data.get('shortcuts',[]):
        items=[x for x in items if canonical_url(x['url'])!=canonical_url(entry['url'])]
        items.append({'title':entry['title'],'url':entry['url'],'index':None,'fallback':''})
    items=items[:8]+[{'title':'Ajouter','url':'https://nova.local/add','index':5,'fallback':shortcuts[-1][2]}]
    for item in items:
        if item['title']=='Google':item.update(title='Nova Search',url=data.get('nova_search_base','https://nova.local/') if data.get('preferences',{}).get('search_engine','Google')=='Nova Search' else 'https://www.google.com/',index=None)
    tiles=[]
    for item in items:
        if item['title']=='Nova Search':
            from design import LOGO
            inner=LOGO
        elif brands and item['index'] is not None:
            i=item['index'];inner=f'<span class="brandSprite" style="background-position:{-(i%3)*44}px {-(i//3)*44}px"></span>'
        else:inner=f'<span class="customInitial">{escape(item["title"][:1].upper())}</span>'
        tiles.append(f'<a href="{escape(item["url"],quote=True)}"><div class="tile">{inner}</div>{escape(item["title"])}</a>')
    start=template.index('<div class="links">');end=template.index('</div></main>',start)
    result=template[:start]+'<div class="links">'+''.join(tiles)+template[end:]
    result=result.replace("default-src 'none';", "default-src 'none'; img-src data:;")
    css=f'''.brandSprite{{display:block;width:44px;height:44px;background-image:url('{brands}');background-size:132px 88px;background-repeat:no-repeat}}.customInitial{{font-size:26px;color:#c7a0ff;font-weight:600}}.links{{justify-content:center;gap:32px;flex-wrap:wrap}}.tile{{width:90px;height:76px;border-radius:22px}}.tile svg{{width:34px;height:34px}}.links a{{font-size:14px}}'''
    if controls:
        css+=f'''.novaControl{{display:inline-block;width:30px;height:30px;background-image:url('{controls}');background-size:120px 120px;background-repeat:no-repeat}}.settings svg{{display:none}}.settings:after{{content:'';width:30px;height:30px;background-image:url('{controls}');background-size:120px 120px;background-position:0 -60px}}.shield{{background:none;clip-path:none;width:30px;height:30px}}.shield:after{{content:'';width:30px;height:30px;display:block;background-image:url('{controls}');background-size:120px 120px;background-position:-30px -60px}}'''
        result=result.replace('<span class="shield">✓</span>','<span class="shield"></span>')
    result=result.replace('<div class="privacy">','<a class="privacy" href="https://nova.local/vpn" style="text-decoration:none">').replace('</small></div><main>','</small></a><main>')
    prefs=data.get('preferences',{})
    if prefs.get('theme')=='black':css+='body{background:#020203}.backdrop{opacity:.2}.tile,form,.privacy{background:#09080ddf}'
    accent=prefs.get('accent','#9338ff')
    if re.fullmatch(r'#[0-9a-fA-F]{6}',accent):css+=f'form{{border-color:{accent}66}}.tile:hover{{border-color:{accent}}}'
    engine=prefs.get('search_engine','Nova Search')
    if engine=='Nova Search':result=result.replace('https://www.google.com/search',escape(data.get('nova_search_base','https://nova.local/')+'search',quote=True))
    if engine=='DuckDuckGo':result=result.replace('https://www.google.com/search','https://duckduckgo.com/')
    elif engine=='Bing':result=result.replace('https://www.google.com/search','https://www.bing.com/search')
    allowed={'Nova Search':data.get('nova_search_base','https://nova.local/'),'DuckDuckGo':'https://duckduckgo.com/','Bing':'https://www.bing.com/','Google':'https://www.google.com/'}[engine if engine in ('Nova Search','DuckDuckGo','Bing','Google') else 'Nova Search']
    origin=urlsplit(allowed);result=result.replace('form-action https://www.google.com;','form-action '+escape(origin.scheme+'://'+origin.netloc,quote=True)+';')
    from home_suggestions import decorate
    result=decorate(result,data)
    css+=':root{color-scheme:dark}'
    glow=accent if re.fullmatch(r'#[0-9a-fA-F]{6}',str(accent)) else '#9338ff'
    css+=(f'.backdrop:after{{content:"";position:absolute;inset:-20%;background:radial-gradient(40% 30% at 30% 60%,{glow}33,transparent 70%),radial-gradient(35% 25% at 70% 45%,{glow}26,transparent 70%);filter:blur(10px);pointer-events:none}}'
          f'h1{{text-shadow:0 0 34px {glow}55}}'
          f'form{{position:relative;transition:border-color .2s,box-shadow .25s}}form:focus-within{{border-color:{glow};box-shadow:0 0 0 1px {glow}88,0 0 38px {glow}55,inset 0 0 22px {glow}1f}}'
          f'.tile{{position:relative;overflow:hidden;transition:border-color .18s,transform .18s,box-shadow .25s}}.tile:before{{content:"";position:absolute;inset:0;background:linear-gradient(110deg,transparent 30%,{glow}40 50%,transparent 70%);transform:translateX(-120%)}}'
          f'.links a:hover .tile{{box-shadow:0 8px 30px {glow}55,0 0 0 1px {glow}aa;transform:translateY(-4px)}}.links a:hover .tile:before{{transform:translateX(120%);transition:transform .7s ease}}'
          f'.links a{{transition:color .2s}}.links a:hover{{color:#fff;text-shadow:0 0 14px {glow}}}')
    if prefs.get('animations',True):
        css+=('@keyframes novaAurora{0%{transform:translate3d(-6%,0,0) scale(1)}50%{transform:translate3d(6%,-3%,0) scale(1.08)}100%{transform:translate3d(-6%,0,0) scale(1)}}'
              '@keyframes novaBreath{0%,100%{filter:drop-shadow(0 0 18px #7a14ff55)}50%{filter:drop-shadow(0 0 34px #a050ffaa)}}'
              '@keyframes novaRise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}'
              '.backdrop:after{animation:novaAurora 16s ease-in-out infinite}.logo{animation:novaBreath 5s ease-in-out infinite}'
              'h1,p,form,.links{animation:novaRise .6s cubic-bezier(.2,.8,.2,1) both}p{animation-delay:.06s}form{animation-delay:.12s}.links{animation-delay:.2s}'
              '@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}')
    result=re.sub(r'<a class="privacy".*?</a>','',result,flags=re.S)
    css+='.settings{left:auto;right:22px;bottom:22px;width:44px;height:44px;display:grid;place-items:center;padding:0;border-radius:13px}.settings:after{display:block;margin:0}.settings svg{display:none}'
    return result.replace('</style>',css+'</style>')
