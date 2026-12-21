// 퍼널 이벤트: URL의 utm_* 를 세션에 저장하고 page_view 를 /api/events 로 보낸다.
// 실패해도 페이지 동작에 영향을 주지 않는다. 다른 이벤트는 window.tbTrack('paywall_view') 처럼 보낸다.
(function () {
  var KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'];
  try {
    var q = new URLSearchParams(location.search);
    // 새 UTM이 붙어 들어오면 이전 값을 통째로 바꾼다 (섞이지 않게)
    if (KEYS.some(function (k) { return q.get(k); })) {
      KEYS.forEach(function (k) {
        var v = q.get(k);
        if (v) sessionStorage.setItem(k, v.slice(0, 100));
        else sessionStorage.removeItem(k);
      });
    }
  } catch (e) {}

  function track(name) {
    try {
      var body = { event_name: name, page: location.pathname.slice(0, 200) };
      KEYS.forEach(function (k) {
        var v = sessionStorage.getItem(k);
        if (v) body[k] = v;
      });
      var headers = { 'Content-Type': 'application/json' };
      var token = localStorage.getItem('access_token');
      if (token) headers.Authorization = 'Bearer ' + token;
      fetch('/api/events', { method: 'POST', headers: headers, body: JSON.stringify(body), keepalive: true })
        .catch(function () {});
    } catch (e) {}
  }

  window.tbTrack = track;
  track('page_view');
})();
