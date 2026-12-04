(() => {
  if (window !== window.top || !['neocine.xyz', 'www.neocine.xyz'].includes(location.hostname)) return;
  const official = new Map([['violent night', 'a53e4HHnx_s'], ['the amazing spider-man', 'WLxul0Vzuhk']]);
  let previous = '';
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
        if (!['www.youtube.com','youtube.com','www.youtube-nocookie.com','youtu.be'].includes(url.hostname)) continue;
        const candidate = url.searchParams.get('v') || url.pathname.split('/').pop();
        if (/^[\w-]{11}$/.test(candidate)) { id = candidate; break; }
      }
    }
    const value = JSON.stringify({type:'yoru-trailer', id:id || '', title:title.slice(0,120), url:location.href});
    if (value !== previous) { previous = value; window.chrome?.webview?.postMessage(JSON.parse(value)); }
  }
  setInterval(report, 500);
})();
