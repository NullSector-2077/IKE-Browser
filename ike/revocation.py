"""The warning for a site whose certificate was revoked (1.2.0, the owner's choice of 2026-12-06: Mozilla's
lists, crlite.py; the page opens at once and the warning comes after it; the user may go past it).

The engine does not tell the browser which certificate a page came with (Qt gives it only for one it
refused). So for each https site opened, once a day, I.K.E. makes one connection of its own to it, in the
background, the way its own requests go (the same proxy, the same encrypted DNS): it reads the
certificate and the one that issued it, sends nothing and closes. The lists answer locally in a tenth of
a millisecond; only "revoked" does anything: the window's safety bar (securebar.py, "revoked"), with
"Go back" and "Continue anyway" (for this site, until I.K.E. closes), and the shield's red.

Never for an address of this computer or of the home network, a name without a dot, or a site the user
went past. Nothing waits for it: a site that does not answer in TIMEOUT_MS, a certificate the lists do not
cover or lists that are too old leave the page as it is. The lists are read once, in the background, and
again after the daily download (crlitefetch.py).
"""

import time

from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal

from . import crlite

TIMEOUT_MS = 15000
KNOWN_FOR = 24 * 3600            # a site is asked again after a day
AT_ONCE = 4                      # connections open together; the others wait their turn


class _Load(QThread):
    loaded = pyqtSignal(object)

    def run(self):
        self.loaded.emit(crlite.load())


class Checker(QObject):
    """One for the application: the lists, what each site answered, and the sites the user went past."""

    def __init__(self, app):
        super().__init__(app.qapp)
        self.app = app
        self.lists = None                 # crlite.Lists once read
        self.allowed = set()              # sites the user went past ("Continue anyway")
        self._known = {}                  # host -> (until, revoked)
        self._waiting = {}                # host -> [(window, view)] that opened it
        self._queue, self._open = [], {}  # hosts to ask, and the sockets asking now
        self._loader = None
        self._answers = []                # (host, question) read before the lists were
        self.reload()

    # -- the lists ------------------------------------------------------------------------------------
    def reload(self):
        """Read the stored lists again, in the background (at the start, and after a download)."""
        if self._loader is not None:
            return
        from . import background
        self._loader = _Load(self)
        self._loader.loaded.connect(self._loaded)
        background.start(self._loader)

    def _loaded(self, lists):
        self.lists, self._loader = lists, None
        answers, self._answers = self._answers, []
        for host, question in answers:
            self._answer(host, question)

    # -- a page opened --------------------------------------------------------------------------------
    def page(self, win, view):
        """A page was opened in view, a tab of win: ask about its site, if it is one to ask about."""
        url = view.url()
        host = url.host().lower()
        if url.scheme() != "https" or not _public(host) or host in self.allowed:
            return
        known = self._known.get(host)
        if known is not None and known[0] > time.monotonic():
            if known[1]:
                self._warn(win, view, host)
            return
        waiting = self._waiting.get(host)
        if waiting is None:                     # the first to open it: the site is asked
            self._waiting[host] = [(win, view)]
            self._queue.append(host)
            self._next()
        elif (win, view) not in waiting:
            waiting.append((win, view))

    def _next(self):
        while self._queue and len(self._open) < AT_ONCE:
            host = self._queue.pop(0)
            self._open[host] = _Ask(host, self)

    def _done(self, host, question):
        """The connection to host ended: question is what its certificate asks, or None."""
        self._open.pop(host, None)
        self._next()
        if question is None:
            self._settle(host, False)
        elif self.lists is None:
            self._answers.append((host, question))
        else:
            self._answer(host, question)

    def _answer(self, host, question):
        state = self.lists.state(*question)
        if state == crlite.REVOKED:
            import sys
            print("I.K.E.: the certificate of %s was revoked (Mozilla's CRLite)" % host, file=sys.stderr)
        self._settle(host, state == crlite.REVOKED)

    def _settle(self, host, revoked):
        self._known[host] = (time.monotonic() + KNOWN_FOR, revoked)
        for win, view in self._waiting.pop(host, ()):
            if revoked:
                self._warn(win, view, host)

    def _warn(self, win, view, host):
        """The safety bar over view, if it still shows a page of host."""
        try:
            url = view.url()
        except RuntimeError:                    # the tab was closed meanwhile
            return
        if url.host().lower() != host or host in self.allowed:
            return
        from .securebar import set_notice
        set_notice(view, "revoked", url)
        if win.current_view() is view:
            win.secure_bar.show_for(view)


class _Ask(QObject):
    """One connection to host's https port: its certificate and the issuer's, then closed."""

    def __init__(self, host, checker):
        super().__init__(checker)
        from PyQt6.QtNetwork import QSslSocket
        self.host, self.checker, self.ended = host, checker, False
        self.sock = QSslSocket(self)
        self.sock.encrypted.connect(self._read)
        self.sock.errorOccurred.connect(lambda _error: self._end(None))
        QTimer.singleShot(TIMEOUT_MS, lambda: self._end(None))
        from . import doh
        from .userscripts import _behind_proxy
        if doh.active() and not _behind_proxy(host):
            doh.lookup_async(host, self._resolved)       # the name asked of the encrypted DNS, as a page's
        else:
            self.sock.connectToHostEncrypted(host, 443)  # the proxy, if any, resolves it

    def _resolved(self, addresses):
        from .userscripts import is_local_address
        if self.ended or not addresses or any(is_local_address(a) for a in addresses):
            self._end(None)
            return
        self.sock.connectToHostEncrypted(addresses[0], 443, self.host)

    def _read(self):
        chain = self.sock.peerCertificateChain()
        question = None
        if len(chain) >= 2:
            question = crlite.question(bytes(chain[0].toDer()), bytes(chain[1].toDer()))
        self._end(question)

    def _end(self, question):
        if self.ended:
            return
        self.ended = True
        self.sock.abort()                    # nothing is sent: only the handshake was made
        self.checker._done(self.host, question)
        self.deleteLater()


def _public(host):
    """A site on the internet by its name: neither an address nor a name of the home network."""
    import ipaddress

    from .userscripts import is_local_name
    try:
        ipaddress.ip_address(host.strip("[]"))
        return False
    except ValueError:
        return bool(host) and not is_local_name(host)
