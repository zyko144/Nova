"""Address-bar tools, in the style of Edge/Chrome: install a site as an app,
zoom indicator and favourite star on the right side of the field."""
import os,re,subprocess,sys
from pathlib import Path
from PySide6.QtCore import Qt,QByteArray,QUrl
from PySide6.QtGui import QIcon,QPixmap,QPainter,QCursor,QDesktopServices
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLineEdit,QCheckBox,QApplication,QProxyStyle,QStyle
from PySide6.QtWebEngineWidgets import QWebEngineView

INSTALLABLE_JS=r'''(() => {
  const manifest = document.querySelector('link[rel~="manifest"]');
  if (!manifest || !manifest.href) return null;
  const meta = document.querySelector('meta[name="application-name"]') || document.querySelector('meta[name="apple-mobile-web-app-title"]') || document.querySelector('meta[property="og:site_name"]');
  const name = (meta && meta.content) || document.title || location.hostname;
  return {name: String(name).trim().slice(0, 80), manifest: String(manifest.href).slice(0, 500)};
})()'''

SHORTCUT_PS=r'''$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
foreach ($path in ($env:NOVA_LNK -split '\|')) {
  if (-not $path) { continue }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $path) | Out-Null
  $link = $shell.CreateShortcut($path)
  $link.TargetPath = $env:NOVA_TARGET
  $link.Arguments = $env:NOVA_ARGS
  $link.WorkingDirectory = $env:NOVA_WORKDIR
  if ($env:NOVA_ICON) { $link.IconLocation = $env:NOVA_ICON }
  $link.Description = $env:NOVA_DESC
  $link.Save()
}'''

def render_svg(svg,size=32):
    renderer=QSvgRenderer(QByteArray(svg.encode()));icon=QIcon()
    for density in (1,2):
        pixmap=QPixmap(size*density,size*density);pixmap.fill(Qt.GlobalColor.transparent)
        painter=QPainter(pixmap);painter.setRenderHint(QPainter.RenderHint.Antialiasing);renderer.render(painter);painter.end()
        pixmap.setDevicePixelRatio(density);icon.addPixmap(pixmap)
    return icon

def safe_name(value):
    value=re.sub(r'[^\w .\-]+','',str(value),flags=re.UNICODE).strip(' .')
    return (value or 'Application')[:60]

def origin_of(url):
    url=QUrl(url);return url.scheme()+'://'+url.host()+(':'+str(url.port()) if url.port()!=-1 else '')


# Schemes never handed to Windows (scripts, local files, known abuse vectors).
BLOCKED_SCHEMES={'file','javascript','vbscript','data','about','blob','chrome','chrome-extension','devtools','view-source','qrc','nova',
    'ms-msdt','search-ms','search','ms-officecmd','ms-appinstaller','ms-cxh','ms-cxh-full','mk','hcp','its','ms-its','shell','jar','res','ms-settings-power'}
APP_NAMES={'mailto':'votre messagerie','tel':'votre téléphone','claude':'Claude','discord':'Discord','spotify':'Spotify','slack':'Slack','zoommtg':'Zoom','msteams':'Microsoft Teams','steam':'Steam','vscode':'Visual Studio Code','cursor':'Cursor','figma':'Figma','notion':'Notion','whatsapp':'WhatsApp','tg':'Telegram','ms-excel':'Excel','ms-word':'Word','ms-powerpoint':'PowerPoint','obsidian':'Obsidian','epicgames':'Epic Games','com.epicgames.launcher':'Epic Games','battlenet':'Battle.net','roblox':'Roblox','roblox-player':'Roblox','magnet':'votre client torrent','github-windows':'GitHub Desktop','x-github-client':'GitHub Desktop'}


class AddressStyle(QProxyStyle):
    """Slightly larger icons inside the address field."""
    def pixelMetric(self,metric,option=None,widget=None):
        if metric==QStyle.PixelMetric.PM_SmallIconSize:return 19
        return super().pixelMetric(metric,option,widget)


class Omnibox:
    def setup_address_actions(self):
        self.setup_omnibox_icons()
        self._address_style=AddressStyle();self._address_style.setParent(self.address);self.address.setStyle(self._address_style)
        Pos=QLineEdit.ActionPosition.TrailingPosition
        self.star_action=self.address.addAction(self._omni_icons['star'],Pos)
        self.star_action.setToolTip('Ajouter aux favoris (Ctrl+D)');self.star_action.triggered.connect(self.bookmark)
        self.zoom_action=self.address.addAction(self._omni_icons['zoom'],Pos)
        self.zoom_action.triggered.connect(self.reset_zoom);self.zoom_action.setVisible(False)
        self.install_action=self.address.addAction(self._omni_icons['install'],Pos)
        self.install_action.setToolTip('Installer ce site comme application');self.install_action.triggered.connect(self.install_current_site);self.install_action.setVisible(False)
        from glow import AddressGlow
        self.address_glow=AddressGlow(self.address,self)

    def setup_omnibox_icons(self):
        from design import svg_icon
        from ui import ink
        self._omni_icons={}
        private=getattr(self,'private',False)
        base='#cfcfd5' if private else ink(self,'#d6cbe9').name();on='#e6e6ea' if private else ink(self,'#c9a7ff').name()
        for name in ('install','installed','zoom','star','lock','info','search'):
            self._omni_icons[name]=render_svg(svg_icon(name,base,width=1.9))
        filled=svg_icon('star',on,width=1.6).replace('fill="none"',f'fill="{on}"',1)
        self._omni_icons['star_on']=render_svg(filled)

    def refresh_address_actions(self):
        if not hasattr(self,'star_action'):return
        try:view=self.current()
        except (AttributeError,RuntimeError):view=None
        url=view.url().toString() if view is not None else ''
        web=url.startswith(('http://','https://'))
        marked=web and any(x.get('url')==url for x in self.data.get('bookmarks',[]))
        self.star_action.setVisible(web)
        self.star_action.setIcon(self._omni_icons['star_on' if marked else 'star'])
        self.star_action.setToolTip('Retirer des favoris (Ctrl+D)' if marked else 'Ajouter aux favoris (Ctrl+D)')
        factor=view.zoomFactor() if isinstance(view,QWebEngineView) else 1.0
        self.zoom_action.setVisible(abs(factor-1.0)>.01)
        self.zoom_action.setToolTip(f'Zoom {round(factor*100)} % · cliquer pour revenir à 100 %')
        if hasattr(self,'lead_action'):
            secure=url.startswith('https://')
            self.lead_action.setIcon(self._omni_icons['lock' if secure else 'info' if url.startswith('http://') else 'search'])
            self.lead_action.setToolTip('Connexion sécurisée · infos et autorisations du site' if secure else 'Connexion non chiffrée · infos du site' if url.startswith('http://') else 'Rechercher ou entrer une adresse')
        info=getattr(view,'_nova_installable',None) if web and not self.private else None
        if info and info.get('origin')!=origin_of(url):info=None
        installed=bool(info) and info['origin'] in self.data.get('installed_apps',{})
        self.install_action.setVisible(bool(info))
        self.install_action.setIcon(self._omni_icons['installed' if installed else 'install'])
        self.install_action.setToolTip(('Application installée · '+info['name']) if installed else ('Installer '+info['name']+' comme application') if info else '')

    def detect_installable(self,view):
        url=view.url().toString()
        if self.private or not url.startswith(('http://','https://')):
            view._nova_installable=None;return
        origin=origin_of(url)
        def found(result):
            try:
                if isinstance(result,dict) and result.get('manifest'):
                    view._nova_installable={'name':str(result.get('name') or QUrl(url).host())[:80],'origin':origin,'url':origin+'/'}
                else:view._nova_installable=None
                if view is self.current():self.refresh_address_actions()
            except RuntimeError:pass
        try:view.page().runJavaScript(INSTALLABLE_JS,0,found)
        except (RuntimeError,TypeError):
            try:view.page().runJavaScript(INSTALLABLE_JS,found)
            except RuntimeError:pass

    def external_scheme(self,url):
        scheme=QUrl(url).scheme().lower()
        return bool(re.fullmatch(r'[a-z][a-z0-9+.\-]{1,40}',scheme)) and scheme not in BLOCKED_SCHEMES and scheme not in ('http','https')

    def open_external(self,url,source=None):
        """Open a link meant for a desktop application, after confirmation."""
        if getattr(self,'_private_locked',False) or not self.external_scheme(url):return
        import time
        key=url.toString()
        if getattr(self,'_last_external',(None,0))[0]==key and time.monotonic()-self._last_external[1]<2:return
        self._last_external=(key,time.monotonic())
        scheme=url.scheme().lower()
        page_url=''
        try:page_url=(source.url() if hasattr(source,'url') else self.current().url()).toString()
        except (RuntimeError,AttributeError):pass
        origin=origin_of(page_url) if page_url.startswith(('http://','https://')) else 'Nova'
        rule=origin+'|'+scheme
        allowed=self.data.setdefault('external_protocols',[])
        if rule not in allowed:
            from ui import NovaDialog
            app=APP_NAMES.get(scheme,'l’application associée ('+scheme+':)')
            dialog=NovaDialog(self,'Ouvrir '+app+' ?',origin+' veut ouvrir un lien avec '+app+' sur votre ordinateur.',symbol='link')
            remember=QCheckBox('Toujours autoriser ce site à ouvrir ce type de lien')
            if not self.private:dialog.body.addWidget(remember)
            dialog.buttons('Ouvrir','Annuler')
            if dialog.exec()!=NovaDialog.DialogCode.Accepted:return
            if remember.isChecked() and not self.private:allowed.append(rule);self.save()
        if not QDesktopServices.openUrl(url):
            self.updater.notify('Aucune application trouvée','Aucune application installée ne sait ouvrir les liens '+scheme+':.',symbol='info')

    def zoom_by(self,delta):
        view=self.current()
        if not isinstance(view,QWebEngineView):return
        view.setZoomFactor(round(max(.25,min(5.0,view.zoomFactor()+delta)),2));self.refresh_address_actions()
    def reset_zoom(self):
        view=self.current()
        if isinstance(view,QWebEngineView):view.setZoomFactor(1.0)
        self.refresh_address_actions()

    def install_current_site(self):
        view=self.current();info=getattr(view,'_nova_installable',None)
        if not info:return
        apps=self.data.setdefault('installed_apps',{})
        if info['origin'] in apps:
            self.manage_installed_app(info);return
        from ui import NovaDialog
        dialog=NovaDialog(self,'Installer l’application',info['origin']+'\nNova crée un raccourci qui ouvre ce site directement dans Nova.',symbol='install')
        name=QLineEdit(info['name']);name.setPlaceholderText('Nom de l’application');dialog.body.addWidget(name)
        desktop=QCheckBox('Ajouter aussi un raccourci sur le Bureau');desktop.setChecked(True);dialog.body.addWidget(desktop)
        dialog.buttons('Installer','Annuler')
        if dialog.exec()!=NovaDialog.DialogCode.Accepted:return
        title=safe_name(name.text() or info['name'])
        try:paths=self.create_app_shortcuts(title,info['url'],view.icon(),desktop.isChecked())
        except (OSError,subprocess.SubprocessError,ValueError) as error:
            self.updater.notify('Installation impossible','Le raccourci n’a pas pu être créé. '+str(error)[:160],symbol='install');return
        apps[info['origin']]={'name':title,'url':info['url'],'shortcuts':[str(p) for p in paths]};self.save()
        self.refresh_address_actions()
        self.updater.notify('Application installée',title+' est disponible dans le menu Démarrer'+(' et sur le Bureau.' if desktop.isChecked() else '.'),symbol='installed')

    def manage_installed_app(self,info):
        from ui import NovaMessage
        entry=self.data['installed_apps'][info['origin']]
        if NovaMessage.question(self,'Désinstaller '+entry['name']+' ?','Les raccourcis du menu Démarrer et du Bureau créés par Nova seront supprimés. Le site, vos favoris et vos données restent intacts.')!=NovaMessage.StandardButton.Yes:return
        for path in entry.get('shortcuts',[]):
            try:
                target=Path(path)
                if target.suffix.lower()=='.lnk' and target.exists():target.unlink()
            except OSError:pass
        self.data['installed_apps'].pop(info['origin'],None);self.save();self.refresh_address_actions()
        self.updater.notify('Application désinstallée',entry['name']+' a été retirée.',symbol='install')

    def create_app_shortcuts(self,title,url,favicon,desktop=True):
        if sys.platform!='win32':raise OSError('Disponible uniquement sous Windows.')
        appdata=Path(os.environ['APPDATA']);home=Path(os.environ.get('USERPROFILE',str(Path.home())))
        targets=[appdata/'Microsoft'/'Windows'/'Start Menu'/'Programs'/'Nova Apps'/(title+'.lnk')]
        if desktop:
            desk=home/'Desktop'
            try:
                from PySide6.QtCore import QStandardPaths
                desk=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation) or desk)
            except Exception:pass
            targets.append(desk/(title+'.lnk'))
        icons=self.root/'apps';icons.mkdir(parents=True,exist_ok=True)
        icon_path=icons/(safe_name(title)+'.ico');icon_file=''
        pixmap=favicon.pixmap(256,256) if favicon is not None and not favicon.isNull() else QPixmap()
        if not pixmap.isNull() and pixmap.save(str(icon_path),'ICO'):icon_file=str(icon_path)
        address=QUrl(url).toString(QUrl.ComponentFormattingOption.FullyEncoded)
        if getattr(sys,'frozen',False):
            target=sys.executable;args='"'+address+'"';workdir=str(Path(sys.executable).parent)
            icon_file=icon_file or sys.executable+',0'
        else:
            python=Path(sys.executable);windowed=python.with_name('pythonw.exe')
            target=str(windowed if windowed.exists() else python);script=Path(__file__).with_name('main.py')
            args='"'+str(script)+'" "'+address+'"';workdir=str(script.parent)
        env=dict(os.environ,NOVA_LNK='|'.join(str(t) for t in targets),NOVA_TARGET=target,NOVA_ARGS=args,NOVA_WORKDIR=workdir,NOVA_ICON=icon_file,NOVA_DESC=title+' · application Nova')
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.BusyCursor))
        try:
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-Command',SHORTCUT_PS],env=env,check=True,timeout=20,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        finally:QApplication.restoreOverrideCursor()
        return targets
