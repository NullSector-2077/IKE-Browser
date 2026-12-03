#!/usr/bin/env bash
set -euo pipefail

if (( $# < 1 )); then
    printf 'Usage: %s /path/to/IKE-1.1.41 [browser arguments...]\n' "${0##*/}" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
app=$(cd -- "$1" && pwd)
shift
runtime="$here/qtwebengine-6.146.0-alpha1-linux-x86_64"
[[ -f "$app/ike_boot.py" && -x "$runtime/lib/qt6/QtWebEngineProcess" ]] || {
    printf 'I.K.E. checkout or extracted runtime is missing.\n' >&2
    exit 2
}
umask 077
profile=$(mktemp -d "$here/ike-qt146-profile.XXXXXXXX")
if [[ -z ${XAUTHORITY:-} && -f "$HOME/.Xauthority" ]]; then
    export XAUTHORITY="$HOME/.Xauthority"
fi
export HOME="$profile"
export XDG_CONFIG_HOME="$profile/config" XDG_DATA_HOME="$profile/data"
export XDG_CACHE_HOME="$profile/cache" XDG_STATE_HOME="$profile/state"
mkdir -p "$XDG_CONFIG_HOME/ike-browser" "$profile/tmp"
export TMPDIR="$profile/tmp"
unset IKE_PROFILE IKE_TEST_HOOK IKE_TEST_SCRIPT IKE_TEST_OUT
unset QTWEBENGINE_DISABLE_SANDBOX QTWEBENGINE_CHROMIUM_FLAGS QTWEBENGINE_REMOTE_DEBUGGING
unset PYTHONPATH PYTHONHOME
export IKE_NO_SINGLE=1 PYTHONDONTWRITEBYTECODE=1
export LD_LIBRARY_PATH="$runtime/lib"
export QTWEBENGINEPROCESS_PATH="$runtime/lib/qt6/QtWebEngineProcess"
export QTWEBENGINE_RESOURCES_PATH="$runtime/share/qt6/resources"
export QTWEBENGINE_LOCALES_PATH="$runtime/share/qt6/translations/qtwebengine_locales"
printf '%s\n' '{"app_updates":"off","auto_update":false,"chrome_checked":4102444800,"last_lists_update":4102444800,"last_fast_update":4102444800,"lists_version":4}' > "$XDG_CONFIG_HOME/ike-browser/settings.json"
printf 'Trial profile: %s\n' "$profile"
exec /usr/bin/python3 "$app/ike_boot.py" "$@"
