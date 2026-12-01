// Added to the local copies of JetStream 2.2 and MotionMark 1.3 for the speed study: starts the
// benchmark by itself and sends the score to the local server with the run's tag (?tag=...).
(function () {
  var tag = new URLSearchParams(location.search).get('tag') || 'untagged';
  var t0 = Date.now(), started = false;
  var iv = setInterval(function () {
    var js = document.getElementById('result-summary');
    if (js) {                                    // JetStream
      var st = document.getElementById('status');
      if (!started && st && st.querySelector('a.button') && window.JetStream) { started = true; JetStream.start(); }
      var sc = js.querySelector('.score');
      if (js.classList.contains('done') && sc) {
        clearInterval(iv);
        var cats = '';
        try { if (typeof categoryScores !== 'undefined' && categoryScores) for (var [c, s] of categoryScores) cats += c + ': ' + geomean(s).toFixed(2) + '\n'; } catch (e) {}
        fetch('/result', {method: 'POST', body: JSON.stringify({tag: tag, bench: 'jetstream2.2', score: sc.textContent,
          seconds: (Date.now() - t0) / 1000, ua: navigator.userAgent, detail: cats})});
      }
      return;
    }
    var btn = document.getElementById('start-button');   // MotionMark
    if (btn && !started && window.benchmarkController) { started = true; setTimeout(function () { benchmarkController.startBenchmark(); }, 1500); }
    var mm = document.querySelector('#results .score');
    if (mm && mm.textContent.trim()) {
      clearInterval(iv);
      var det = document.querySelector('#results-score') || document.querySelector('#results');
      fetch('/result', {method: 'POST', body: JSON.stringify({tag: tag, bench: 'motionmark1.3', score: mm.textContent.trim(),
        seconds: (Date.now() - t0) / 1000, ua: navigator.userAgent, detail: det ? det.innerText.slice(0, 1500) : ''})});
    }
  }, 1000);
})();
