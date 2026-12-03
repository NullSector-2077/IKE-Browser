# Runtime Qt WebEngine 6.146.0-alpha1 per I.K.E. 1.1.41

Linux x86-64, build Release con Clang 23.1.5 e LLD su CachyOS (famiglia Arch). Qt base 6.12.1, PyQt6 6.12.1 e binding PyQt6-WebEngine/PyQt6-Pdf 6.140.1. Il runtime sperimentale ha restituito Qt WebEngine 6.146.0 e Chromium **146.0.7680.216** dentro I.K.E. Il riferimento ha caricato Qt WebEngine 6.140.0 e Chromium **140.0.7339.264**.

## Uso e dipendenze

Eseguire `sha256sum -c qtwebengine-6.146.0-alpha1-linux-x86_64.tar.gz.sha256`, estrarre l’archivio accanto al launcher e avviare `./launch-ike-qt146.sh /percorso/al/checkout-di-IKE-1.1.41`. Il launcher crea un profilo di prova nuovo accanto a sé. Usare un checkout con le normali dipendenze di I.K.E. e il suo modulo AdBlock disponibile. Le librerie QtPdf e QtPdfWidgets locali accompagnano QtWebEngineCore e QtWebEngineWidgets per riprodurre le librerie usate nella prova.

- Qt e binding Arch della macchina di prova: `qt6-base`, `qt6-declarative`, `qt6-positioning`, `qt6-webchannel`, `qt6-svg`, `qt6-webengine` 6.140.0, `python`, `python-pyqt6`, `python-pyqt6-webengine`, `python-pyqt6-pdf`.
- Dipendenze applicative Arch: `python-cryptography`, `python-jeepney`, `publicsuffix-list`, `hicolor-icon-theme`.
- Librerie di sistema da risolvere sul dispositivo: glibc e runtime GCC, Mesa e libglvnd, D-Bus, NSS/NSPR, ALSA, librerie X11/XCB e xkbcommon, Fontconfig, FreeType e HarfBuzz, Snappy, OpenH264, Opus, libjpeg-turbo, libpng, libtiff, libwebp, OpenJPEG, libxml2, libxslt, Expat, LCMS2, Minizip, zlib e systemd-libs. Servono le ABI compatibili con la build Arch/CachyOS indicata.

## Risultati salvati

Trentasei test iniziali superati su 146, inclusi avvio, Dark Engine, versione in I.K.E. e provenienza della libreria e del renderer. I test grafici usavano Qt offscreen e il runner disattivava il sandbox Chromium.

| Motore | Passati | Falliti | Saltati | Falliti dopo ripetizione mirata |
| --- | ---: | ---: | ---: | ---: |
| Chromium 140 | 2.622 | 32 | 46 | 12 su 47 |
| Chromium 146 | 2.608 | 46 | 46 | 25 su 47 |

La ripetizione ha isolato gli errori causati da opzioni pytest ereditate. Due casi su 146 sono passati impostando la ricerca delle risorse Qt nella copia locale di Python. Dei fallimenti riprodotti, 12 erano comuni e 13 specifici di 146. Questi ultimi riguardavano fingerprinting, rete locale, bounce tracking, passkey, contrasto e video/GPU.

| Mediana di 3 prove | 140 spento | 140 acceso | 146 spento | 146 acceso |
| --- | ---: | ---: | ---: | ---: |
| Avvio con profilo nuovo (ms) | 716 | 735 | 704 | 699 |
| Avvio con profilo riutilizzato (ms) | 601 | 596 | 573 | 569 |
| Pagina pesante (ms) | 174 | 177 | 268 | 267 |
| 30 frame in Balanced (ms) | 138 | 170 | 168 | 195 |
| 30 frame in Kontrol (ms) | 507 | 597 | 607 | 888 |
| Memoria PSS con 10 schede (MiB) | 888 | 951 | 978 | 1.058 |

I benchmark sono stati eseguiti con lo stesso checkout, profili separati e pagine su localhost. Restano da verificare il launcher, il runtime estratto dall’archivio, altre distribuzioni e una sessione desktop con sandbox attivo. I risultati si riferiscono al runtime installato originariamente nel laboratorio.

## Riproduzione

Usare [Qt WebEngine](https://github.com/qt/qtwebengine/tree/4ac494517a005c8ff809d55d47ad87c98f57eaec) e il suo [sottoprogetto Chromium](https://github.com/qt/qtwebengine-chromium/tree/c7d28a7e0beb1373aef376187f2dbd75c5e1c5ab), entrambi ai commit fissati. Configurare CMake con Ninja, Release, Clang/LLD, prefisso locale, test ed esempi Qt disabilitati e `QT_FEATURE_webengine_proprietary_codecs=ON`. Usare Node.js, gperf, bison, flex, Rust con bindgen e Python 3.14 con html5lib.

- In `chromium/v8/BUILD.gn`, aggiungere `src/extensions/gc-extension.cc` a `jumbo_excluded_sources` di `v8_base_without_compiler`. Il file C++ viene compilato a parte per evitare il conflitto fra i due tipi `GCType`.
- Con il Protobuf Python di sistema della macchina di prova, bloccare l’import di `google._upb` solo nell’ambiente dei generatori, ad esempio in un `sitecustomize.py` di build con `sys.modules["google._upb"] = None`. Il generatore usa così il Protobuf Python incluso in Chromium.
- Consentire il socket Unix locale al forkserver Python usato da Mojo.
- A confezionamento avvenuto, sono stati normalizzati 44 prefissi di percorso di diagnostica C++ nella copia della libreria Core, mantenendo la lunghezza esatta dei byte sostituiti. Il runtime originale è rimasto intatto. Per una build riproducibile senza questi prefissi personali, applicare una mappatura dei percorsi sorgente nelle opzioni del compilatore e verificare il binario ottenuto.
