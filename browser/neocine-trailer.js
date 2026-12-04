(() => {
  if (window !== window.top || !['neocine.xyz','www.neocine.xyz'].includes(location.hostname)) return;
  let previousPath;
  function refresh() {
    if (!document.body || previousPath === location.pathname) return;
    previousPath = location.pathname;
    document.getElementById('nova-trailer')?.remove();
    if (!/^\/(film|serie|tv)\/[^/]+\/?$/.test(location.pathname)) return;
    const panel = document.createElement('aside');
    panel.id = 'nova-trailer';
    panel.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:10000;width:min(380px,calc(100vw - 36px));padding:12px;background:#0c080b;color:white;border:1px solid #e32745;border-radius:16px;box-shadow:0 12px 40px #000b;font:14px system-ui';
    const button = document.createElement('button');
    button.textContent = '▶ Bande-annonce';
    button.style.cssText = 'background:#950f28;color:white;border:0;border-radius:8px;padding:8px 12px;cursor:pointer';
    const preview = document.createElement('div');
    preview.hidden = true;
    button.onclick = () => {
      if (!preview.hidden) { preview.hidden = true; preview.replaceChildren(); return; }
      const title = document.querySelector('main h1, h1')?.textContent.trim() || document.title.split(/\s+[|–—]\s+/)[0];
      const id = title === 'The Amazing Spider-Man' ? 'WLxul0Vzuhk' : '';
      const image = document.createElement('img');
      const poster = document.querySelector('meta[property="og:image"]')?.content;
      image.src = id ? 'https://i.ytimg.com/vi/'+id+'/hqdefault.jpg' : /^https:\/\/image\.tmdb\.org\//.test(poster || '') ? poster : 'https://yoru.sellup.workers.dev/assets/poster-placeholder.webp';
      image.alt = '';
      image.style.cssText = 'width:100%;height:155px;object-fit:contain;display:block;margin:10px 0';
      const link = document.createElement('a');
      link.textContent = id ? 'Ouvrir sur YouTube' : 'Chercher la bande-annonce sur YouTube';
      link.href = id ? 'https://www.youtube.com/watch?v='+id : 'https://www.youtube.com/results?search_query='+encodeURIComponent(title+' bande annonce officielle');
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.style.color = '#ff879b';
      preview.append(image,link);
      if (id) {
        const play = document.createElement('button');
        play.textContent = 'Lire';
        play.onclick = () => {
          const frame = document.createElement('iframe');
          frame.title = 'Bande-annonce de '+title;
          frame.src = 'https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1';
          frame.allow = 'autoplay; fullscreen; encrypted-media';
          frame.referrerPolicy = 'strict-origin-when-cross-origin';
          frame.style.cssText = 'display:block;width:100%;aspect-ratio:16/9;border:0';
          image.replaceWith(frame);
          play.remove();
        };
        preview.append(play);
      }
      preview.hidden = false;
    };
    panel.append(button,preview);
    document.body.append(panel);
  }
  refresh();
  setInterval(refresh, 450);
})();
