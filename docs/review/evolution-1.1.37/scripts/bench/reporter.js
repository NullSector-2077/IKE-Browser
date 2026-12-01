// Added to the local copy of Speedometer 3.1 (index.html) for the study: when
// the score appears, it is sent to the local server with the run's tag
// (?tag=...), so every browser reports the same way (no DevTools protocol).
(function () {
  var tag = new URLSearchParams(location.search).get('tag') || 'untagged';
  var t0 = Date.now();
  var iv = setInterval(function () {
    var e = document.querySelector('#result-number');
    if (e && e.textContent) {
      clearInterval(iv);
      var d = document.querySelector('#results-with-statistics') || document.querySelector('#detailed-results');
      fetch('/result', {method: 'POST', body: JSON.stringify({tag: tag, score: e.textContent,
        seconds: (Date.now() - t0) / 1000, ua: navigator.userAgent, detail: d ? d.innerText.slice(0, 2000) : ''})});
    }
  }, 2000);
})();
