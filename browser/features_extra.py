"""Batch E: everyday features and ideas.

41 Find in page (Ctrl+F) · 44 Pomodoro in focus mode · 45 translation offer
46 resizable floating player · idea 12 split view · idea 13 collections
idea 15 side apps · idea 20 full presentation · idea 37 streamer mode
idea 47 Nova extensions (local user scripts)
"""
import re,time
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QUrl,QSize,QEvent
from PySide6.QtGui import QAction,QKeySequence,QDesktopServices
from PySide6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QLineEdit,QLabel,QToolButton,QSplitter,QDockWidget,
    QPushButton,QComboBox,QListWidget,QListWidgetItem,QSizeGrip)
from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineScript
from PySide6.QtWebEngineWidgets import QWebEngineView

SIDE_APPS=[('WhatsApp','https://web.whatsapp.com/'),('Discord','https://discord.com/app'),('Messenger','https://www.messenger.com/'),
           ('Spotify','https://open.spotify.com/'),('Claude','https://claude.ai/'),('ChatGPT','https://chatgpt.com/')]
LANG_JS="(document.documentElement.lang||'').toLowerCase().slice(0,2)"


class FindBar(QWidget):
    """41: find in page, styled like Nova."""
    def __init__(self,browser):
        super().__init__(browser.tabs);self.browser=browser;self.setObjectName('findBar');self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        row=QHBoxLayout(self);row.setContentsMargins(10,6,6,6);row.setSpacing(4)
        self.field=QLineEdit();self.field.setPlaceholderText('Rechercher dans la page');self.field.setFixedWidth(240);row.addWidget(self.field)
        self.count=QLabel('');self.count.setMinimumWidth(56);row.addWidget(self.count)
        for text,tip,callback in [('↑','Précédent (Maj+Entrée)',lambda:self.find(True)),('↓','Suivant (Entrée)',lambda:self.find()),('✕','Fermer (Échap)',self.close_bar)]:
            button=QToolButton();button.setText(text);button.setToolTip(tip);button.setFixedSize(30,30);button.clicked.connect(callback);row.addWidget(button)
        self.field.textChanged.connect(lambda:self.find());self.field.installEventFilter(self);self.hide()
    def restyle(self):
        from ui import styled
        self.setStyleSheet(styled('QWidget#findBar{background:#17111f;border:1px solid #34254a;border-radius:12px}QLineEdit{background:#100b1a;color:#f3edff;border:1px solid #33244a;border-radius:9px;padding:6px 9px;font-size:13px}QLabel{color:#a79cb8;font-size:12px}QToolButton{color:#e8def7;background:transparent;border:0;border-radius:8px;font-size:14px}QToolButton:hover{background:rgba(147,56,255,0.2)}',self.browser))
    def open_bar(self):
        view=self.browser.current()
        if not isinstance(view,QWebEngineView):return
        self.restyle();self.adjustSize();self.reposition();self.show();self.raise_();self.field.setFocus();self.field.selectAll()
        if self.field.text():self.find()
    def reposition(self):
        self.move(self.parentWidget().width()-self.width()-18,10)
    def find(self,backward=False):
        view=self.browser.current()
        if not isinstance(view,QWebEngineView):return
        flags=QWebEnginePage.FindFlag.FindBackward if backward else QWebEnginePage.FindFlag(0)
        text=self.field.text()
        def done(result):
            try:
                total=result.numberOfMatches();self.count.setText(f'{result.activeMatch()}/{total}' if total else ('Aucun' if text else ''))
            except (RuntimeError,AttributeError):pass
        view.findText(text,flags,done)
    def close_bar(self):
        view=self.browser.current()
        if isinstance(view,QWebEngineView):view.findText('')
        self.hide()
    def eventFilter(self,watched,event):
        if watched is not self.field:
            if event.type()==QEvent.Type.Resize and self.isVisible():self.reposition()
            return False
        if event.type()==QEvent.Type.KeyPress:
            if event.key()==Qt.Key.Key_Escape:self.close_bar();return True
            if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.find(bool(event.modifiers()&Qt.KeyboardModifier.ShiftModifier));return True
        return False


from pages import InternalPage

class SplitPage(InternalPage):
    """Idea 12: two sites side by side in one tab."""
    def __init__(self,browser,left_url,right_url=None):
        super().__init__('split','Écran partagé',browser)
        root=QVBoxLayout(self);root.setContentsMargins(0,0,0,0);splitter=QSplitter(Qt.Orientation.Horizontal);splitter.setHandleWidth(6);root.addWidget(splitter)
        self.views=[]
        for url in (left_url,right_url or QUrl('https://www.google.com/')):
            pane=QWidget();column=QVBoxLayout(pane);column.setContentsMargins(4,4,4,0);column.setSpacing(4)
            field=QLineEdit(url.toString());field.setObjectName('splitAddress');column.addWidget(field)
            from main import NovaWebView,Page
            view=NovaWebView(browser);page=Page(browser.profile,browser);page.media_bypass=True;view.setPage(page);column.addWidget(view,1)
            view.urlChanged.connect(lambda u,f=field:f.setText(u.toString()))
            field.returnPressed.connect(lambda f=field,v=view:v.setUrl(browser.resolve(f.text())))
            view.setUrl(browser.secure_url(url));splitter.addWidget(pane);self.views.append(view)
        splitter.setSizes([1,1])
        from ui import styled
        self.setStyleSheet(styled('QLineEdit#splitAddress{background:#0c0915;color:#f3edff;border:1px solid #1d1530;border-radius:14px;padding:5px 12px;font-size:13px}QSplitter::handle{background:#1d1530}',browser))
    def url(self):return QUrl('nova://split')
    def title(self):return self._title
    def back(self):
        for v in self.views:
            if v.hasFocus() and v.history().canGoBack():v.back();return
        self.views[0].back()
    def forward(self):self.views[0].forward()
    def reload(self):
        for v in self.views:v.reload()
    def icon(self):
        from ui import generated_icon
        return generated_icon('tabs',18)


class Extras:
    def init_extras(self):
        self.find_bar=FindBar(self);self.streamer=False;self.pomodoro=None;self._translation_offered=set();self.side_dock=None
        for key,callback in [('Ctrl+F',self.find_in_page),('F3',lambda:self.find_bar.find()),('Ctrl+Shift+E',self.toggle_side_apps)]:
            action=QAction(self);action.setShortcut(QKeySequence(key));action.triggered.connect(callback);self.addAction(action)
        self.tabs.installEventFilter(self.find_bar)
        self.load_nova_extensions()

    # ---- 41 ----
    def find_in_page(self):
        if not self._private_locked:self.find_bar.open_bar()

    # ---- 44 ----
    def toggle_pomodoro(self):
        if self.pomodoro:
            self.pomodoro['timer'].stop();self.pomodoro['label'].deleteLater();self.pomodoro=None;return
        label=QLabel();label.setStyleSheet(__import__('ui').styled('color:#f3edff;background:rgba(147,56,255,0.22);border-radius:9px;padding:3px 10px;font-size:12px',self))
        self.titlebar.layout().insertWidget(self.titlebar.layout().count()-3,label)
        timer=QTimer(self);timer.setInterval(1000)
        self.pomodoro={'timer':timer,'label':label,'phase':'focus','end':time.monotonic()+25*60}
        def tick():
            left=max(0,int(self.pomodoro['end']-time.monotonic()))
            label.setText(('Concentration ' if self.pomodoro['phase']=='focus' else 'Pause ')+f'{left//60:02d}:{left%60:02d}')
            if left==0:
                focus=self.pomodoro['phase']=='focus';self.pomodoro['phase']='break' if focus else 'focus'
                self.pomodoro['end']=time.monotonic()+(5 if focus else 25)*60
                self.updater.notify('Pause !' if focus else 'On s’y remet','5 minutes de pause.' if focus else '25 minutes de concentration.',symbol='focus')
        timer.timeout.connect(tick);tick();timer.start()
        self.updater.notify('Pomodoro lancé','25 min de concentration, puis 5 min de pause. Relancez la commande pour arrêter.',symbol='focus')

    # ---- 45 ----
    def offer_translation(self,view):
        if not hasattr(self,'_translation_offered') or self.private or self.streamer or not self.data['preferences'].get('offer_translation',True) or not self.data['preferences'].get('online_translation',True):return
        url=view.url()
        if url.scheme()!='https' or url.host() in self._translation_offered:return
        def got(lang):
            try:
                if lang and lang!='fr' and view is self.current() and url.host() not in self._translation_offered:
                    self._translation_offered.add(url.host())
                    self.updater.notify('Traduire cette page ?','Page en '+lang.upper()+' · traduction en français par Google Traduction.',lambda:self.translate_french(''),action_text='Traduire en français',symbol='translate')
            except RuntimeError:pass
        try:view.page().runJavaScript(LANG_JS,0,got)
        except (RuntimeError,TypeError):pass

    # ---- idea 12 ----
    def open_split(self):
        view=self.current();left=view.url() if hasattr(view,'url') and view.url().scheme() in ('http','https') else QUrl('https://www.google.com/')
        page=SplitPage(self,left)
        self.add_internal(page,'Écran partagé','tabs')

    # ---- idea 13 ----
    def add_to_collection(self):
        from ui import NovaDialog
        view=self.current();url=view.url().toString() if hasattr(view,'url') else ''
        if not url.startswith(('http://','https://')):self.updater.notify('Collections','Ouvrez une page web pour l’ajouter.',symbol='star');return
        collections=self.data.setdefault('collections',[])
        d=NovaDialog(self,'Ajouter à une collection',(view.title() or url)[:80],symbol='star')
        combo=QComboBox();combo.setEditable(True);combo.addItems([c['name'] for c in collections] or ['Ma collection']);d.body.addWidget(combo)
        note=QLineEdit();note.setPlaceholderText('Note (facultatif)');d.body.addWidget(note);d.buttons('Ajouter','Annuler')
        if d.exec()!=NovaDialog.DialogCode.Accepted:return
        name=combo.currentText().strip()[:40] or 'Ma collection'
        target=next((c for c in collections if c['name']==name),None)
        if target is None:target={'name':name,'items':[]};collections.append(target)
        target['items']=[i for i in target['items'] if i['url']!=url]+[{'title':view.title()[:120],'url':url,'note':note.text()[:300],'time':int(time.time())}]
        self.save();self.updater.notify('Ajouté à « '+name+' »',view.title()[:80],self.show_collections,action_text='Voir les collections',symbol='star')
    def show_collections(self):
        from ui import NovaDialog
        d=NovaDialog(self,'Collections','Vos pages enregistrées, avec vos notes.',symbol='star');d.setMinimumWidth(560)
        lst=QListWidget();lst.setMinimumHeight(320);d.body.addWidget(lst);urls=[]
        for collection in self.data.get('collections',[]):
            header=QListWidgetItem(collection['name']+f"  ({len(collection['items'])})");header.setFlags(Qt.ItemFlag.NoItemFlags);lst.addItem(header);urls.append(None)
            for item in reversed(collection['items']):
                entry=QListWidgetItem('   '+item['title']+(('\n      '+item['note']) if item.get('note') else ''));entry.setToolTip(item['url']);lst.addItem(entry);urls.append(item['url'])
        if not urls:lst.addItem('Aucune collection. Utilisez « Ajouter à une collection » depuis le menu ou Ctrl+K.');urls.append(None)
        lst.itemDoubleClicked.connect(lambda item:(lambda u:(d.accept(),self.new_tab(QUrl(u))) if u else None)(urls[lst.row(item)]))
        d.buttons('Fermer','Annuler');d.exec()

    # ---- idea 15 ----
    def toggle_side_apps(self):
        if self.private or self._private_locked:return
        if self.side_dock is None:
            from ui import styled
            dock=QDockWidget(self);dock.setTitleBarWidget(QWidget());dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
            panel=QWidget();row=QHBoxLayout(panel);row.setContentsMargins(0,0,0,0);row.setSpacing(0)
            self.side_view=QWebEngineView();from main import Page
            side_page=Page(self.profile,self);side_page.media_bypass=True;self.side_view.setPage(side_page);self.side_view.setMinimumWidth(380)
            icons=QWidget();icons.setObjectName('sideIcons');column=QVBoxLayout(icons);column.setContentsMargins(6,8,6,8);column.setSpacing(6)
            for name,url in SIDE_APPS:
                button=QToolButton();button.setText(name[:2]);button.setToolTip(name);button.setFixedSize(38,38)
                button.clicked.connect(lambda checked=False,u=url:self.side_view.setUrl(QUrl(u)));column.addWidget(button)
            column.addStretch();close=QToolButton();close.setText('✕');close.setToolTip('Fermer (Ctrl+Maj+E)');close.setFixedSize(38,38);close.clicked.connect(self.toggle_side_apps);column.addWidget(close)
            row.addWidget(self.side_view,1);row.addWidget(icons)
            icons.setStyleSheet(styled('QWidget#sideIcons{background:#0d0a15;border-left:1px solid #1d1530}QToolButton{color:#e8def7;background:rgba(147,56,255,0.14);border:1px solid #2e2244;border-radius:12px;font-weight:600}QToolButton:hover{background:rgba(147,56,255,0.28)}',self))
            dock.setWidget(panel);self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,dock);self.side_dock=dock
            self.side_view.setUrl(QUrl(SIDE_APPS[0][1]))
            return
        self.side_dock.setVisible(not self.side_dock.isVisible())

    # ---- idea 20 ----
    def toggle_full_presentation(self):
        self.toggle_presentation()
        if self.presentation:
            self._presentation_state=(self.windowState(),self.chrome.isVisible())
            self.chrome.hide();self.showFullScreen()
        else:
            state,visible=getattr(self,'_presentation_state',(None,True))
            self.chrome.setVisible(visible)
            if state is not None and not state&Qt.WindowState.WindowFullScreen:self.showNormal()

    # ---- idea 37 ----
    def toggle_streamer(self):
        self.streamer=not self.streamer
        if self.streamer:
            self.address_suggestions.completer.popup().hide()
            if getattr(self,'bookmarks_bar',None):self.bookmarks_bar.hide()
            self.updater.notify('Mode streamer','Adresses réduites au nom du site, suggestions, favoris et contenu des notifications masqués.',symbol='display')
        else:
            if getattr(self,'bookmarks_bar',None) and self.data['preferences'].get('bookmarks_bar'):self.bookmarks_bar.show()
        self.sync(force=True)
    def streamer_text(self,display):
        if not getattr(self,'streamer',False) or not display:return display
        url=QUrl(display);return url.host() or display.split('/')[0]

    # ---- 46 ----
    def polish_floating(self,player):
        player.setMinimumSize(320,180)
        size=self.data.get('floating_size')
        if isinstance(size,list) and len(size)==2:player.resize(max(320,int(size[0])),max(180,int(size[1])))
        grip=QSizeGrip(player);grip.setFixedSize(16,16);player._grip=grip
        def place():
            try:grip.move(player.width()-16,player.height()-16);grip.raise_()
            except RuntimeError:pass
        original=player.resizeEvent
        def resized(event):
            original(event);place();self.data['floating_size']=[player.width(),player.height()];self.schedule_save()
        player.resizeEvent=resized;place()

    # ---- idea 47 ----
    def extensions_folder(self):
        folder=self.root/'nova-extensions'
        try:folder.mkdir(parents=True,exist_ok=True)
        except OSError:pass
        readme=folder/'LISEZMOI.txt'
        if not readme.exists():
            try:readme.write_text('Extensions Nova : déposez ici des fichiers .js.\nEn-tête facultatif :\n// @name Mon script\n// @match https://*.example.com/*\nSans @match, le script s’exécute sur tous les sites. Rechargez depuis Paramètres > Extensions.\n',encoding='utf-8')
            except OSError:pass
        return folder
    def nova_extensions(self):
        items=[]
        if self.private:return items
        disabled=set(self.data.get('disabled_extensions',[]))
        for path in sorted(self.extensions_folder().glob('*.js'))[:40]:
            try:code=path.read_text(encoding='utf-8')[:200000]
            except (OSError,UnicodeError):continue
            name=re.search(r'//\s*@name\s+(.+)',code);matches=re.findall(r'//\s*@match\s+(\S+)',code)
            items.append({'file':path.name,'name':(name.group(1).strip() if name else path.stem)[:60],'matches':matches[:20],'code':code,'enabled':path.name not in disabled})
        return items
    def load_nova_extensions(self):
        scripts=self.profile.scripts()
        for old in [s for s in scripts.toList() if s.name().startswith('nova-ext:')]:scripts.remove(old)
        import json
        for ext in self.nova_extensions():
            if not ext['enabled']:continue
            patterns=[('^'+re.escape(m).replace('\\*','.*')+'$') for m in ext['matches']] or ['.*']
            script=QWebEngineScript();script.setName('nova-ext:'+ext['file'])
            script.setSourceCode('(()=>{const p='+json.dumps(patterns)+';if(!p.some(x=>new RegExp(x).test(location.href)))return;\n'+ext['code']+'\n})();')
            script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady);script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld);script.setRunsOnSubFrames(False)
            scripts.insert(script)
    def open_extensions_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.extensions_folder())))
