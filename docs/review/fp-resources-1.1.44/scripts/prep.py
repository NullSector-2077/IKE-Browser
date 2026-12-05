"""prep.py HOME LEVEL [SETTINGS-JSON]: the quiet profile of the tests, at a protection level."""
import hashlib
import json
import sys
from pathlib import Path

home, level = Path(sys.argv[1]), sys.argv[2]
cfg = home / ".config/ike-browser"
data = home / ".local/share/ike-browser"
cfg.mkdir(parents=True, exist_ok=True)
settings = {"lists_version": 4, "last_lists_update": 4102444800, "last_fast_update": 4102444800,
            "last_darklists_update": 4102444800, "chrome_checked": 4102444800, "app_updates": "off",
            "auto_update": False, "newtab_bg": "", "newtab_bg_118": True, "app_updates_1113": True,
            "shield_level": level}
if len(sys.argv) > 3:
    settings.update(json.loads(sys.argv[3]))
(cfg / "settings.json").write_text(json.dumps(settings))
(data / "lists").mkdir(parents=True, exist_ok=True)
name = hashlib.sha1(b"https://easylist.to/easylist/easylist.txt").hexdigest()[:16] + ".txt"
(data / "lists" / name).write_text("||ads.example.test^\n/banner-ad.$image\n##.ike-test-ad\n")
