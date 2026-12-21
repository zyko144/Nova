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
    brands=data_image('nova-shortcuts.png',264);controls=data_image('nova-controls.png',240)  # 2x of the displayed size
    hidden={canonical_url(u) for u in data.get('hidden_shortcuts',[])}
    items=[{'title':n,'url':u,'index':i,'fallback':s} for i,(n,u,s) in enumerate(shortcuts[:-1]) if canonical_url(u) not in hidden]
    for entry in data.get('shortcuts',[]):
        items=[x for x in items if canonical_url(x['url'])!=canonical_url(entry['url'])]
        icon=str(entry.get('icon',''))
        items.append({'title':entry['title'],'url':entry['url'],'index':None,'fallback':'','icon':icon if icon.startswith('data:image/png;base64,') and len(icon)<300000 and re.fullmatch(r'data:image/png;base64,[A-Za-z0-9+/=]+',icon) else ''})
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
        elif item.get('icon'):inner=f'<img class="siteIcon" alt="" src="{item["icon"]}">'
        else:inner=f'<span class="customInitial">{escape(item["title"][:1].upper())}</span>'
        tiles.append(f'<a href="{escape(item["url"],quote=True)}"><div class="tile">{inner}</div>{escape(item["title"])}</a>')
    start=template.index('<div class="links">');end=template.index('</div></main>',start)
    result=template[:start]+'<div class="links">'+''.join(tiles)+template[end:]
    result=result.replace("default-src 'none';", "default-src 'none'; img-src data:;")
    css=f'''.brandSprite{{display:block;width:44px;height:44px;background-image:url('{brands}');background-size:132px 88px;background-repeat:no-repeat}}.customInitial{{font-size:26px;color:#c7a0ff;font-weight:600}}.siteIcon{{width:36px;height:36px;border-radius:9px;object-fit:contain}}.links{{justify-content:center;gap:32px;flex-wrap:wrap}}.tile{{width:90px;height:76px;border-radius:22px}}.tile svg{{width:34px;height:34px}}.links a{{font-size:14px}}'''
    if controls:
        css+=f''':root{{--nc:url('{controls}')}}.novaControl{{display:inline-block;width:30px;height:30px;background-image:var(--nc);background-size:120px 120px;background-repeat:no-repeat}}.settings svg{{display:none}}.settings:after{{content:'';width:30px;height:30px;background-image:var(--nc);background-size:120px 120px;background-position:0 -60px}}.shield{{background:none;clip-path:none;width:30px;height:30px}}.shield:after{{content:'';width:30px;height:30px;display:block;background-image:var(--nc);background-size:120px 120px;background-position:-30px -60px}}'''
        result=result.replace('<span class="shield">✓</span>','<span class="shield"></span>')
    result=result.replace('<div class="privacy">','<a class="privacy" href="https://nova.local/vpn" style="text-decoration:none">').replace('</small></div><main>','</small></a><main>')
    prefs=data.get('preferences',{})
    if prefs.get('theme')=='black':css+='body{background:#020203}.backdrop{opacity:.2}.tile,form,.privacy{background:#09080ddf}'
    accent=prefs.get('accent','#5b9cf0')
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
    glow=accent if re.fullmatch(r'#[0-9a-fA-F]{6}',str(accent)) else '#5b9cf0'
    css+=(f'.backdrop:after{{content:"";position:absolute;inset:-20%;background:radial-gradient(45% 35% at 50% 0%,{glow}26,transparent 70%);filter:blur(16px);pointer-events:none}}'
          f'h1{{text-shadow:0 0 28px {glow}33}}'
          f'form{{position:relative;transition:border-color .2s,box-shadow .25s}}form:focus-within{{border-color:{glow}cc;box-shadow:0 0 0 1px {glow}55,0 8px 30px {glow}33}}'
          f'.tile{{position:relative;overflow:hidden;transition:border-color .18s,transform .18s,box-shadow .25s}}'
          f'.links a:hover .tile{{box-shadow:0 8px 24px {glow}33;border-color:{glow}99;transform:translateY(-2px)}}'
          f'.links a{{transition:color .2s}}.links a:hover{{color:#fff}}')
    if prefs.get('dynamic_wallpaper',False):
        # Idea 45: the home light follows the time of day.
        import time as _t
        hour=_t.localtime().tm_hour
        tint='#ff7a59' if 6<=hour<11 else '#4cc9f0' if 11<=hour<17 else '#ff4d9d' if 17<=hour<21 else '#3a2bff'
        css+=f'body:before{{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(60% 45% at 50% 105%,{tint}24,transparent 70%);z-index:0}}main{{z-index:1}}'
    if prefs.get('animations',True):
        css+=('@keyframes novaRise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}'
              'h1,p,form,.links{animation:novaRise .3s ease-out both}form{animation-delay:.04s}.links{animation-delay:.08s}'
              '@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}')
    result=re.sub(r'<a class="privacy".*?</a>','',result,flags=re.S)
    css+='.settings{left:auto;right:22px;bottom:22px;width:44px;height:44px;display:grid;place-items:center;padding:0;border-radius:13px}.settings:after{display:block;margin:0}.settings svg{display:none}'
    css+=PULSE_HOME.replace('ACC',glow)
    return result.replace('</style>',css+'</style>')

# Nova 4.7: home page in the Clipz / Pulse style (flat #05060a, one blue light, hairline borders).
PULSE_HOME='''body{background:#05060a;color:#f4f6fa;font:15px 'Segoe UI Variable Display','Segoe UI',sans-serif}
.backdrop{background:radial-gradient(55% 38% at 50% -6%,ACC2e,transparent 72%)}.backdrop:after{display:none}
main{top:20%;transform:translateX(-50%);width:min(680px,86vw)}
.logo{width:92px;height:56px;margin:0 auto 18px;filter:drop-shadow(0 6px 22px ACC40)}
h1{font-size:34px;font-weight:700;letter-spacing:-.02em;margin:0 0 6px;background:none;color:#f4f6fa;text-shadow:none}
p{font-size:15px;color:#8b93a3;margin:0 0 28px}
form{height:54px;padding:0 18px;border-radius:14px;background:#0d1017;border:1px solid rgba(255,255,255,.08);box-shadow:0 10px 30px rgba(0,0,0,.35)}
form:focus-within{border-color:ACC;box-shadow:0 0 0 3px ACC26,0 10px 30px rgba(0,0,0,.35)}
form>svg{width:19px;height:19px;margin-right:12px}input{font-size:15px;color:#f4f6fa}input::placeholder{color:#6b7280}
form button{width:22px;height:22px}
.links{margin-top:38px;gap:22px}.links a{font-size:12.5px;color:#8b93a3}.links a:hover{color:#f4f6fa}
.tile{width:64px;height:64px;margin:0 auto 9px;border-radius:16px;background:#0d1017;border:1px solid rgba(255,255,255,.06);box-shadow:none}
.tile svg,.tile .brandSprite{transform:scale(.72)}
.links a:hover .tile{background:#141821;border-color:rgba(255,255,255,.14);box-shadow:none;transform:translateY(-2px)}
.settings{background:#0d1017;border:1px solid rgba(255,255,255,.08);box-shadow:none;border-radius:12px}.settings:hover{background:#141821}
.settings:after{display:none!important}.settings svg{display:block!important;width:20px;height:20px}
body:before{display:none}'''
