LOGO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 120"><defs><linearGradient id="n" x2=".8" y2="1"><stop stop-color="#8cc4ff"/><stop offset=".5" stop-color="#4f8ff0"/><stop offset="1" stop-color="#2563d9"/></linearGradient></defs><path fill="url(#n)" d="M4 108C21 77 44 13 72 9c32-5 36 60 49 58 14-3 47-54 75-60-24 39-48 100-79 101-31 1-31-60-44-61C59 46 36 91 4 108Z"/><path fill="#0b2a63" d="M4 108 63 62c12-10 16 4 27 18-9-32-13-48-24-29Z"/><path fill="#0f3478" d="M97 24c16 36 19 48 30 35l69-52-71 30c-9 3-19-4-28-13Z"/></svg>'''

def render_home(data):
    from home_assets import build_home
    return build_home(HOME,SHORTCUTS,data)

ICONS = {
 'microphone':'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/>',
 'tabs':'<path d="M8 3h13v13M3 8h13v13H3Z"/>',
 'history':'<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7M12 7v6l4 2"/>',
 'private':'<path d="M20 15a8 8 0 0 1-11-11A8.5 8.5 0 1 0 20 15Z"/>',
 'lock':'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/>',
 'page':'<path d="M14 3H5v18h14V8Zm0 0v5h5M8 12h8M8 16h6"/>',
 'folder':'<path d="M3 7h7l2 2h9v12H3Z"/><path d="M3 7V4h7l2 3h7v2"/>',
 'import':'<path d="M12 3v12m-4-4 4 4 4-4M4 17v4h16v-4"/>',
 'trash':'<path d="M4 6h16M9 3h6M6 6l1 15h10l1-15M10 10v7M14 10v7"/>',
 'translate':'<path d="M3 5h12M9 3v2M5 5c0 6 5 10 9 11M13 5c-1 5-4 9-9 12M14 21l4-10 4 10M16 17h4"/>',
 'capture':'<path d="M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5"/><rect x="7" y="7" width="10" height="10" rx="2"/>',
 'notes':'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',
 'sound':'<path d="m11 5-6 5H2v4h3l6 5ZM15 8c3 2 3 6 0 8M18 5c5 4 5 10 0 14"/>',
 'display':'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
 'focus':'<path d="M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6"/><circle cx="12" cy="12" r="3"/>',
 'performance':'<path d="m13 2-9 12h7l-1 8 10-13h-7Z"/>',
 'info':'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v.1"/>',
 'copy':'<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V3H3v14h5"/>',
 'paste':'<path d="M8 5H4v16h16V5h-4"/><rect x="8" y="3" width="8" height="4" rx="1"/><path d="M8 12h8M8 16h6"/>',
 'pin':'<path d="m8 3 9 0-1 6 4 4H5l4-4ZM12 13v9"/>',
 'sleep':'<path d="M4 7h7l-7 10h7M15 3h6l-6 8h6"/>',

 'shield':'<path d="M12 2 3 6v6c0 5 9 10 9 10s9-5 9-10V6Z"/><path d="m8 12 3 3 5-6"/>',
 'menu':'<path d="M4 6h16M4 12h16M4 18h16"/>',
 'back':'<path d="m14 5-7 7 7 7M7 12h14"/>',
 'forward':'<path d="m10 5 7 7-7 7M17 12H3"/>',
 'reload':'<path d="M20 8a8 8 0 1 0 .3 8M20 3v6h-6"/>',
 'home':'<path d="m3 11 9-8 9 8M6 9v12h5v-7h3v7h5V9"/>',
 'star':'<path d="m12 3 2.8 5.8 6.4.9-4.6 4.5 1.1 6.3L12 17.5l-5.7 3 1.1-6.3L2.8 9.7l6.4-.9Z"/>',
 'download':'<path d="M12 3v13m-5-5 5 5 5-5M5 21h14"/>',
 'extensions':'<path d="M9 4h6v4c5-3 7 4 2 4h-2v8h-5v-3c0-4-6-4-6 0v3H2v-8h4C3 7 9 5 9 9Z"/>',
 'profile':'<circle cx="12" cy="12" r="10"/><circle cx="12" cy="9" r="3"/><path d="M5 20c0-8 14-8 14 0"/>',
 'settings':'<path d="m10 2 4 0 1 3 3 1 3 3-2 3 1 4-3 2-3-1-2 4-4-1-1-3-4-1-1-4 3-2-1-4 3-2Z"/><circle cx="12" cy="11" r="3"/>',
 'plus':'<path d="M12 4v16M4 12h16"/>',
 'close':'<path d="m6 6 12 12M18 6 6 18"/>',
 'min':'<path d="M5 12h14"/>',
 'max':'<rect x="5" y="5" width="14" height="14" rx="2"/>',
 'search':'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
 'video':'<rect x="3" y="5" width="18" height="14" rx="4"/><path d="m10 9 5 3-5 3Z"/>',
}
def svg_icon(name,color='#c3cad6'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'

# Nova 4.5 icon set: rounded 24px line icons, drawn for Nova.
ICONS.update({
 'back':'<path d="M19 12H5.5"/><path d="m11 5.5-6.5 6.5 6.5 6.5"/>',
 'forward':'<path d="M5 12h13.5"/><path d="m13 5.5 6.5 6.5-6.5 6.5"/>',
 'reload':'<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3"/><path d="M19.5 4.5v4.2h-4.2"/>',
 'home':'<path d="M4 10.5 12 4l8 6.5"/><path d="M6 9v9.5a1.5 1.5 0 0 0 1.5 1.5H10v-5.5h4V20h2.5a1.5 1.5 0 0 0 1.5-1.5V9"/>',
 'star':'<path d="m12 3.6 2.55 5.17 5.7.83-4.12 4.02.97 5.68L12 16.6l-5.1 2.7.97-5.68L3.75 9.6l5.7-.83Z"/>',
 'download':'<path d="M12 4v11"/><path d="m7.5 10.5 4.5 4.5 4.5-4.5"/><path d="M5 19.5h14"/>',
 'extensions':'<path d="M10 4.5a2 2 0 0 1 4 0V6h3.5A1.5 1.5 0 0 1 19 7.5V11h-1.5a2 2 0 0 0 0 4H19v3.5a1.5 1.5 0 0 1-1.5 1.5H14v-1.5a2 2 0 0 0-4 0V20H6.5A1.5 1.5 0 0 1 5 18.5V15h1.5a2 2 0 0 0 0-4H5V7.5A1.5 1.5 0 0 1 6.5 6H10Z"/>',
 'profile':'<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="10" r="3"/><path d="M6.8 18.2c1.2-2 3-3 5.2-3s4 1 5.2 3"/>',
 'settings':'<path d="M12 3.2 13.6 5l2.4-.3.8 2.3 2.2 1-.6 2.4L20 12l-1.6 1.6.6 2.4-2.2 1-.8 2.3-2.4-.3L12 20.8 10.4 19l-2.4.3-.8-2.3-2.2-1 .6-2.4L4 12l1.6-1.6L5 8l2.2-1 .8-2.3 2.4.3Z"/><circle cx="12" cy="12" r="3.2"/>',
 'menu':'<path d="M4.5 7h15M4.5 12h15M4.5 17h15"/>',
 'plus':'<path d="M12 5v14M5 12h14"/>',
 'close':'<path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>',
 'min':'<path d="M6 12h12"/>',
 'max':'<rect x="5.5" y="5.5" width="13" height="13" rx="2.5"/>',
 'search':'<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.5 15.5 4.5 4.5"/>',
 'video':'<rect x="3.5" y="5.5" width="17" height="13" rx="3.5"/><path d="m10.3 9.3 4.6 2.7-4.6 2.7Z"/>',
 'shield':'<path d="M12 3.2 5 6v5.6c0 4.3 3 7.4 7 9.2 4-1.8 7-4.9 7-9.2V6Z"/><path d="m9 12 2.2 2.2L15.2 10"/>',
 'tabs':'<rect x="3.5" y="7" width="13" height="12.5" rx="2.5"/><path d="M7.5 4.5h10.5A2.5 2.5 0 0 1 20.5 7v10"/>',
 'history':'<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3"/><path d="M4.5 4.5v4h4"/><path d="M12 8v4.3l3 1.8"/>',
 'info':'<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><path d="M12 7.6v.1"/>',
 'performance':'<path d="M13.2 3.5 5.5 13.5h6l-.9 7 7.9-10.2h-6.1Z"/>',
 'palette':'<path d="M12 3.5a8.5 8.5 0 0 0 0 17c1.2 0 1.8-.8 1.8-1.7 0-1.3-1.1-1.6-1.1-2.7 0-.9.7-1.6 1.6-1.6h2.2a4 4 0 0 0 4-4C20.5 6.8 16.7 3.5 12 3.5Z"/><circle cx="7.8" cy="11" r="1.1"/><circle cx="10.2" cy="7.4" r="1.1"/><circle cx="14.6" cy="7.6" r="1.1"/>',
 'key':'<circle cx="8" cy="15.5" r="4"/><path d="m10.9 12.6 8.6-8.6"/><path d="m16.5 7 2.5 2.5"/><path d="m14.5 9 1.8 1.8"/>',
 'install':'<rect x="3.5" y="4.5" width="17" height="12" rx="2.5"/><path d="M12 7.5v5.5"/><path d="m9.5 10.5 2.5 2.5 2.5-2.5"/><path d="M8.5 20h7"/>',
 'installed':'<rect x="3.5" y="4.5" width="17" height="12" rx="2.5"/><path d="m9 10.6 2.2 2.2 4-4"/><path d="M8.5 20h7"/>',
 'zoom':'<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.5 15.5 4.5 4.5M8.3 10.8h5M10.8 8.3v5"/>',
 'link':'<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
 'bell':'<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15Z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/>',
 'sparkle':'<path d="M12 3.5c.6 4.2 2.3 5.9 6.5 6.5-4.2.6-5.9 2.3-6.5 6.5-.6-4.2-2.3-5.9-6.5-6.5 4.2-.6 5.9-2.3 6.5-6.5Z"/><path d="M18.5 15.5c.3 1.8 1 2.5 2.8 2.8-1.8.3-2.5 1-2.8 2.8-.3-1.8-1-2.5-2.8-2.8 1.8-.3 2.5-1 2.8-2.8Z"/>',
 'lock':'<rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/><path d="M12 14.5v2"/>',
 'trash':'<path d="M4.5 7h15"/><path d="M9.5 4h5"/><path d="M6.5 7l.8 11.6A1.5 1.5 0 0 0 8.8 20h6.4a1.5 1.5 0 0 0 1.5-1.4L17.5 7"/><path d="M10.2 10.5v6M13.8 10.5v6"/>',
})

# Nova 4.5 toolbar icons v2: Fluent-like solid line icons, uniform colour.
ICONS.update({
 'back':'<path d="M19 12H5"/><path d="M11.5 5.5 5 12l6.5 6.5"/>',
 'forward':'<path d="M5 12h14"/><path d="M12.5 5.5 19 12l-6.5 6.5"/>',
 'reload':'<path d="M18.4 9A7 7 0 1 0 19 13.5"/><path d="M19 4.8V9h-4.2"/>',
 'home':'<path d="M4.5 10.6 12 4.5l7.5 6.1V18a2 2 0 0 1-2 2h-3v-5.2h-5V20h-3a2 2 0 0 1-2-2Z"/>',
 'star':'<path d="M12 4.2l2.3 4.7 5.2.75-3.75 3.65.9 5.15L12 16.03l-4.65 2.42.9-5.15L4.5 9.65l5.2-.75Z"/>',
 'download':'<path d="M12 4.5v10"/><path d="m7.8 10.6 4.2 4.2 4.2-4.2"/><path d="M5 19.5h14"/>',
 'extensions':'<path d="M9.5 5.5a2.5 2.5 0 0 1 5 0V7h3a1.5 1.5 0 0 1 1.5 1.5v3h-1.5a2.5 2.5 0 0 0 0 5H19v2a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 18.5v-10A1.5 1.5 0 0 1 6.5 7h3Z"/>',
 'profile':'<circle cx="12" cy="8.6" r="3.6"/><path d="M4.8 19.5c1-3.6 3.8-5.4 7.2-5.4s6.2 1.8 7.2 5.4"/>',
 'settings':'<circle cx="12" cy="12" r="6.4"/><circle cx="12" cy="12" r="2.6"/><path stroke-width="2.6" d="M18.84 14.83L20.68 15.60M14.83 18.84L15.60 20.68M9.17 18.84L8.40 20.68M5.16 14.83L3.32 15.60M5.16 9.17L3.32 8.40M9.17 5.16L8.40 3.32M14.83 5.16L15.60 3.32M18.84 9.17L20.68 8.40"/>',
 'menu':'<path d="M5 7h14M5 12h14M5 17h14"/>',
 'plus':'<path d="M12 5.5v13M5.5 12h13"/>',
 'close':'<path d="m7 7 10 10M17 7 7 17"/>',
 'min':'<path d="M6.5 12h11"/>',
 'max':'<rect x="6" y="6" width="12" height="12" rx="2.2"/>',
 'search':'<circle cx="10.8" cy="10.8" r="5.8"/><path d="m15.2 15.2 4.3 4.3"/>',
 'video':'<rect x="3.8" y="6" width="16.4" height="12" rx="3"/><path d="M10.4 9.6v4.8l4-2.4Z" fill="currentColor"/>',
 'shield':'<path d="M12 4 5.5 6.4v5c0 4 2.8 6.9 6.5 8.6 3.7-1.7 6.5-4.6 6.5-8.6v-5Z"/><path d="m9.2 12 2 2 3.8-3.9"/>',
})

# Nova 4.7: Lucide-style line icons, same family as Clipz and the Pulse launcher.
ICONS.update({
 'back':'<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
 'forward':'<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
 'reload':'<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
 'home':'<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 'download':'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
 'extensions':'<rect width="7" height="7" x="3" y="3" rx="1.5"/><rect width="7" height="7" x="14" y="3" rx="1.5"/><rect width="7" height="7" x="14" y="14" rx="1.5"/><rect width="7" height="7" x="3" y="14" rx="1.5"/>',
 'profile':'<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
 'settings':'<path d="M20 7h-9"/><path d="M14 17H5"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/>',
 'menu':'<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
 'shield':'<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
 'video':'<rect width="20" height="15" x="2" y="7" rx="2"/><path d="m17 2-5 5-5-5"/>',
 'plus':'<path d="M5 12h14"/><path d="M12 5v14"/>',
 'close':'<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
 'min':'<path d="M5 12h14"/>',
 'max':'<rect width="13" height="13" x="5.5" y="5.5" rx="2"/>',
 'search':'<circle cx="11" cy="11" r="7.5"/><path d="m21 21-4.3-4.3"/>',
 'star':'<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
 'tabs':'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20"/><path d="M9 4v5"/>',
 'history':'<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
 'performance':'<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
 'info':'<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
 'trash':'<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
 'lock':'<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
 'key':'<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z"/><circle cx="16.5" cy="7.5" r=".5"/>',
 'palette':'<path d="M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z"/><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/>',
})

GRADIENT_STOPS=('#cfe3ff','#8cc4ff','#5b9cf0')

def svg_icon(name,color='#c3cad6',gradient=False,width=1.75):
    stroke=color
    defs=''
    if gradient:
        a,b,c=gradient if isinstance(gradient,tuple) else GRADIENT_STOPS
        defs=f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{a}"/><stop offset=".55" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient></defs>'
        stroke='url(#g)'
    body=ICONS[name].replace('currentColor',color if not gradient else 'url(#g)')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{defs}{body}</svg>'

BACKGROUND = ''

SHORTCUTS = [
('YouTube','https://www.youtube.com','<svg viewBox="0 0 48 48"><rect x="2" y="8" width="44" height="32" rx="10" fill="#ff001b"/><path d="m20 16 14 8-14 8" fill="white"/></svg>'),
('Google','https://www.google.com','<svg viewBox="0 0 48 48"><path d="M44 24H25" stroke="#4285f4" stroke-width="9"/><path d="M39 10A19 19 0 0 0 8 15" fill="none" stroke="#ea4335" stroke-width="9"/><path d="M8 15a19 19 0 0 0 0 18" fill="none" stroke="#fbbc05" stroke-width="9"/><path d="M8 33a19 19 0 0 0 30 5" fill="none" stroke="#34a853" stroke-width="9"/><path d="M38 38a19 19 0 0 0 6-14" fill="none" stroke="#4285f4" stroke-width="9"/></svg>'),
('Twitch','https://www.twitch.tv','<svg viewBox="0 0 48 48"><path d="M7 4h37v27L31 44H21l-8 4v-9H4V14Z" fill="#9146ff"/><path d="M13 9v25h9v7l7-7h7l5-6V9Z" fill="white"/><path d="M24 15v12m9-12v12" stroke="#9146ff" stroke-width="4"/></svg>'),
('Netflix','https://www.netflix.com','<svg viewBox="0 0 48 48"><path d="M12 3h9v42h-9m15-42h9v42h-9" fill="#a60014"/><path d="m12 3 15 42h9L21 3" fill="#ec0825"/></svg>'),
('Discord','https://discord.com','<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="23" fill="#5865f2"/><path d="M14 14 9 33l9 4 2-4h8l2 4 9-4-5-19-6-2-1 3h-6l-1-3Z" fill="white"/><ellipse cx="19" cy="25" rx="3" ry="4" fill="#5865f2"/><ellipse cx="29" cy="25" rx="3" ry="4" fill="#5865f2"/></svg>'),
('Ajouter','https://nova.local/add',svg_icon('plus','#5b9cf0'))]

HOME = '''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action https://www.google.com; base-uri 'none'"><title>Nouvel onglet</title><style>
*{box-sizing:border-box}body{margin:0;height:100vh;overflow:hidden;background:radial-gradient(ellipse at 50% 70%,#13062d 0,#030208 65%);color:#f3edff;font:16px 'Segoe UI',sans-serif}.backdrop{position:absolute;inset:0;pointer-events:none}.backdrop>svg{width:100%;height:100%}main{position:absolute;top:15.3%;left:50%;transform:translateX(-50%) scale(.93);transform-origin:top center;width:min(850px,85vw);text-align:center}.logo{width:190px;height:120px;margin:0 auto 13px;filter:drop-shadow(0 0 20px #7a14ff55)}h1{font-size:48px;font-weight:600;line-height:1.2;margin:12px 0 6px;background:linear-gradient(100deg,#b697f2,#fff 62%);background-clip:text;color:transparent}p{font-size:22px;color:#b8a4df;margin:6px 0 22px}form{display:flex;align-items:center;height:68px;padding:0 24px;border-radius:38px;background:linear-gradient(110deg,#100b20ee,#0b0815f5);border:1px solid #5a2585;box-shadow:0 0 50px #7015ff18}form>svg{width:26px;height:26px;margin-right:18px}input{min-width:0;flex:1;font:19px 'Segoe UI';color:#f1e9ff;background:transparent;outline:0;border:0}input::placeholder{color:#a38fc8}button{background:none;color:#d7c5ff;border:0;cursor:pointer}form button{width:30px;height:30px;padding:0}form button svg{width:100%;height:100%;transform:rotate(180deg)}.links{display:flex;justify-content:space-between;gap:20px;margin-top:50px}.links a{color:white;text-decoration:none;font-size:16px}.tile{width:108px;height:90px;display:grid;place-items:center;background:linear-gradient(140deg,#100a20,#17102bee);border:1px solid #402367;border-radius:25px;margin-bottom:8px;transition:border-color .15s,transform .15s}.tile:hover{border-color:#a045ff;transform:translateY(-3px)}.tile svg{width:48px;height:48px}.privacy{position:absolute;right:22px;top:26px;width:250px;border:1px solid #332047;border-radius:22px;background:#100c1bcc;padding:16px 18px;color:#e2d7f7;font-size:15px}.privacy .line{display:flex;align-items:center;gap:10px}.privacy small{display:block;color:#9d8eb5;font-size:13px;margin:12px 0 0 34px}.shield{width:25px;height:29px;background:#6722a5;clip-path:polygon(50% 0,95% 18%,87% 68%,50% 100%,13% 68%,5% 18%);display:grid;place-items:center;color:#fff}.settings{position:absolute;left:22px;bottom:24px;width:56px;height:56px;border:1px solid #502078;border-radius:19px;background:#100a1c;display:grid;place-items:center;box-shadow:0 0 25px #690f8b22}.settings svg{width:28px;height:28px}@media(max-height:580px){main{top:9%}.logo{height:85px;width:145px}h1{font-size:38px}.links{margin-top:30px}}@media(max-width:900px){.privacy{display:none}.tile{width:75px;height:75px}.links{gap:8px}}
</style><div class="backdrop">''' + BACKGROUND + '''</div><div class="privacy"><div class="line"><span class="shield">✓</span>Protection du moteur</div><small>VPN non configuré</small></div><main><div class="logo">''' + LOGO + '''</div><h1>Nova</h1><p>Naviguez sans limites.</p><form action="https://www.google.com/search">''' + svg_icon('search') + '''<input name="q" placeholder="Rechercher sur le web..." aria-label="Recherche" required><button aria-label="Rechercher">''' + svg_icon('back') + '''</button></form><div class="links">''' + ''.join(f'<a href="{url}"><div class="tile">{icon}</div>{name}</a>' for name,url,icon in SHORTCUTS) + '''</div></main><a class="settings" href="https://nova.local/settings" aria-label="Paramètres">''' + svg_icon('settings') + '''</a></html>'''
