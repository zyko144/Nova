"""Shared, keyboard-accessible menus with consistent icon sizing and sections."""
from PySide6.QtCore import Qt,QByteArray,QSize,QUrl
from PySide6.QtGui import QIcon,QPixmap,QPainter,QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QMenu,QProxyStyle,QStyle,QStyleFactory,QApplication,QWidgetAction,QLabel
from design import svg_icon
from surfaces import round_popup

_icons={}

def native_context_menu(browser,view,data):
    """Own popups in the Qt top-level window, above embedded native surfaces."""
    import json
    from PySide6.QtCore import QPoint
    result={'id':str(data.get('id','')),'command':-1}
    if browser._private_locked:
        view.send('context-result',json.dumps(result));return
    menu=NovaMenu(browser)
    items={item['name']:item for item in data.get('items',[]) if isinstance(item,dict) and isinstance(item.get('command'),int)}
    def native(title,symbol,name):
        item=items.get(name)
        if item:
            callback=(lambda:result.update(image=True)) if name=='saveImageAs' and data.get('source') else (lambda:result.update(command=item['command']))
            menu.entry(title,symbol,callback,enabled=bool(item.get('enabled')))
    try:
        if data.get('source') or any(name in items for name in ('saveImageAs','copyImage','copyImageLocation')):
            menu.section('Image')
            if data.get('source') and 'saveImageAs' not in items:menu.entry('Enregistrer l’image sous…','download',lambda:result.update(image=True))
            else:native('Enregistrer l’image sous…','download','saveImageAs')
            native('Copier l’image','copy','copyImage')
            native('Copier l’adresse de l’image','copy','copyImageLocation')
            source=QUrl(str(data.get('source','')))
            if 'copyImageLocation' not in items and data.get('source'):menu.entry('Copier l’adresse de l’image','copy',lambda:browser.copy_link(str(data['source'])))
            if source.scheme() in ('http','https'):menu.entry('Ouvrir l’image dans un nouvel onglet','plus',lambda:browser.new_tab(source))
        link=QUrl(str(data.get('link','')))
        if link.scheme() in ('http','https'):
            menu.section('Lien');menu.entry('Ouvrir dans un nouvel onglet','plus',lambda:browser.new_tab(link));native('Enregistrer le lien sous…','download','saveLinkAs');menu.entry('Copier l’adresse du lien','copy',lambda:browser.copy_link(link.toString()))
        if data.get('selection') or data.get('editable'):
            menu.section('Texte')
            for title,symbol,name in [('Couper','copy','cut'),('Copier','copy','copy'),('Coller','paste','paste'),('Tout sélectionner','page','selectAll')]:native(title,symbol,name)
        menu.section('Navigation')
        menu.entry('Retour','back',browser.go_back);menu.entry('Suivant','forward',browser.go_forward);menu.entry('Actualiser','reload',view.reload)
        menu.section('Outils')
        menu.entry('Traduire en français','translate',lambda:browser.translate_french(str(data.get('selection',''))));menu.entry('Capture de la page','capture',browser.capture_page);menu.entry('Protection du site','shield',browser.site_panel);menu.entry('Paramètres Nova','settings',browser.open_settings)
        menu.exec(view.mapToGlobal(QPoint(int(data.get('x',0)),int(data.get('y',0)))))
    finally:
        view.send('context-result',json.dumps(result));menu.deleteLater()
    if result.get('image'):save_context_image(browser,view,str(data.get('source','')))

def save_context_image(browser,view,url):
    import json,uuid
    from pathlib import Path
    from urllib.parse import urlsplit,unquote
    from PySide6.QtCore import QStandardPaths
    from PySide6.QtWidgets import QFileDialog
    from downloads import NativeDownload
    if browser._private_locked:return
    name=Path(unquote(urlsplit(url).path)).name if url.startswith(('https://','http://')) else 'image.png'
    if not name or len(name)>180:name='image.png'
    folder=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation) or str(Path.home())
    path,_=QFileDialog.getSaveFileName(browser,'Enregistrer l’image sous…',str(Path(folder)/name),'Images (*);;Tous les fichiers (*)')
    if not path:return
    ident=uuid.uuid4().hex;item=NativeDownload(view,ident,path);item.data['supportsPause']=False
    view._downloads=getattr(view,'_downloads',{});view._downloads[ident]=item;browser.download_panel.add(item,path)
    view.send('save-image',json.dumps({'id':ident,'path':path,'url':url}));browser.downloads_menu()
def menu_icon(name,size=22,color='#c9c9d2'):
    key=(name,size,color)
    if key not in _icons:
        p=QPixmap(size,size);p.fill(Qt.GlobalColor.transparent);r=QSvgRenderer(QByteArray(svg_icon(name,color).encode()));paint=QPainter(p);r.render(paint);paint.end();_icons[key]=QIcon(p)
    return _icons[key]

class MenuStyle(QProxyStyle):
    def pixelMetric(self,metric,option=None,widget=None):
        if metric==QStyle.PixelMetric.PM_SmallIconSize:return 22
        return super().pixelMetric(metric,option,widget)

class NovaMenu(QMenu):
    def __init__(self,parent=None,title=''):
        super().__init__(title,parent);round_popup(self,14);self.setMinimumWidth(286);self.setFont(QFont('Segoe UI',10));self.setCursor(Qt.CursorShape.ArrowCursor)
        self._menu_style=MenuStyle(QStyleFactory.create(QApplication.style().objectName()));self._menu_style.setParent(self);self.setStyle(self._menu_style)
        menu_style=('QMenu{background:#19191d;color:#dedee5;border:1px solid #393940;border-radius:14px;padding:6px}QMenu::item{padding:9px 13px;margin:1px 2px;border-radius:6px}QMenu::item:selected{background:#303037;color:#f1f1f4}QMenu::item:disabled{color:#71717c}QMenu::separator{height:1px;background:#33333b;margin:6px 10px}QMenu::icon{padding:0;margin-left:5px}QMenu::right-arrow{width:7px;height:10px}')
        owner=parent
        while owner is not None and not hasattr(owner,'private'):owner=owner.parentWidget() if hasattr(owner,'parentWidget') else None
        self._owner=owner
        if not getattr(owner,'private',False):
            menu_style=menu_style.replace('#19191d','#0d0f15').replace('#393940','#232733').replace('#303037','rgba(255,255,255,0.08)').replace('#33333b','#2a2038').replace('#dedee5','#ece4f8').replace('#92929f','#9d8fb6').replace('#f1f1f4','#ffffff').replace('#71717c','#6f6584')
            from ui import styled
            menu_style=styled(menu_style,owner)
        self.setStyleSheet(menu_style)
    def showEvent(self,event):
        super().showEvent(event)
        from motion import fade_popup
        owner=self.parentWidget()
        while owner is not None and not hasattr(owner,'data'):owner=owner.parentWidget()
        fade_popup(self,owner,duration=135)
    def section(self,title):
        label=QLabel(title);label.setTextFormat(Qt.TextFormat.PlainText);label.setStyleSheet(__import__('ui').styled('QLabel{background:transparent;color:#9d8fb6;font-size:11px;font-weight:500;padding:10px 12px 4px}',getattr(self,'_owner',None)));action=QWidgetAction(self);action.setDefaultWidget(label);action.setEnabled(False);self.addAction(action);return action
    def entry(self,title,symbol,callback=None,shortcut='',enabled=True):
        label=' '.join(title.split()).replace('&','&&')+('\t'+shortcut if shortcut else '')
        owner=getattr(self,'_owner',None)
        color=__import__('ui').ink(owner,'#d6cbe9').name() if owner is not None and not getattr(owner,'private',False) else '#c9c9d2'
        action=self.addAction(menu_icon(symbol,22,color),label);action.setEnabled(enabled);action.setIconVisibleInMenu(True)
        if callback:action.triggered.connect(lambda checked=False:callback())
        return action
    def submenu(self,title,symbol):
        menu=NovaMenu(self,title);owner=getattr(self,'_owner',None)
        color=__import__('ui').ink(owner,'#d6cbe9').name() if owner is not None and not getattr(owner,'private',False) else '#c9c9d2'
        menu.setIcon(menu_icon(symbol,22,color));self.addMenu(menu);return menu

def day_label(stamp):
    """Point 47: history grouped by day."""
    import time
    if not stamp:return 'Plus tôt'
    today=time.localtime();day=time.localtime(stamp)
    delta=(time.mktime((today.tm_year,today.tm_mon,today.tm_mday,0,0,0,0,0,-1))-time.mktime((day.tm_year,day.tm_mon,day.tm_mday,0,0,0,0,0,-1)))//86400
    return 'Aujourd’hui' if delta<=0 else 'Hier' if delta==1 else 'Cette semaine' if delta<7 else 'Plus tôt'

def fill_list_menu(b,sub,data_key):
    """Point 18: a search field at the top of Favoris / Historique."""
    from PySide6.QtWidgets import QLineEdit,QWidgetAction
    from urllib.parse import urlsplit
    field=QLineEdit();field.setPlaceholderText('Rechercher…');field.setClearButtonEnabled(True)
    field.setStyleSheet(__import__('ui').styled('QLineEdit{background:#100b1a;color:#ece4f8;border:1px solid #33244a;border-radius:9px;padding:7px 10px;margin:4px 6px 6px 6px;font-size:13px}QLineEdit:focus{border-color:#9b6cf0}',b))
    holder=QWidgetAction(sub);holder.setDefaultWidget(field);sub.addAction(holder)
    entries=[]
    items=b.data[data_key][:150]
    current=None
    for item in items:
        if data_key=='history':
            label=day_label(item.get('time'))
            if label!=current:current=label;entries.append((sub.section(label),''))
        text=(item.get('title') or item['url'])[:55]
        action=sub.entry(text+'  ·  '+urlsplit(item['url']).netloc,'page',lambda url=item['url']:b.new_tab(QUrl(url)))
        entries.append((action,(text+' '+item['url']).casefold()))
    if not items:sub.entry('Aucun élément','page',enabled=False)
    def filter_entries(value):
        query=value.casefold().strip()
        for action,haystack in entries:
            if haystack:action.setVisible(not query or query in haystack)
            else:action.setVisible(not query)
    field.textChanged.connect(filter_entries)
    sub.aboutToShow.connect(lambda:field.setFocus())

def build_main_menu(browser):
    b=browser;menu=NovaMenu(b);menu.setMinimumWidth(326)
    menu.section('Navigation')
    menu.entry('Nouvel onglet','plus',lambda:b.new_tab(),'Ctrl+T')
    menu.entry('Nouvelle fenêtre privée','private',b.private_window,'Ctrl+Maj+N')
    if b.private:menu.entry('Verrouiller cette fenêtre','lock',b.lock_private_window)
    if not b.presentation:
        for title,data_key,symbol in [('Favoris','bookmarks','star'),('Historique','history','history')]:
            sub=menu.submenu(title,symbol)
            fill_list_menu(b,sub,data_key)
    menu.section('Outils')
    if hasattr(b,'yoru'):menu.entry('YORU · Regarder ensemble','video',b.yoru.show,'Ctrl+Maj+Y')
    page=menu.submenu('Outils de la page','page')
    for title,symbol,callback,shortcut in [('Traduire en français','translate',b.translate_french,''),('Capturer la page','capture',b.capture_page,'Ctrl+Maj+S'),('Bloc-notes','notes',b.notes,''),('Lecteur flottant','video',b.floating_player,''),('Couper / réactiver le son','sound',b.toggle_mute,'Ctrl+Maj+M')]:page.entry(title,symbol,callback,shortcut)
    more_tools=menu.submenu('Plus d’outils','sparkle')
    for title,symbol,callback,shortcut in [('Rechercher dans la page','search',b.find_in_page,'Ctrl+F'),('Écran partagé','tabs',b.open_split,''),('Ajouter à une collection','star',b.add_to_collection,''),('Mes collections','folder',b.show_collections,''),('Applis latérales','display',b.toggle_side_apps,'Ctrl+Maj+E'),('Palette de commandes','search',b.open_palette,'Ctrl+K'),('Pomodoro','focus',b.toggle_pomodoro,''),('Arrêter la co-navigation' if getattr(b,'cloud_room',None) else 'Co-navigation : partager ma page','link',b.cloud_toggle_room,'')]:more_tools.entry(title,symbol,callback,shortcut)
    display=menu.submenu('Affichage','display')
    display.entry('Quitter le mode concentration' if b.focus_mode else 'Mode concentration','focus',b.toggle_focus,'Ctrl+Maj+F')
    display.entry('Quitter le mode présentation' if b.presentation else 'Mode présentation','display',b.toggle_full_presentation,'Ctrl+Maj+P')
    display.entry('Quitter le mode streamer' if getattr(b,'streamer',False) else 'Mode streamer','private',b.toggle_streamer)
    display.entry('Quitter le plein écran' if b.isFullScreen() else 'Plein écran','max',b.toggle_browser_fullscreen,'F11')
    menu.entry('Activité des onglets','performance',b.resource_panel)
    if not b.private and not b.presentation:
        menu.section('Compte et données')
        menu.entry('Compte Google','profile',b.open_account)
        data=menu.submenu('Données et session','folder')
        data.entry('Importer mes données…','import',b.open_import)
        data.entry('Restaurer la dernière session','history',b.restore_session,enabled=bool(b.previous_session.get('tabs')))
        data.entry('Effacer historique et cache…','trash',b.clear)
        profiles=menu.submenu('Profils locaux','profile')
        for ident,name in b.data['profiles'].items():profiles.entry(name+(' · Actif' if ident==b.data['active'] else ''),'profile',lambda ident=ident:b.switch_profile(ident))
        profiles.addSeparator();profiles.entry('Créer un profil…','plus',b.create_profile)
    menu.section('Nova')
    menu.entry('Protection du site','shield',b.site_panel)
    menu.entry('Paramètres','settings',b.open_settings)
    more=menu.submenu('Plus d’options','menu')
    more.entry('Ajouter une application…','plus',b.add_shortcut)
    more.entry('Navigateur par défaut','home',b.make_default)
    compatibility=more.submenu('Compatibilité et extensions','extensions')
    compatibility.entry('Moteur vidéo compatible','video',b.compatible_video)
    compatibility.entry('Moteur classique','page',b.classic_mode)
    compatibility.entry('Réglages du bloqueur','shield',b.extensions_info)
    more.entry('Revoir la présentation','display',b.show_welcome)
    more.entry('À propos et mises à jour','info',lambda:b.open_settings(9))
    return menu
