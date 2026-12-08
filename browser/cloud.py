"""Nova en ligne: account, open tabs for the phone, links sent from the phone,
and hosting a co-browsing room. Backend: Supabase (nova_* tables, RLS).

The refresh token is stored with Windows DPAPI (same protection as the vault);
the access token stays in memory. Nothing runs in private windows.
"""
import json,time
from pathlib import Path
from PySide6.QtCore import QUrl,QTimer,QByteArray
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtWidgets import QApplication

SUPABASE_URL='https://cscjcaypqmhbetrzgojb.supabase.co'
SUPABASE_KEY='sb_publishable_a4awaLwjPBay5Gc0P71pAw_oyXQGPMl'
MOBILE_URL='https://nova-mobile-six.vercel.app'


def _safe_web_url(value):
    url=QUrl(str(value or ''))
    return url if url.scheme() in ('http','https') and url.host() and not url.userName() and len(url.toString())<=2048 else None


class Cloud:
    def init_cloud(self):
        self.cloud_net=None;self.cloud_token='';self.cloud_token_expiry=0;self.cloud_email='';self.cloud_room=None
        self._cloud_tabs_timer=QTimer(self);self._cloud_tabs_timer.setSingleShot(True);self._cloud_tabs_timer.setInterval(4000);self._cloud_tabs_timer.timeout.connect(self.cloud_push_tabs)
        self._cloud_poll=QTimer(self);self._cloud_poll.setInterval(8000);self._cloud_poll.timeout.connect(self.cloud_poll_links)
        self._cloud_heartbeat=QTimer(self);self._cloud_heartbeat.setInterval(60000);self._cloud_heartbeat.timeout.connect(self.cloud_push_tabs)
        if self.private or QApplication.applicationName()!='NovaBrowser':return
        if self._cloud_token_file().exists():QTimer.singleShot(3000,self.cloud_resume)

    # ---- plumbing ----
    def _cloud_token_file(self):return self.root/'cloud.dat'
    def _cloud_save_refresh(self,token):
        try:
            from vault import protect
            data=json.dumps({'refresh':token,'email':self.cloud_email}).encode()
            try:data=protect(data)
            except Exception:pass
            self._cloud_token_file().write_bytes(data)
        except OSError:pass
    def _cloud_load_refresh(self):
        try:
            raw=self._cloud_token_file().read_bytes()
            try:
                from vault import protect
                raw=protect(raw,True)
            except Exception:pass
            return json.loads(raw.decode())
        except (OSError,ValueError,UnicodeError):return None

    def cloud_request(self,method,path,body=None,callback=None,auth=True,prefer=''):
        if self.cloud_net is None:self.cloud_net=QNetworkAccessManager(self)
        request=QNetworkRequest(QUrl(SUPABASE_URL+path));request.setTransferTimeout(15000)
        request.setRawHeader(b'apikey',SUPABASE_KEY.encode());request.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader,'application/json')
        if auth and self.cloud_token:request.setRawHeader(b'Authorization',('Bearer '+self.cloud_token).encode())
        if prefer:request.setRawHeader(b'Prefer',prefer.encode())
        data=QByteArray(json.dumps(body).encode()) if body is not None else QByteArray()
        reply=self.cloud_net.sendCustomRequest(request,method.encode(),data)
        def done():
            status=reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
            raw=bytes(reply.readAll());reply.deleteLater()
            try:value=json.loads(raw) if raw else None
            except ValueError:value=None
            if status==401 and auth and path!='/auth/v1/token?grant_type=refresh_token':
                self.cloud_refresh(lambda ok:self.cloud_request(method,path,body,callback,auth,prefer) if ok else (callback and callback(status,value)));return
            if callback:callback(status,value)
        reply.finished.connect(done);return reply

    # ---- account ----
    def cloud_sign_in(self,email,password,create=False,done=None):
        email=email.strip()
        def answer(status,value):
            if status in (200,201) and isinstance(value,dict) and value.get('access_token'):
                self.cloud_email=email;self._cloud_session(value)
                if done:done(True,'Connecté : '+email)
            elif create and status in (200,201):
                if done:done(False,'Compte créé. Confirmez l’e-mail reçu, puis connectez-vous.')
            else:
                message=(value or {}).get('error_description') or (value or {}).get('msg') or (value or {}).get('message') or 'Connexion impossible.'
                if 'Invalid login' in str(message):message='E-mail ou mot de passe incorrect.'
                if done:done(False,str(message))
        if create:self.cloud_request('POST','/auth/v1/signup',{'email':email,'password':password,'data':{'app':'nova','display_name':email.split('@')[0]}},answer,auth=False)
        else:self.cloud_request('POST','/auth/v1/token?grant_type=password',{'email':email,'password':password},answer,auth=False)
    def _cloud_session(self,value):
        self.cloud_token=value['access_token'];self.cloud_token_expiry=time.time()+int(value.get('expires_in',3600))-60
        if value.get('refresh_token'):self._cloud_save_refresh(value['refresh_token'])
        self.data['cloud_email']=self.cloud_email;self.schedule_save()
        self.cloud_register_device()
    def cloud_resume(self):
        saved=self._cloud_load_refresh()
        if not saved:return
        self.cloud_email=saved.get('email','')
        self.cloud_refresh(lambda ok:None,saved.get('refresh'))
    def cloud_refresh(self,then,token=None):
        token=token or (self._cloud_load_refresh() or {}).get('refresh')
        if not token:then(False);return
        def answer(status,value):
            if status==200 and isinstance(value,dict) and value.get('access_token'):self._cloud_session(value);then(True)
            else:then(False)
        self.cloud_request('POST','/auth/v1/token?grant_type=refresh_token',{'refresh_token':token},answer,auth=False)
    def cloud_sign_out(self):
        if self.cloud_room:self.cloud_stop_room()
        if self.cloud_token:self.cloud_request('POST','/auth/v1/logout',{},None)
        self.cloud_token='';self.cloud_email='';self._cloud_poll.stop();self._cloud_heartbeat.stop()
        try:self._cloud_token_file().unlink(missing_ok=True)
        except OSError:pass
        self.data.pop('cloud_email',None);self.data.pop('cloud_device_id',None);self.save()
    def cloud_connected(self):return bool(self.cloud_token)

    # ---- device + tabs ----
    def cloud_register_device(self):
        ident=self.data.get('cloud_device_id')
        name=self.data['preferences'].get('cloud_device_name') or 'PC Nova'
        def created(status,value):
            if status in (200,201) and isinstance(value,list) and value:
                self.data['cloud_device_id']=value[0]['id'];self.save();self._cloud_started()
        def checked(status,value):
            if status==200 and isinstance(value,list) and value:self._cloud_started()
            else:self.cloud_request('POST','/rest/v1/nova_devices',{'name':name[:60],'kind':'pc'},created,prefer='return=representation')
        if ident:self.cloud_request('GET','/rest/v1/nova_devices?select=id&id=eq.'+ident,None,checked)
        else:checked(0,None)
    def _cloud_started(self):
        self.cloud_push_tabs()
        if self.data['preferences'].get('cloud_links',True):self._cloud_poll.start();self.cloud_poll_links()
        self._cloud_heartbeat.start()
    def cloud_schedule_tabs(self):
        if self.cloud_connected() and self.data['preferences'].get('cloud_tabs',True):self._cloud_tabs_timer.start()
    def cloud_tab_list(self):
        tabs=[]
        for i in range(self.tabs.count()):
            view=self.tabs.widget(i)
            try:url=view.url().toString() if hasattr(view,'url') else '';title=view.title() if hasattr(view,'title') else ''
            except RuntimeError:continue
            if url.startswith(('http://','https://')) and len(url)<=2048:tabs.append({'url':url,'title':(title or '')[:200]})
        return tabs[:100]
    def cloud_push_tabs(self):
        ident=self.data.get('cloud_device_id')
        if not self.cloud_connected() or not ident:return
        body={'last_seen':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
        if self.data['preferences'].get('cloud_tabs',True):body.update(tabs=self.cloud_tab_list(),tabs_updated_at=body['last_seen'])
        else:body.update(tabs=[])
        name=self.data['preferences'].get('cloud_device_name')
        if name:body['name']=name[:60]
        self.cloud_request('PATCH','/rest/v1/nova_devices?id=eq.'+ident,body,None)

    # ---- links from the phone ----
    def cloud_poll_links(self):
        ident=self.data.get('cloud_device_id')
        if not self.cloud_connected() or not ident or self._private_locked:return
        seen=set(self.data.get('cloud_seen_links',[]))
        def got(status,value):
            if status!=200 or not isinstance(value,list):return
            opened=0
            for row in value:
                if row.get('id') in seen:continue
                url=_safe_web_url(row.get('url'))
                seen.add(row.get('id'))
                if url is None:continue
                if self.permit_navigation(url,self.current()):self.new_tab(url);opened+=1
                if row.get('target_device')==ident:self.cloud_request('DELETE','/rest/v1/nova_sent_links?id=eq.'+row['id'],None,None)
            self.data['cloud_seen_links']=list(seen)[-300:];self.schedule_save()
            if opened:self.updater.notify('Lien reçu du téléphone' if opened==1 else f'{opened} liens reçus du téléphone','Ouvert dans un nouvel onglet.',symbol='link')
        query='/rest/v1/nova_sent_links?select=id,url,target_device,created_at&or=(target_device.is.null,target_device.eq.'+ident+')&order=created_at.asc&limit=20'
        self.cloud_request('GET',query,None,got)
        # Links sent to "all my PCs" are cleaned up after ten minutes.
        cutoff=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()-600))
        self.cloud_request('DELETE','/rest/v1/nova_sent_links?target_device=is.null&created_at=lt.'+cutoff,None,None)

    # ---- co-browsing host ----
    def cloud_start_room(self):
        if self.private:return
        if not self.cloud_connected():
            self.updater.notify('Co-navigation','Connectez-vous d’abord à Nova en ligne (Paramètres › Compte et démarrage).',lambda:self.open_settings(8),action_text='Ouvrir',symbol='profile');return
        view=self.current();url=view.url().toString() if hasattr(view,'url') else ''
        body={'url':url if url.startswith(('http://','https://')) else None,'title':(view.title() if hasattr(view,'title') else '')[:300]}
        def created(status,value):
            if status in (200,201) and isinstance(value,list) and value:
                self.cloud_room=value[0]['id'];link=MOBILE_URL+'/room/'+self.cloud_room
                QApplication.clipboard().setText(link)
                self.updater.notify('Co-navigation lancée','Lien copié. Vos amis suivent votre page en direct : '+link,self.cloud_stop_room,action_text='Arrêter',symbol='link')
            else:self.updater.notify('Co-navigation','Impossible de créer le salon.',symbol='info')
        self.cloud_request('POST','/rest/v1/nova_rooms',body,created,prefer='return=representation')
    def cloud_room_page(self,view):
        if not self.cloud_room or view is not self.current():return
        url=view.url().toString() if hasattr(view,'url') else ''
        if not url.startswith(('http://','https://')):return
        title=(view.title() if hasattr(view,'title') else '')[:300]
        stamp=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
        self.cloud_request('PATCH','/rest/v1/nova_rooms?id=eq.'+self.cloud_room,{'url':url,'title':title,'updated_at':stamp},None)
        self.cloud_request('POST','/realtime/v1/api/broadcast',{'messages':[{'topic':'nova-room-'+self.cloud_room,'event':'page','payload':{'url':url,'title':title}}]},None)
    def cloud_stop_room(self):
        room=self.cloud_room
        if not room:return
        self.cloud_room=None
        self.cloud_request('PATCH','/rest/v1/nova_rooms?id=eq.'+room,{'active':False},None)
        self.cloud_request('POST','/realtime/v1/api/broadcast',{'messages':[{'topic':'nova-room-'+room,'event':'end','payload':{}}]},None)
        self.updater.notify('Co-navigation terminée','Le lien ne montre plus votre page.',symbol='link')
    def cloud_toggle_room(self):
        self.cloud_stop_room() if self.cloud_room else self.cloud_start_room()
