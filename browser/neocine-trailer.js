(() => {
  if (window !== window.top || !['neocine.xyz', 'www.neocine.xyz'].includes(location.hostname)) return;
  const official = new Map([['violent night', 'a53e4HHnx_s'], ['the amazing spider-man', 'WLxul0Vzuhk']]);
  let previous = '';
  let lookupKey = '', resolvedId = '', retryAt = 0;
  function report() {
    const isDetail = /^\/(film|serie|tv)\/[^/]+\/?$/.test(location.pathname);
    const heading = document.querySelector('main h1, h1');
    const title = (heading?.textContent.trim() || heading?.querySelector('img')?.alt || document.title).split(/\s+[|–—]\s+/)[0].trim();
    let id = isDetail ? official.get(title.toLowerCase()) : '';
    if (isDetail && !id && /(?:^|\/)violent-night(?:-\d+)?\/?$/i.test(location.pathname)) id = official.get('violent night');
    if (isDetail && !id) {
      for (const link of document.querySelectorAll('a[href], iframe[src]')) {
        const label = [link.textContent, link.title, link.getAttribute('aria-label')].join(' ');
        if (!/bande[ -]annonce|\btrailer\b/i.test(label)) continue;
        const url = new URL(link.href || link.src, location.href);
        if (url.protocol !== 'https:' || !['www.youtube.com','youtube.com','www.youtube-nocookie.com','youtu.be'].includes(url.hostname)) continue;
        const candidate = url.searchParams.get('v') || url.pathname.split('/').pop();
        if (/^[\w-]{11}$/.test(candidate)) { id = candidate; break; }
      }
    }
    const date = document.body?.innerText.match(/(?:sortie|première diffusion)\s*[:\s]*[^\n]*?\b((?:19|20)\d{2})\b/i);
    const year = date?.[1] || document.title.match(/\(((?:19|20)\d{2})\)/)?.[1];
    if (isDetail && !id && year && title && title.toLowerCase() !== 'neocine') {
      const query = new URLSearchParams({title, year, type:location.pathname.startsWith('/film/')?'movie':'tv'});
      const key = location.pathname+'?'+query;
      if (key !== lookupKey || (retryAt && Date.now() >= retryAt)) {
        lookupKey = key;
        resolvedId = '';
        retryAt = 0;
        fetch('https://yoru.sellup.workers.dev/api/trailer?'+query, {credentials:'omit'})
          .then(response => { if (!response.ok) throw Error('Trailer unavailable'); return response.json(); })
          .then(result => { if (lookupKey === key && /^[A-Za-z0-9_-]{11}$/.test(result.id || '')) resolvedId = result.id; })
          .catch(() => { if (lookupKey === key) retryAt = Date.now()+60000; });
      }
      id = resolvedId;
    }
    let poster = '';
    if (id) {
      const cover = document.querySelector('main img[alt*="affiche" i], main img[alt*="poster" i], main img[src*="image.tmdb.org"][src*="/w342/"], main img[src*="image.tmdb.org"][src*="/w500/"]');
      const source = cover?.getAttribute('src') || document.querySelector('meta[property="og:image"]')?.content || '';
      poster = source.match(/^https:\/\/image\.tmdb\.org\/t\/p\/(?:original|w\d+)\/([\w-]+\.(?:jpg|jpeg|png|webp))$/i)?.[1] || '';
    }
    const value = JSON.stringify({type:'yoru-trailer', id:id || '', title:title.slice(0,120), poster, url:location.href});
    if (value !== previous) { previous = value; window.chrome?.webview?.postMessage(JSON.parse(value)); }
  }
  setInterval(report, 500);
})();
