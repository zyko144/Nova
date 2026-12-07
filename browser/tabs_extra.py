"""Tabs and navigation extras (batch B).

Vertical tabs (7), tab groups (8), faster hover preview with a thumbnail (9),
bookmarks bar (10), richer tab context menu (16), reopen closed tab, copy
link as Markdown (idea 18) and the Ctrl+K command palette (idea 16).
"""
import time
from PySide6.QtCore import Qt,QTimer,QSize,QUrl,QPoint,QEvent,QRectF
from PySide6.QtGui import QAction,QKeySequence,QColor,QPainter,QIcon
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QLabel,
    QToolBar,QToolButton,QLineEdit,QDockWidget,QFrame,QInputDialog,QAbstractItemView)

GROUP_COLORS=['#a66bff','#4f9dff','#2fc4a0','#ff8a4c','#ff5c8a','#e8c547','#8b93a7']


class Tabs:
    """Mixin for Browser."""
    def init_tabs_extra(self):
        self.closed_tabs=[]
        for key,callback in [('Ctrl+Shift+T',self.reopen_closed_tab),('Ctrl+K',self.open_palette),('Ctrl+Shift+B',self.toggle_bookmarks_bar)]:
            action=QAction(self);action.setShortcut(QKeySequence(key));action.triggered.connect(callback);self.addAction(action)
        self.preview_timer.setInterval(350)
        self.bookmarks_bar=None;self.vertical_dock=None
        self._vertical_timer=QTimer(self);self._vertical_timer.setSingleShot(True);self._vertical_timer.setInterval(40);self._vertical_timer.timeout.connect(self.refresh_vertical_tabs)
        if not self.private and self.data['preferences'].get('bookmarks_bar',False):self.build_bookmarks_bar()
        if self.data['preferences'].get('vertical_tabs',False):self.set_vertical_tabs(True)

    # ---- closed tabs ----
    def remember_closed(self,view):
        if self.private or not hasattr(view,'url'):return
        try:url=view.url().toString();title=view.title()
        except RuntimeError:return
        if url.startswith(('http://','https://')):self.closed_tabs=([{'url':url,'title':title}]+self.closed_tabs)[:20]
    def reopen_closed_tab(self):
        if self.closed_tabs:entry=self.closed_tabs.pop(0);self.new_tab(QUrl(entry['url']))

    # ---- preview (9) ----
    def capture_preview(self,view):
        if view is None or self.private or not hasattr(view,'grab') or getattr(view,'_closing',False):return
        try:
            if view.width()<50:return
            view._preview=view.grab().scaled(320,180,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation).copy(0,0,320,180)
        except RuntimeError:pass

    def show_tab_preview(self):
        i=self.hover_index
        if self._private_locked or self.presentation or not 0<=i<self.tabs.count() or i==self.tabs.currentIndex():return
        from ui import styled
        from surfaces import round_popup
        from PySide6.QtGui import QPixmap
        view=self.top_tabs.tabData(i)
        card=QFrame(self,Qt.WindowType.ToolTip);card.setObjectName('tabPreview');round_popup(card,14)
        card.setStyleSheet(styled('QFrame#tabPreview{background:#17111f;border:1px solid #34254a;border-radius:14px}QLabel{color:#f1ebfa;background:transparent;font-size:13px}QLabel#host{color:#a79cb8;font-size:12px}',self))
        column=QVBoxLayout(card);column.setContentsMargins(10,10,10,10);column.setSpacing(6)
        preview=getattr(view,'_preview',None)
        if preview is not None and not preview.isNull():
            image=QLabel();image.setPixmap(preview);image.setFixedSize(320,180);column.addWidget(image)
        title=QLabel((view.title() if hasattr(view,'title') else '')[:80] or 'Onglet');title.setTextFormat(Qt.TextFormat.PlainText);title.setMaximumWidth(320);column.addWidget(title)
        try:host=QUrl(view.url().toString()).host()
        except RuntimeError:host=''
        state=' · endormi' if getattr(view,'_nova_slept',False) else ''
        group=getattr(view,'_group',None)
        line=QLabel(host+state+(' · groupe '+group[0] if group else ''));line.setObjectName('host');column.addWidget(line)
        card.adjustSize();card.move(self.top_tabs.mapToGlobal(self.top_tabs.tabRect(i).bottomLeft()+QPoint(0,6)));card.show();self.preview_popup=card

    # ---- groups (8) ----
    def tab_groups(self):
        groups={}
        for i in range(self.tabs.count()):
            g=getattr(self.tabs.widget(i),'_group',None)
            if g:groups.setdefault(g[0],g[1])
        return groups
    def add_to_group(self,view,name=None):
        groups=self.tab_groups()
        if name is None:
            from ui import NovaInput
            name,ok=NovaInput.getText(self,'Nouveau groupe','Nom du groupe',text='Groupe '+str(len(groups)+1))
            if not ok or not name.strip():return
            name=name.strip()[:30]
        color=groups.get(name) or GROUP_COLORS[len(groups)%len(GROUP_COLORS)]
        view._group=(name,color)
        members=[i for i in range(self.tabs.count()) if getattr(self.tabs.widget(i),'_group',(None,))[0]==name and self.tabs.widget(i) is not view]
        if members:
            old=self.tabs.indexOf(view);new=max(members)+(0 if old<max(members) else 1)
            if old!=new:self.top_tabs.moveTab(old,new)
        self.top_tabs.update();self.schedule_vertical()
    def remove_from_group(self,view):
        view._group=None;self.top_tabs.update();self.schedule_vertical()
    def close_group(self,name):
        for view in [self.tabs.widget(i) for i in range(self.tabs.count()) if getattr(self.tabs.widget(i),'_group',(None,))[0]==name]:
            self.close_tab(self.tabs.indexOf(view))

    # ---- context menu (16) ----
    def tab_menu(self,point):
        index=self.top_tabs.tabAt(point)
        if index<0:return
        self.show_tab_menu(self.top_tabs.tabData(index),self.top_tabs.mapToGlobal(point))
    def show_tab_menu(self,view,global_point):
        from menus import NovaMenu
        menu=NovaMenu(self);menu.section('Cet onglet')
        url=view.url().toString() if hasattr(view,'url') else ''
        web=url.startswith(('http://','https://'))
        menu.entry('Recharger','reload',lambda:view.reload())
        if web:menu.entry('Dupliquer','copy',lambda:self.new_tab(QUrl(url)))
        menu.entry('Désépingler' if getattr(view,'_pinned',False) else 'Épingler','pin',lambda:self.toggle_pin(view))
        menu.entry('Réactiver le son' if getattr(view,'_muted',False) else 'Couper le son','sound',lambda:self.toggle_mute(view))
        menu.entry('Mettre en veille','sleep',lambda:self.pause_view(view))
        if web:
            menu.entry('Copier le lien','link',lambda:self.copy_link(url))
            menu.entry('Copier en Markdown','notes',lambda:QApplication.clipboard().setText('['+(view.title() or url).replace(']','')+']('+url+')'))
        groups=self.tab_groups();current=getattr(view,'_group',None)
        menu.section('Groupe')
        sub=menu.submenu('Ajouter à un groupe','tabs')
        sub.entry('Nouveau groupe…','plus',lambda:self.add_to_group(view))
        for name in groups:
            if not current or current[0]!=name:sub.entry(name,'tabs',lambda n=name:self.add_to_group(view,n))
        if current:
            menu.entry('Retirer du groupe « '+current[0]+' »','close',lambda:self.remove_from_group(view))
            menu.entry('Fermer le groupe','trash',lambda:self.close_group(current[0]))
        menu.section('Fermer')
        menu.entry('Fermer l’onglet','close',lambda:self.close_tab(self.tabs.indexOf(view)),'Ctrl+W')
        menu.entry('Fermer les autres onglets','close',lambda:self.close_others(view))
        menu.entry('Fermer les onglets à droite','close',lambda:self.close_right(view))
        menu.entry('Rouvrir l’onglet fermé','history',self.reopen_closed_tab,'Ctrl+Maj+T',enabled=bool(self.closed_tabs))
        menu.exec(global_point);menu.deleteLater()
    def close_others(self,view):
        for other in [self.tabs.widget(i) for i in range(self.tabs.count())]:
            if other is not view and not getattr(other,'_pinned',False):self.close_tab(self.tabs.indexOf(other))
    def close_right(self,view):
        start=self.tabs.indexOf(view)
        for other in [self.tabs.widget(i) for i in range(start+1,self.tabs.count())]:
            if not getattr(other,'_pinned',False):self.close_tab(self.tabs.indexOf(other))

    # ---- bookmarks bar (10) ----
    def toggle_bookmarks_bar(self):
        if self.private:return
        on=not self.data['preferences'].get('bookmarks_bar',False);self.data['preferences']['bookmarks_bar']=on;self.save()
        self.preferenceChanged.emit('bookmarks_bar',on)
        if on:self.build_bookmarks_bar()
        elif self.bookmarks_bar is not None:self.bookmarks_bar.hide()
    def build_bookmarks_bar(self):
        from ui import styled,ink
        if self.bookmarks_bar is None:
            bar=QToolBar('Favoris');bar.setObjectName('bookmarksBar');bar.setMovable(False);bar.setIconSize(QSize(16,16));bar.setFixedHeight(34)
            bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.chrome.layout().insertWidget(self.chrome.layout().indexOf(self.bar)+1,bar);self.bookmarks_bar=bar
        bar=self.bookmarks_bar;bar.clear()
        bar.setStyleSheet(styled('QToolBar#bookmarksBar{background:#100c19;border:0;border-bottom:1px solid #1f1630;padding:3px 12px;spacing:4px;min-height:34px}QToolBar#bookmarksBar QToolButton{color:#d9cfe9;font-size:12px;padding:3px 9px;border-radius:8px;max-width:180px}QToolBar#bookmarksBar QToolButton:hover{background:rgba(147,56,255,0.18)}',self))
        items=self.data.get('bookmarks',[])[:30]
        if not items:
            hint=QLabel('Ajoutez des favoris avec l’étoile (Ctrl+D) pour les retrouver ici.');hint.setStyleSheet(styled('color:#8e7ca3;font-size:12px;padding-left:6px',self));bar.addWidget(hint)
        for entry in items:
            host=QUrl(entry['url']).host().lower().removeprefix('www.')
            icon=getattr(self,'favicons',{}).get(host) or QIcon()
            title=(entry.get('title') or host)[:24]
            action=bar.addAction(icon,title);action.setToolTip(entry.get('title','')+'\n'+entry['url'])
            action.triggered.connect(lambda checked=False,u=entry['url']:self.navigate(QUrl(u)))
            button=bar.widgetForAction(action)
            if button is not None:button.setFixedHeight(26);button.setCursor(Qt.CursorShape.PointingHandCursor)
        bar.setContentsMargins(0,0,0,0);bar.show()
    def refresh_bookmarks_bar(self):
        if self.bookmarks_bar is not None and self.bookmarks_bar.isVisible():self.build_bookmarks_bar()

    # ---- vertical tabs (7) ----
    def set_vertical_tabs(self,enabled):
        self.data['preferences']['vertical_tabs']=bool(enabled)
        if enabled:
            if self.vertical_dock is None:
                dock=QDockWidget(self);dock.setObjectName('verticalTabs');dock.setTitleBarWidget(QWidget());dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
                panel=QWidget();column=QVBoxLayout(panel);column.setContentsMargins(8,8,8,8);column.setSpacing(6)
                add=QToolButton();add.setText('  Nouvel onglet');add.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
                from ui import generated_icon
                add.setIcon(generated_icon('plus',18));add.clicked.connect(lambda:self.new_tab());add.setObjectName('verticalAdd')
                column.addWidget(add)
                lst=QListWidget();lst.setObjectName('verticalList');lst.setIconSize(QSize(16,16));lst.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
                lst.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel);lst.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                lst.itemClicked.connect(lambda item:self.tabs.setCurrentIndex(lst.row(item)))
                lst.customContextMenuRequested.connect(lambda point:(lambda item:self.show_tab_menu(self.tabs.widget(lst.row(item)),lst.viewport().mapToGlobal(point)) if item else None)(lst.itemAt(point)))
                column.addWidget(lst,1);dock.setWidget(panel);panel.setMinimumWidth(230);panel.setMaximumWidth(280)
                self.vertical_list=lst;self.vertical_dock=dock
                self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,dock)
            self.vertical_dock.show();self.top_tabs.hide();self.refresh_vertical_tabs()
        else:
            if self.vertical_dock is not None:self.vertical_dock.hide()
            self.top_tabs.show()
    def schedule_vertical(self):
        dock=getattr(self,'vertical_dock',None)
        if dock is not None and dock.isVisible():self._vertical_timer.start()
    def refresh_vertical_tabs(self):
        if self.vertical_dock is None or not self.vertical_dock.isVisible():return
        from ui import styled
        self.vertical_dock.widget().setStyleSheet(styled('QWidget{background:#0d0a15}QToolButton#verticalAdd{color:#e8def7;background:rgba(147,56,255,0.14);border:1px solid #2e2244;border-radius:10px;padding:8px;text-align:left;font-size:13px}QToolButton#verticalAdd:hover{background:rgba(147,56,255,0.24)}QListWidget{border:0;outline:0;color:#cfc3e0;font-size:13px}QListWidget::item{padding:8px 8px;margin:1px 0;border-radius:10px}QListWidget::item:hover{background:rgba(147,56,255,0.12)}QListWidget::item:selected{background:rgba(147,56,255,0.26);color:#ffffff}',self))
        lst=self.vertical_list;lst.blockSignals(True);lst.clear()
        for i in range(self.tabs.count()):
            view=self.tabs.widget(i);text=self.top_tabs.tabText(i)
            group=getattr(view,'_group',None)
            item=QListWidgetItem(self.top_tabs.tabIcon(i),(('● ' if group else '')+text)[:60]);item.setToolTip(text+('\nGroupe : '+group[0] if group else ''))
            if group:item.setForeground(QColor(group[1]))
            if getattr(view,'_nova_slept',False):item.setForeground(QColor('#776a8a'))
            lst.addItem(item)
        lst.setCurrentRow(self.tabs.currentIndex());lst.blockSignals(False)

    # ---- palette (idea 16) ----
    def open_palette(self):
        if self._private_locked:return
        from palette import CommandPalette
        CommandPalette(self).open()
