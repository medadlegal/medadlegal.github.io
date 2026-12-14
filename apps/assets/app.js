/* متجر تطبيقات مِداد — يعرض صور التطبيق من ملف الإصدار */
(function () {
  var box = document.getElementById('shots');
  if (!box) return;
  var empty = document.getElementById('shots-empty');

  fetch('version.json', { cache: 'no-store' })
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var shots = (data && data.screenshots) || [];
      var added = 0;
      shots.forEach(function (s) {
        var url = typeof s === 'string' ? s : (s && s.url);
        if (!url) return;
        var alt = (s && s.alt) || 'صورة من التطبيق';
        var fig = document.createElement('figure');
        fig.className = 'shot';
        fig.style.margin = '0';
        var img = document.createElement('img');
        img.src = url;
        img.alt = alt;
        img.loading = 'lazy';
        img.decoding = 'async';
        fig.appendChild(img);
        box.appendChild(fig);
        added++;
      });
      if (added && empty) empty.hidden = true;
    })
    .catch(function () { /* لو الملف مش متاح، تفضل رسالة «مفيش صور» */ });
})();
