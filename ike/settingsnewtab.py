"""The Settings page New tab page: tiles, counter and clock, the greeting and the holidays, the weather and its
city, the background photo and the planet, and their saving (a part of SettingsDialog, settingsdialog.py)."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .dialogs import _row
from .i18n import T
from .uistyle import Switch


class SettingsNewTab:
    """The page New tab page of SettingsDialog."""

    def _greeting_rows(self, f):
        """New tab page: the greeting and its tone, in a box of their own (greeting.py)."""
        box, g = self._group(T("Greeting"))
        self.nt_greeting = Switch(T("Greeting on the new tab page"))
        self.nt_greeting.setChecked(bool(self.cfg["newtab_greeting"]))
        _row(g, "", self.nt_greeting, T("A short hello at the top left, from the time of day; nothing leaves your computer."))
        self.nt_tone = QComboBox()
        self.nt_tone.addItem(T("Greetings only"), "greetings")
        self.nt_tone.addItem(T("Also friendly messages"), "friendly")
        self.nt_tone.setCurrentIndex(max(0, self.nt_tone.findData(self.cfg["newtab_greeting_tone"])))
        _row(g, T("Tone"), self.nt_tone,
             T("Friendly messages are short lines under the greeting: weather, small tips and curiosities."))
        f.addRow(box)

    def _weather_rows(self, f):
        """New tab page: the weather's switch, city and units, in a box of their own (weather.py)."""
        box, g = self._group(T("Weather on the new tab page"))
        self.city = QLineEdit(self.cfg["weather_city"])
        self.city.setPlaceholderText(T("City name"))
        self.city.setClearButtonEnabled(True)
        find = QPushButton(T("Find"))
        self.city_found = QWidget()               # results of "Find", shown when there are some
        found = QVBoxLayout(self.city_found)
        found.setContentsMargins(0, 0, 0, 0)
        self.city_results = QComboBox()
        self.city_status = QLabel("")
        found.addWidget(self.city_results)
        found.addWidget(self.city_status)
        self._city_pick = None
        self.city.returnPressed.connect(self._find_city)
        find.clicked.connect(self._find_city)
        self.city_results.activated.connect(self._city_chosen)
        self.app.weather.found.connect(self._cities_found)
        row = QHBoxLayout()
        row.addWidget(self.city, 1)
        row.addWidget(find)
        self.nt_weather = self._ext_row(g, "weather", T("Show the weather"))
        _row(g, T("City for the weather"), row,
             T("The weather comes from Open-Meteo (free, no account). Finding the city sends "
               "its name; after that only the coordinates of the city are sent, at most every "
               "30 minutes and only when a new tab is open. Your location is never asked."))
        g.addRow("", self.city_found)
        self._city_form = g
        self._show_found(False)
        self.unit = QComboBox()
        self.unit.addItem("°C", "celsius")
        self.unit.addItem("°F", "fahrenheit")
        self.unit.setCurrentIndex(max(0, self.unit.findData(self.cfg["weather_unit"])))
        _row(g, T("Temperature"), self.unit, T("Degrees Celsius or Fahrenheit."))
        self.wind_unit = QComboBox()
        self.wind_unit.addItem(T("Automatic"), "auto")
        for key, label in (("kmh", "km/h"), ("mph", "mph"), ("ms", "m/s"), ("kn", "kn")):
            self.wind_unit.addItem(label, key)
        self.wind_unit.setCurrentIndex(max(0, self.wind_unit.findData(self.cfg["weather_wind_unit"])))
        _row(g, T("Wind"), self.wind_unit, T("Automatic goes with the temperature unit."))
        self.pressure_unit = QComboBox()
        self.pressure_unit.addItem(T("Automatic"), "auto")
        for key, label in (("hpa", "hPa"), ("mbar", "mbar"), ("inhg", "inHg"), ("mmhg", "mmHg")):
            self.pressure_unit.addItem(label, key)
        self.pressure_unit.setCurrentIndex(max(0, self.pressure_unit.findData(self.cfg["weather_pressure_unit"])))
        _row(g, T("Pressure"), self.pressure_unit, T("Automatic goes with the temperature unit."))
        f.addRow(box)

    def _earth_rows(self, f):
        """New tab page: the arcs and the planet's grid of I.K.E.'s own photo, as in its menu
        (newtabmenu.ARCS, newtabbg.earth; 1.1.44, the owner: their level chosen in the menus)."""
        from . import newtabbg
        from .newtabmenu import ARCS
        self.bg_arcs = QComboBox()
        for key, label in ARCS:
            self.bg_arcs.addItem(T(label), key)
        arcs = self.cfg.get("newtab_arcs")
        self.bg_arcs.setCurrentIndex(max(0, self.bg_arcs.findData(arcs if arcs in newtabbg.ARCS else "light")))
        # as wide as its longest entry and a letter more: some styles draw the field a little narrower
        # than the size they ask for (Arch's, Chinese's full-width brackets: 2 px short)
        self.bg_arcs.setMinimumWidth(self.bg_arcs.sizeHint().width() + self.bg_arcs.fontMetrics().horizontalAdvance("M"))
        self.bg_grid = Switch(T("Grid on the planet"))
        self.bg_grid.setChecked(bool(self.cfg.get("newtab_earth_grid", True)))
        hint = T("Only on I.K.E.'s own photo filling the page, with the logo's light.")
        _row(f, T("Arcs that light up"), self.bg_arcs, hint)
        _row(f, "", self.bg_grid, hint)

    def _holiday_rows(self, f):
        """New tab page: the holidays to remember, one switch per tradition, all off at first (greeting.py)."""
        from . import greeting
        box, form = self._group(T("Holidays to remember"))
        note = QLabel(T("Choose the holidays you want remembered on the new tab page. "
                        "I.K.E. never guesses them by itself."))
        note.setWordWrap(True)
        form.addRow(note)
        chosen = self.cfg["greeting_holidays"]
        self.nt_holidays = {}
        for ident, name, hint in greeting.TRADITIONS:
            sw = Switch(T(name))
            sw.setChecked(ident in chosen)
            self.nt_holidays[ident] = sw
            _row(form, "", sw, T(hint) if hint else None)
        f.addRow(box)

    def _background_rows(self, f):
        """New tab page: a photo of the user's as its background (see newtabbg.py)."""
        from PyQt6.QtWidgets import QSlider

        from . import newtabbg
        self._bg_choice = None            # None: as it is; "": remove it; DEFAULT: I.K.E.'s own; a path: that file
        self.bg_preview = QLabel()
        self.bg_preview.setFixedSize(96, 54)
        self.bg_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bg_preview.setFrameShape(QFrame.Shape.StyledPanel)
        self.bg_info = QLabel("")
        self.bg_info.setWordWrap(True)
        choose = QPushButton(T("Choose…"))
        choose.setToolTip(T("A copy is kept in I.K.E.'s own folder. It is never sent anywhere."))
        choose.clicked.connect(self._choose_background)
        self.bg_remove = QPushButton(T("Remove"))
        self.bg_remove.clicked.connect(lambda: self._set_background(""))
        self.bg_default = QPushButton(T("Default"))
        self.bg_default.setToolTip(T("I.K.E.'s own photo"))
        self.bg_default.clicked.connect(lambda: self._set_background(newtabbg.DEFAULT))
        row = QHBoxLayout()
        row.addWidget(self.bg_preview)
        row.addWidget(self.bg_info, 1)
        row.addWidget(choose)
        row.addWidget(self.bg_default)
        row.addWidget(self.bg_remove)
        self.bg_fit = QComboBox()
        for key, label in (("fill", T("Fill the page")), ("fit", T("Show the whole photo")),
                           ("centre", T("Centre at its own size"))):
            self.bg_fit.addItem(label, key)
        self.bg_fit.setCurrentIndex(max(0, self.bg_fit.findData(self.cfg["newtab_bg_fit"])))
        self.bg_veil = QSlider(Qt.Orientation.Horizontal)
        self.bg_veil.setRange(0, newtabbg.VEIL_MAX)
        self.bg_veil.setPageStep(10)
        try:
            self.bg_veil.setValue(int(self.cfg["newtab_bg_veil"]))
        except (TypeError, ValueError):
            self.bg_veil.setValue(35)
        self.bg_veil.setToolTip(T("A veil in the page's own colour over the photo, to keep the text readable"))
        veil_value = QLabel("")
        veil_value.setMinimumWidth(veil_value.fontMetrics().horizontalAdvance("100%"))
        self.bg_veil.valueChanged.connect(lambda v: veil_value.setText("%d%%" % v))
        veil_value.setText("%d%%" % self.bg_veil.value())
        veil = QHBoxLayout()
        veil.addWidget(self.bg_veil, 1)
        veil.addWidget(veil_value)
        _row(f, T("Background photo"), row, T("A copy is kept in I.K.E.'s own folder. It is never sent anywhere."))
        _row(f, T("Photo placement"), self.bg_fit, T("How the photo covers the page."))
        _row(f, T("Veil over the photo"), veil,
             T("A veil in the page's own colour over the photo, to keep the text readable"))
        self._show_background(self._bg_shown(self.cfg))

    @staticmethod
    def _bg_shown(cfg):
        from . import newtabbg
        if newtabbg.is_default(cfg):
            return newtabbg.DEFAULT
        current = newtabbg.current(cfg)
        return str(current) if current else ""

    def _show_background(self, path):
        """Preview and controls for the photo at path ("" = none, DEFAULT = I.K.E.'s own)."""
        from PyQt6.QtGui import QPixmap

        from . import newtabbg
        default = path == newtabbg.DEFAULT
        if default:
            path = str(newtabbg.DEFAULT_FILE)
        image = None
        if path:
            image, _problem = newtabbg.load_small(path, 192)
        if image is None:
            self.bg_preview.setPixmap(QPixmap())
            self.bg_preview.setText("—")
            self.bg_info.setText(T("No photo"))
        else:
            size, _problem = newtabbg.probe(path)
            ratio = self.devicePixelRatioF()
            pm = QPixmap.fromImage(image).scaled(
                round(96 * ratio), round(54 * ratio), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            pm.setDevicePixelRatio(ratio)
            self.bg_preview.setText("")
            self.bg_preview.setPixmap(pm)
            self.bg_info.setText(T("I.K.E.'s own photo") if default else ("%d × %d" % size if size else ""))
        on = image is not None
        self.bg_default.setEnabled(not default)
        self.bg_remove.setEnabled(on)
        self.bg_fit.setEnabled(on)
        self.bg_veil.setEnabled(on)

    def _choose_background(self):
        from . import newtabbg
        path, _f = QFileDialog.getOpenFileName(self, T("Choose a photo"), str(Path.home()),
                                               "%s (%s)" % (T("Pictures"), newtabbg.filters()))
        if path:
            self._set_background(path)

    def _set_background(self, path):
        """Take a file as the photo to use when the settings are applied ("" = none)."""
        from . import newtabbg
        if path and path != newtabbg.DEFAULT:
            _size, problem = newtabbg.probe(path)
            if not problem:
                _image, problem = newtabbg.load_small(path, 192)
            if problem:
                self.bg_info.setText(T(problem))          # said in place; the choice made before stays
                return False
        self._bg_choice = path
        self._show_background(path)
        return True

    def _show_found(self, on):
        try:
            self._city_form.setRowVisible(self.city_found, on)     # Qt 6.4: no empty gap
        except AttributeError:
            self.city_found.setVisible(on)

    def _find_city(self):
        from . import i18n
        name = self.city.text().strip()
        if len(name) < 2:
            return
        self.city_status.setText(T("Searching…"))
        self.city_status.setVisible(True)
        self.city_results.setVisible(False)
        self._show_found(True)
        self.app.weather.find(name, i18n.current())

    def _cities_found(self, results):
        self.city_results.clear()
        for r in results:
            self.city_results.addItem(r["label"], r)
        self.city_results.setVisible(bool(results))
        self._show_found(True)
        self.city_status.setText("" if results else T("No city found with this name."))
        self.city_status.setVisible(not results)
        if results:
            self._city_chosen(0)

    def _city_chosen(self, i):
        self._city_pick = self.city_results.itemData(i)

    def _newtab_page(self):
        """Everything about the new tab page in one place: tiles, counter and clock, then the
        greeting, the holidays, the weather and the background, each in its box."""
        w = QWidget()
        f = QFormLayout(w)
        self.nt_tiles = QComboBox()
        for key, label in (("bookmarks", T("My bookmarks")), ("visited", T("The sites I visit most")),
                           ("none", T("None"))):
            self.nt_tiles.addItem(label, key)
        self.nt_tiles.setCurrentIndex(max(0, self.nt_tiles.findData(self.cfg["newtab_tiles"])))
        self.nt_tiles.setToolTip(T("The most visited sites are worked out from the history kept on this computer"))
        self.nt_unhide = QPushButton(T("Show the hidden tiles again"))
        self.nt_unhide.setEnabled(bool(self.cfg["newtab_tiles_hidden"]))
        self.nt_unhide.clicked.connect(lambda: (self.nt_unhide.setProperty("clear", True),
                                                self.nt_unhide.setEnabled(False)))
        tiles = QHBoxLayout()
        tiles.addWidget(self.nt_tiles, 1)
        tiles.addWidget(self.nt_unhide)
        self.nt_counter = QComboBox()
        self.nt_counter.addItem(T("This month (starts again on the first of each month)"), "month")
        self.nt_counter.addItem(T("Since I.K.E. was installed"), "total")
        self.nt_counter.setCurrentIndex(max(0, self.nt_counter.findData(self.cfg["blocked_counter"])))
        self._narrow(self.nt_counter)
        self._narrow(self.nt_tiles)
        _row(f, T("Site tiles"), tiles,
             T("The most visited sites are worked out from the history kept on this computer"))
        _row(f, T("Blocked counter"), self.nt_counter,
             T("How many ads and trackers I.K.E. blocked, shown on the new tab page."))
        self.nt_clock = Switch(T("Show the clock and the date"))
        self.nt_clock.setChecked(bool(self.cfg["newtab_clock"]))
        _row(f, "", self.nt_clock, T("The time and the date at the bottom of the page."))
        # 1.1.45 (the owner: everything in a logical order): each thing of the page in a box with its name
        self._greeting_rows(f)
        self._holiday_rows(f)
        self._weather_rows(f)
        box, g = self._group(T("Background"))
        self._background_rows(g)
        self._earth_rows(g)
        f.addRow(box)
        return w

    def _newtab_look(self):
        """What the new tab pages show: changed, the open ones are drawn again."""
        cfg = self.cfg
        return [cfg[k] for k in ("newtab_tiles", "blocked_counter", "ui_scheme", "newtab_arcs", "newtab_earth_grid")] \
            + [list(cfg["newtab_tiles_hidden"])]

    def _apply_newtab(self):
        """The new tab page's clock, greeting and weather (forgotten when its place or unit changed)."""
        cfg = self.cfg
        cfg["newtab_clock"] = self.nt_clock.isChecked()
        cfg["newtab_greeting"] = self.nt_greeting.isChecked()
        cfg["newtab_greeting_tone"] = self.nt_tone.currentData()
        cfg["greeting_holidays"] = [i for i, sw in self.nt_holidays.items() if sw.isChecked()]
        before = (cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"], cfg["weather_unit"])
        cfg["weather_unit"] = self.unit.currentData()
        cfg["weather_wind_unit"] = self.wind_unit.currentData()          # 1.1.25: the new tab reads them as it is drawn
        cfg["weather_pressure_unit"] = self.pressure_unit.currentData()
        if self._city_pick is not None:
            cfg["weather_city"] = self._city_pick["name"]
            cfg["weather_lat"] = round(self._city_pick["lat"], 2)
            cfg["weather_lon"] = round(self._city_pick["lon"], 2)
            self.city.setText(cfg["weather_city"])
            self._city_pick = None
            self._show_found(False)
        elif not self.city.text().strip():
            cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"] = "", None, None
        if before != (cfg["weather_city"], cfg["weather_lat"], cfg["weather_lon"], cfg["weather_unit"]):
            self.app.weather.forget()

    def _apply_background(self):
        """The new tab page's photo and its look; the look before."""
        cfg = self.cfg
        from . import newtabbg
        look = newtabbg.style(cfg)
        problem = ""
        if self._bg_choice == "":
            newtabbg.remove_photo(cfg)
        elif self._bg_choice == newtabbg.DEFAULT:
            newtabbg.use_default(cfg)
        elif self._bg_choice:
            problem = newtabbg.set_photo(cfg, self._bg_choice)
        self._bg_choice = None
        self._show_background(self._bg_shown(cfg))
        if problem:
            self.bg_info.setText(T(problem))
        cfg["newtab_bg_fit"] = self.bg_fit.currentData()
        cfg["newtab_bg_veil"] = self.bg_veil.value()
        cfg["newtab_arcs"] = self.bg_arcs.currentData()
        cfg["newtab_earth_grid"] = self.bg_grid.isChecked()
        return look
