"""Ctrl+K command palette: tabs, bookmarks, history, settings and actions."""
from urllib.parse import urlsplit
from PySide6.QtCore import Qt,QUrl,QSize,QEvent
from PySide6.QtWidgets import QFrame,QVBoxLayout,QLineEdit,QListWidget,QListWidgetItem,QApplication
from surfaces import RoundedFrame


class CommandPalette(RoundedFrame):
    def __init__(self,browser):
        super().__init__(browser,Qt.WindowType.Popup|Qt.WindowType.FramelessWindowHint)
        self.browser=browser;self.setObjectName('palette');self.setFixedWidth(620);self.entries=[]
        from ui import styled
        self.setStyleSheet(styled('QFrame#palette{background:#17111f;border:1px solid #34254a;border-radius:16px}QLineEdit{background:#100b1a;color:#f3edff;border:1px solid #33244a;border-radius:12px;padding:12px 14px;font-size:15px}QLineEdit:focus{border-color:#9b6cf0}QListWidget{background:transparent;border:0;outline:0;color:#e2d8f1;font-size:14px}QListWidget::item{padding:9px 10px;border-radius:10px}QListWidget::item:selected{background:rgba(147,56,255,0.24);color:#ffffff}QScrollBar:vertical{background:transparent;width:8px;margin:2px}QScrollBar::handle:vertical{background:#3b2a55;border-radius:3px;min-height:30px}QScrollBar::add-line,QScrollBar::sub-line{height:0}QScrollBar::add-page,QScrollBar::sub-page{background:transparent}',browser))
        column=QVBoxLayout(self);column.setContentsMargins(14,14,14,12);column.setSpacing(10)
        self.field=QLineEdit();self.field.setPlaceholderText('Rechercher un onglet, un favori, un réglage ou une action…');column.addWidget(self.field)
        self.list=QListWidget();self.list.setIconSize(QSize(18,18));self.list.setMinimumHeight(360);column.addWidget(self.list)
        self.field.textChanged.connect(self.refresh);self.field.installEventFilter(self)
        self.list.itemActivated.connect(self.run);self.list.itemClicked.connect(self.run)

    def commands(self):
        b=self.browser;items=[]
        from menus import menu_icon
        def add(kind,title,detail,symbol,callback):items.append((kind,title,detail,menu_icon(symbol,18,'#cdb4f6'),callback))
        for i in range(b.tabs.count()):
            view=b.tabs.widget(i)
            try:title=b.top_tabs.tabText(i);url=view.url().toString() if hasattr(view,'url') else ''
            except RuntimeError:continue
            add('Onglet',title,urlsplit(url).netloc,'tabs',lambda i=i:b.tabs.setCurrentIndex(i))
        actions=[('Nouvel onglet','plus',lambda:b.new_tab()),('Nouvelle fenêtre privée','private',b.private_window),('Rouvrir l’onglet fermé','history',b.reopen_closed_tab),
                 ('Paramètres','settings',b.open_settings),('Téléchargements','download',b.downloads_menu),('Capturer la page','capture',b.capture_page),
                 ('Bloc-notes','notes',b.notes),('Mode concentration','focus',b.toggle_focus),('Afficher / masquer la barre de favoris','star',b.toggle_bookmarks_bar),
                 ('Onglets verticaux / horizontaux','tabs',lambda:b.set_vertical_tabs(not b.data['preferences'].get('vertical_tabs',False))),
                 ('Activité des onglets','performance',b.resource_panel),('Traduire en français','translate',b.translate_french),
                 ('Rechercher dans la page','search',b.find_in_page),('Écran partagé','tabs',b.open_split),('Ajouter à une collection','star',b.add_to_collection),
                 ('Mes collections','folder',b.show_collections),('Applis latérales','display',b.toggle_side_apps),('Pomodoro','focus',b.toggle_pomodoro),
                 ('Mode streamer','private',b.toggle_streamer),('Mode présentation','display',b.toggle_full_presentation),('Extensions Nova','extensions',lambda:b.open_settings(5)),('Co-navigation : partager / arrêter','link',b.cloud_toggle_room),('Nova en ligne et appli mobile','profile',lambda:b.open_settings(8))]
        for title,symbol,callback in actions:add('Action',title,'',symbol,callback)
        from pages import SettingsPage
        for index,(name,symbol) in enumerate(SettingsPage.sections):
            if index!=3:add('Réglage',name,'Paramètres',symbol,lambda i=index:b.open_settings(i))
        if not b.private:
            for entry in b.data.get('bookmarks',[])[:200]:add('Favori',entry.get('title') or entry['url'],urlsplit(entry['url']).netloc,'star',lambda u=entry['url']:b.navigate(QUrl(u)))
            for entry in b.data.get('history',[])[:200]:add('Historique',entry.get('title') or entry['url'],urlsplit(entry['url']).netloc,'history',lambda u=entry['url']:b.navigate(QUrl(u)))
        return items

    def refresh(self,text=''):
        query=text.casefold().strip();self.list.clear();shown=0;self.callbacks=[]
        for kind,title,detail,icon,callback in self.entries:
            if query and query not in title.casefold() and query not in detail.casefold() and query not in kind.casefold():continue
            item=QListWidgetItem(icon,title+(f'   ·   {detail}' if detail else '')+f'   —   {kind}');item.setData(Qt.ItemDataRole.UserRole,shown);self.callbacks.append(callback)
            self.list.addItem(item);shown+=1
            if shown>=40:break
        if self.list.count():self.list.setCurrentRow(0)

    def run(self,item=None):
        item=item or self.list.currentItem()
        if item is None:return
        index=item.data(Qt.ItemDataRole.UserRole);callback=self.callbacks[index] if isinstance(index,int) and index<len(self.callbacks) else None;self.close()
        if callback:callback()

    def eventFilter(self,watched,event):
        if watched is self.field and event.type()==QEvent.Type.KeyPress:
            key=event.key()
            if key in (Qt.Key.Key_Down,Qt.Key.Key_Up):
                row=self.list.currentRow()+(1 if key==Qt.Key.Key_Down else -1)
                if 0<=row<self.list.count():self.list.setCurrentRow(row)
                return True
            if key in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.run();return True
            if key==Qt.Key.Key_Escape:self.close();return True
        return False

    def open(self):
        self.entries=self.commands();self.refresh()
        b=self.browser;self.adjustSize()
        top=b.mapToGlobal(b.rect().topLeft());self.move(top.x()+(b.width()-self.width())//2,top.y()+110)
        self.show();self.raise_();self.activateWindow();self.field.setFocus()
        from motion import fade_popup
        fade_popup(self,b,duration=140)
