/* عدّاد تغييرات DOM — مسار تجربة فقط. بيكتب في localStorage كل ثانية عشان نقدر
   نقراه من تاب تاني لو التاب علّق. */
(function () {
  var KEY = 'egx_probe_v1';
  var c = 0, t0 = Date.now();
  try {
    new MutationObserver(function (recs) { c += recs.length; })
      .observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  } catch (e) {}
  setInterval(function () {
    try {
      var now = Date.now();
      var rec = { c: c, dt: now - t0, per: Math.round(c / ((now - t0) / 1000)), tab: (JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {}).tab || '', url: location.href.slice(-60), at: now };
      c = 0; t0 = now;
      localStorage.setItem(KEY, JSON.stringify(rec));
    } catch (e) {}
  }, 1000);
})();
