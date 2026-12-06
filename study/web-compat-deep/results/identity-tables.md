## Realms (second visit)

| program | host | page | dedicated worker | shared worker | service worker | getClientCapabilities | canvas export/read/round trip |
|---|---|---|---|---|---|---|---|
| bare-qt | accounts.google.com | Chrome 140.0.0.0 +QtWebEngine, uaData, 8/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| bare-qt | www.example.test | Chrome 140.0.0.0 +QtWebEngine, uaData, 8/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| bare-qt-nohints | accounts.google.com | Chrome 140.0.0.0 +QtWebEngine, uaData, 8/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| bare-qt-nohints | www.example.test | Chrome 140.0.0.0 +QtWebEngine, uaData, 8/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | Chrome 140.0.0.0 +QtWebEngine, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| ike-off | accounts.google.com | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| ike-off | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | NEVER (3 s) | =/=/= |
| ike-compatibility | accounts.google.com | Firefox 161.0, no uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 17 keys | =/=/= |
| ike-compatibility | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 21 keys | =/=/= |
| ike-balanced | accounts.google.com | Firefox 161.0, no uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 17 keys | =/=/≠ |
| ike-balanced | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 21 keys | =/=/≠ |
| ike-kontrol | accounts.google.com | Firefox 161.0, no uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 17 keys | =/=/≠ |
| ike-kontrol | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 21 keys | =/=/≠ |
| ike-maximum | accounts.google.com | Firefox 161.0, no uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | error event | refused: TypeError Failed to register a  | 17 keys | =/=/≠ |
| ike-maximum | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | error event | refused: TypeError Failed to register a  | 21 keys | =/=/≠ |
| ike-balanced-nofirefox | accounts.google.com | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 21 keys | =/=/= |
| ike-balanced-nofirefox | www.example.test | Chrome 140.0.0.0, uaData, 8/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | Chrome 140.0.0.0, uaData, 3/8 Blink tells | 21 keys | =/=/≠ |

## Requests (second visit): User-Agent and client hints

| program | host | path | User-Agent | Sec-CH-UA* sent | sent empty | naming the engine |
|---|---|---|---|---|---|---|
| bare-qt | accounts.google.com | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | accounts.google.com | /favicon.ico | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | accounts.google.com | /xhr | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | accounts.google.com | /dw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | accounts.google.com | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | accounts.google.com | /shw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | accounts.google.com | /sw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | accounts.google.com | /from-sw | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | accounts.google.com | /probe.html | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | www.example.test | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | www.example.test | /favicon.ico | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | www.example.test | /xhr | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt | www.example.test | /dw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | www.example.test | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | www.example.test | /shw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | www.example.test | /sw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | www.example.test | /from-sw | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt | www.example.test | /probe.html | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | accounts.google.com | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | accounts.google.com | /favicon.ico | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | accounts.google.com | /xhr | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | accounts.google.com | /dw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | accounts.google.com | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | accounts.google.com | /shw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | accounts.google.com | /sw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | accounts.google.com | /from-sw | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | accounts.google.com | /probe.html | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | www.example.test | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | www.example.test | /favicon.ico | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | www.example.test | /xhr | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| bare-qt-nohints | www.example.test | /dw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | www.example.test | /facts.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | www.example.test | /shw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | www.example.test | /sw.js | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | www.example.test | /from-sw | Chrome 140.0.0.0 +QtWebEngine | 0 | - | - |
| bare-qt-nohints | www.example.test | /probe.html | Chrome 140.0.0.0 +QtWebEngine | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | accounts.google.com | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | accounts.google.com | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | accounts.google.com | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | accounts.google.com | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | accounts.google.com | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | accounts.google.com | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | accounts.google.com | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | accounts.google.com | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | accounts.google.com | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-off | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | www.example.test | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | www.example.test | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | www.example.test | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-off | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | accounts.google.com | /facts.js | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | accounts.google.com | /xhr | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | accounts.google.com | /favicon.ico | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | accounts.google.com | /dw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-compatibility | accounts.google.com | /facts.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-compatibility | accounts.google.com | /shw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-compatibility | accounts.google.com | /sw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-compatibility | accounts.google.com | /from-sw | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-compatibility | accounts.google.com | /probe.html | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-compatibility | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-compatibility | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-compatibility | www.example.test | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-compatibility | www.example.test | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-compatibility | www.example.test | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-compatibility | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | accounts.google.com | /facts.js | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | accounts.google.com | /xhr | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | accounts.google.com | /favicon.ico | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | accounts.google.com | /dw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-balanced | accounts.google.com | /facts.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-balanced | accounts.google.com | /shw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-balanced | accounts.google.com | /sw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-balanced | accounts.google.com | /from-sw | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-balanced | accounts.google.com | /probe.html | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced | www.example.test | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced | www.example.test | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced | www.example.test | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | accounts.google.com | /facts.js | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | accounts.google.com | /xhr | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | accounts.google.com | /favicon.ico | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | accounts.google.com | /dw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-kontrol | accounts.google.com | /facts.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-kontrol | accounts.google.com | /shw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-kontrol | accounts.google.com | /sw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-kontrol | accounts.google.com | /from-sw | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-kontrol | accounts.google.com | /probe.html | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-kontrol | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-kontrol | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-kontrol | www.example.test | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-kontrol | www.example.test | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-kontrol | www.example.test | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-kontrol | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | accounts.google.com | /facts.js | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | accounts.google.com | /xhr | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | accounts.google.com | /favicon.ico | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | accounts.google.com | /dw.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-maximum | accounts.google.com | /facts.js | Firefox 161.0 | 3 | ua,mobile,platform | - |
| ike-maximum | accounts.google.com | /probe.html | Firefox 161.0 | 11 | ua,mobile,platform | arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-maximum | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-maximum | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-maximum | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | accounts.google.com | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | accounts.google.com | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | accounts.google.com | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | accounts.google.com | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | accounts.google.com | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | accounts.google.com | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | accounts.google.com | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | accounts.google.com | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | accounts.google.com | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | www.example.test | /facts.js | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | www.example.test | /xhr | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | www.example.test | /favicon.ico | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
| ike-balanced-nofirefox | www.example.test | /dw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | www.example.test | /facts.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | www.example.test | /shw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | www.example.test | /sw.js | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | www.example.test | /from-sw | Chrome 140.0.0.0 | 0 | - | - |
| ike-balanced-nofirefox | www.example.test | /probe.html | Chrome 140.0.0.0 | 11 | - | ua,arch,bitness,full-version,full-version-list,platform-version |
