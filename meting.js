// Bezoekers tellen met Cloudflare Web Analytics: zonder cookies, zonder profielen. Leeg = de teller staat uit.
// De privacytekst in de app leest dezelfde instelling, zodat die altijd klopt.
window.METING = '';
(() => {
  const n = navigator;
  if (!window.METING || location.hostname !== 'pocketpolitiek.nl' || n.globalPrivacyControl || n.doNotTrack === '1') return;
  const s = document.createElement('script');
  s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.defer = true;
  // spa uit: bladeren binnen de app telt niet als nieuw bezoek
  s.setAttribute('data-cf-beacon', JSON.stringify({ token: window.METING, spa: false }));
  document.head.append(s);
})();
