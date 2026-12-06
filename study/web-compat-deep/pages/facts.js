// Diagnostic study 2026-12: the facts one realm (page, frame or worker) tells
// a site about the browser. Shared by the page and the workers; study only.
function ikeStudyFacts(g) {
  var n = g.navigator || {}, f = {};
  function safe(k, fn) { try { f[k] = fn(); } catch (e) { f[k] = 'ERR ' + e.name; } }
  safe('ua', function () { return n.userAgent; });
  safe('appVersion', function () { return n.appVersion; });
  safe('vendor', function () { return n.vendor; });
  safe('productSub', function () { return n.productSub; });
  safe('platform', function () { return n.platform; });
  safe('oscpu', function () { return n.oscpu === undefined ? '(absent)' : n.oscpu; });
  safe('uaData', function () { return n.userAgentData ? JSON.stringify(n.userAgentData.brands) : '(absent)'; });
  safe('chrome', function () { return typeof g.chrome; });
  safe('v8Stack', function () { return /\n\s+at /.test(new Error('x').stack || ''); });
  safe('captureStackTrace', function () { return typeof Error.captureStackTrace; });
  safe('deviceMemory', function () { return n.deviceMemory === undefined ? '(absent)' : n.deviceMemory; });
  safe('connection', function () { return 'connection' in n; });
  safe('hardwareConcurrency', function () { return n.hardwareConcurrency; });
  safe('languages', function () { return JSON.stringify(n.languages); });
  safe('intlLocale', function () { return Intl.DateTimeFormat().resolvedOptions().locale; });
  safe('webdriver', function () { return n.webdriver; });
  if (g.document) {
    safe('cssMoz', function () { return CSS.supports('-moz-appearance', 'none'); });
    safe('cssWebkitAppRegion', function () { return CSS.supports('-webkit-app-region', 'drag'); });
    safe('mozInnerScreenX', function () { return 'mozInnerScreenX' in g; });
    safe('webkitRequestFileSystem', function () { return 'webkitRequestFileSystem' in g; });
    safe('performanceMemory', function () { return 'memory' in g.performance; });
    safe('pdfViewerEnabled', function () { return n.pdfViewerEnabled; });
    safe('permissionsNotif', function () { return typeof Notification !== 'undefined' ? Notification.permission : '(absent)'; });
  }
  return f;
}
function ikeStudyHigh(g) {
  var d = g.navigator && g.navigator.userAgentData;
  if (!d) return Promise.resolve('(absent)');
  return d.getHighEntropyValues(['architecture', 'bitness', 'fullVersionList', 'model', 'platformVersion',
    'uaFullVersion', 'wow64', 'formFactors']).then(function (v) { return JSON.stringify(v); },
    function (e) { return 'ERR ' + e.name; });
}
