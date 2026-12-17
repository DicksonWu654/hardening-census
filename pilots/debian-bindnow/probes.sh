#!/bin/bash
set -euo pipefail
probe=$2
if [[ $1 == deps ]]; then
    case "$probe" in
        gst) printf '%s\n' 'gstreamer1.0-tools gstreamer1.0-plugins-base' ;;
        pam*) printf '%s\n' 'pamtester' ;;
        opensc) printf '%s\n' 'p11-kit opensc pcscd' ;;
        softhsm) printf '%s\n' 'p11-kit opensc' ;;
        xorg) printf '%s\n' 'xserver-xorg-core xserver-xorg-video-dummy x11-xserver-utils x11-utils' ;;
        x11-display) printf '%s\n' 'xvfb x11-xserver-utils x11-utils xauth' ;;
        glib-networking|gio) printf '%s\n' 'glib-networking libglib2.0-bin' ;;
        nss) printf '%s\n' 'libnss3-tools' ;;
    esac
    exit 0
fi
repo=$3
package=$4
inventory="${repo}-elf.json"

shipped() {
    python3 -I - "$inventory" "$1" <<'PY'
import json
import re
import sys
from pathlib import Path
for binary in json.loads(Path(sys.argv[1]).read_text()):
    if binary["kind"] != "binary":
        continue
    for entry in binary["elf"]:
        path = entry["path"]
        if entry["dynamic"] and re.search(sys.argv[2], path) and Path(path).is_file():
            print(path)
PY
}

pam_load() {
    local module=$1 expected=$2 trace rc=0
    trace=$(mktemp)
    printf 'auth required %s\n' "$module" > /etc/pam.d/census-trial
    LD_DEBUG=files pamtester census-trial builder authenticate 2>"$trace" || rc=$?
    grep -F "calling init: $module" "$trace"
    grep -F 'pamtester:' "$trace" || true
    test "$rc" -eq "$expected"
}

case "$probe" in
    gst)
        export GST_REGISTRY=/tmp/census-gst.registry GST_REGISTRY_FORK=no
        gst-inspect-1.0 --version
        gst-inspect-1.0 --print-blacklist
        gst-inspect-1.0 -a > /tmp/census-gst-inspect
        tail -n 8 /tmp/census-gst-inspect
        mapfile -t plugins < <(shipped '/gstreamer-1\.0/libgst[^/]+\.so$')
        for plugin in "${plugins[@]}"; do
            printf 'Inspecting %s\n' "$plugin"
            gst-inspect-1.0 "$plugin" > /tmp/census-gst-plugin
            sed -n '1,15p' /tmp/census-gst-plugin
        done
        gst-launch-1.0 -q fakesrc num-buffers=2 '!' fakesink
        test "${#plugins[@]}" -gt 0
        ;;
    pam)
        mapfile -t modules < <(shipped '/security/pam_[^/]+\.so$')
        test "${#modules[@]}" -gt 0
        printf 'auth optional %s\n' "${modules[@]}" > /etc/pam.d/census-trial
        LD_DEBUG=files python3 -I - 2>/tmp/census-pam-loaders <<'PYCODE'
import ctypes as C
pam = C.CDLL("libpam.so.0")
callback_type = C.CFUNCTYPE(C.c_int, C.c_int, C.c_void_p, C.c_void_p, C.c_void_p)

class Conversation(C.Structure):
    _fields_ = [("callback", callback_type), ("context", C.c_void_p)]

callback = callback_type(lambda count, messages, responses, context: 19)
conversation = Conversation(callback, None)
handle = C.c_void_p()
pam.pam_start.argtypes = [C.c_char_p, C.c_char_p, C.POINTER(Conversation), C.POINTER(C.c_void_p)]
pam.pam_end.argtypes = [C.c_void_p, C.c_int]
assert pam.pam_start(b"census-trial", b"builder", C.byref(conversation), C.byref(handle)) == 0
assert pam.pam_end(handle, 0) == 0
PYCODE
        for module in "${modules[@]}"; do
            if ! grep -F "calling init: $module" /tmp/census-pam-loaders; then
                grep -E 'symbol lookup|error|undefined symbol' /tmp/census-pam-loaders || true
                exit 1
            fi
        done
        mapfile -t permit < <(shipped '/security/pam_permit\.so$')
        mapfile -t deny < <(shipped '/security/pam_deny\.so$')
        pam_load "${permit[0]}" 0
        pam_load "${deny[0]}" 1
        ;;
    pam-p11|pam-ssh-agent-auth|pam-krb5)
        mapfile -t modules < <(shipped '/security/pam_[^/]+\.so$')
        test "${#modules[@]}" -gt 0
        for module in "${modules[@]}"; do pam_load "$module" 1; done
        ;;
    p11-kit)
        p11-kit list-modules
        mapfile -t modules < <(shipped '/pkcs11/[^/]+\.so$')
        test "${#modules[@]}" -gt 0
        for module in "${modules[@]}"; do
            p11-kit list-tokens --provider="$module" pkcs11:
        done
        ;;
    opensc)
        install -d /run/pcscd
        pcscd --foreground > /tmp/census-pcscd.log 2>&1 &
        pid=$!
        trap 'kill "$pid" 2>/dev/null || true; cat /tmp/census-pcscd.log' EXIT
        for delay in {1..40}; do
            if [[ -S /run/pcscd/pcscd.comm ]]; then break; fi
            kill -0 "$pid"
            sleep 0.1
        done
        test -S /run/pcscd/pcscd.comm
        mapfile -t modules < <(shipped '/opensc-pkcs11\.so$')
        rc=0
        pkcs11-tool --module "${modules[0]}" --show-info > /tmp/census-opensc-info 2>&1 || rc=$?
        cat /tmp/census-opensc-info
        grep -Eq '^Library +OpenSC smartcard framework' /tmp/census-opensc-info
        if (( rc != 0 )); then grep -Fx 'No slots.' /tmp/census-opensc-info; fi
        ;;
    softhsm)
        mkdir -p /tmp/census-tokens
        export SOFTHSM2_CONF=/tmp/census-softhsm
        printf 'directories.tokendir = /tmp/census-tokens\nobjectstore.backend = file\n' > "$SOFTHSM2_CONF"
        softhsm2-util --init-token --free --label census --so-pin 97654321 --pin 234567
        mapfile -t modules < <(shipped '/libsofthsm2\.so$')
        pkcs11-tool --module "${modules[0]}" --list-token-slots
        ;;
    libp11)
        mapfile -t providers < <(shipped '/ossl-modules/pkcs11prov\.so$')
        test "${#providers[@]}" -eq 1
        openssl list -providers -verbose -provider "${providers[0]}"
        ;;
    nss)
        mkdir /tmp/census-nss
        certutil -N -d sql:/tmp/census-nss --empty-password
        modutil -dbdir sql:/tmp/census-nss -list
        certutil -L -d sql:/tmp/census-nss
        ;;
    mdns)
        rc=0
        LD_DEBUG=files getent -s mdns4_minimal hosts census-no-such-host.local 2>/tmp/census-nss-trace || rc=$?
        grep -F 'calling init:' /tmp/census-nss-trace | grep -F libnss_mdns4_minimal
        test "$rc" -eq 2
        ;;
    nss-wrapper)
        mapfile -t libs < <(shipped '/libnss_wrapper\.so$')
        printf 'census:x:41999:41999:Census:/tmp:/bin/false\n' > /tmp/census-passwd
        printf 'census:x:41999:\n' > /tmp/census-group
        NSS_WRAPPER_PASSWD=/tmp/census-passwd NSS_WRAPPER_GROUP=/tmp/census-group \
            LD_PRELOAD="${libs[0]}" getent passwd census | grep '41999'
        ;;
    gio|glib-networking)
        /usr/bin/python3 -I - <<'PY'
import ctypes as C
gio = C.CDLL("libgio-2.0.so.0")
gio.g_tls_backend_get_default.restype = C.c_void_p
gio.g_tls_backend_supports_tls.argtypes = [C.c_void_p]
gio.g_type_name_from_instance.argtypes = [C.c_void_p]
gio.g_type_name_from_instance.restype = C.c_char_p
backend = gio.g_tls_backend_get_default()
print(gio.g_type_name_from_instance(backend).decode())
assert gio.g_tls_backend_supports_tls(backend)
PY
        ;;
    pixbuf)
        query=$(find /usr/lib -name gdk-pixbuf-query-loaders -type f -print -quit)
        test -n "$query"
        "$query" > /tmp/census-pixbuf-loaders
        cat /tmp/census-pixbuf-loaders
        mapfile -t modules < <(shipped '/loaders/[^/]+\.so$')
        for module in "${modules[@]}"; do
            "$query" "$module" | grep -F "$module"
        done
        /usr/bin/python3 -I - <<'PYCODE'
import base64
import ctypes as C
from pathlib import Path

path = Path("/tmp/census.png")
path.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"))
pixbuf = C.CDLL("libgdk_pixbuf-2.0.so.0")
pixbuf.gdk_pixbuf_new_from_file.argtypes = [C.c_char_p, C.c_void_p]
pixbuf.gdk_pixbuf_new_from_file.restype = C.c_void_p
pixbuf.gdk_pixbuf_get_width.argtypes = [C.c_void_p]
pixbuf.gdk_pixbuf_get_height.argtypes = [C.c_void_p]
image = pixbuf.gdk_pixbuf_new_from_file(bytes(path), None)
assert image and pixbuf.gdk_pixbuf_get_width(image) == pixbuf.gdk_pixbuf_get_height(image) == 1
print("Decoded 1x1 PNG through GdkPixbuf")
PYCODE
        ;;
    imagemagick)
        magick=$(command -v magick || command -v magick-im7.q16 || command -v convert-im7.q16)
        "$magick" -list format > /tmp/census-magick-formats
        cat /tmp/census-magick-formats
        for format in png jpeg gif tiff webp bmp ppm ico; do
            "$magick" -size 8x8 xc:steelblue "/tmp/census.$format"
            "$magick" "/tmp/census.$format" -format '%m %wx%h\n' info:
        done
        ;;
    sasl)
        pluginviewer=$(command -v saslpluginviewer || command -v pluginviewer)
        for mode in -s -c -a; do "$pluginviewer" "$mode"; done
        ;;
    x11|x11-display)
        mapfile -t libs < <(shipped '/lib[^/]+\.so\.[0-9.]+$')
        test "${#libs[@]}" -gt 0
        /output/dlopen "${libs[@]}"
        if [[ $probe == x11-display || $package == libxss ]]; then
            xvfb-run -a sh -ec 'xdpyinfo >/dev/null; xrandr --current'
        fi
        ;;
    xorg)
        cat > /tmp/census-xorg.conf <<'CONFIG'
Section "Device"
    Identifier "Census"
    Driver "dummy"
    VideoRam 256000
EndSection
Section "Screen"
    Identifier "CensusScreen"
    Device "Census"
    DefaultDepth 24
    SubSection "Display"
        Depth 24
        Virtual 1024 768
    EndSubSection
EndSection
CONFIG
        Xorg :99 -noreset -nolisten tcp -ac -config /tmp/census-xorg.conf -logfile /tmp/census-xorg.log &
        pid=$!
        trap 'kill "$pid" 2>/dev/null || true; cat /tmp/census-xorg.log' EXIT
        for delay in {1..30}; do
            if xdpyinfo -display :99 >/tmp/census-xdpyinfo 2>&1; then break; fi
            kill -0 "$pid"
            sleep 0.2
        done
        xdpyinfo -display :99 > /tmp/census-xdpyinfo
        sed -n '1,18p' /tmp/census-xdpyinfo
        grep -F 'dummy_drv.so' /tmp/census-xorg.log
        DISPLAY=:99 xrandr --current
        ;;
    pci)
        /usr/bin/python3 -I - <<'PY'
import ctypes
pci = ctypes.CDLL("libpciaccess.so.0")
status = pci.pci_system_init()
print("pci_system_init", status)
if status == 0:
    pci.pci_system_cleanup()
assert status == 0
PY
        ;;
    pyyaml) /usr/bin/python3 -I -c 'import yaml; from yaml import _yaml; assert yaml.load("key: ok", Loader=yaml.CSafeLoader) == {"key":"ok"}; print(_yaml.__file__)' ;;
    cffi) /usr/bin/python3 -I -c 'import cffi, _cffi_backend; assert cffi.FFI().sizeof("int") > 0; print(_cffi_backend.__file__)' ;;
    psutil) /usr/bin/python3 -I -c 'import psutil; print(psutil.Process().memory_info()); assert psutil.cpu_count() > 0' ;;
    pillow) /usr/bin/python3 -I -c 'from PIL import Image, features; import io; b=io.BytesIO(); Image.new("RGB",(8,8)).save(b,"JPEG"); b.seek(0); Image.open(b).load(); features.pilinfo()' ;;
    lxml) /usr/bin/python3 -I -c 'from lxml import etree; print(etree.LIBXML_VERSION); assert etree.fromstring(b"<a/>").tag == "a"' ;;
    perl-xml) perl -MXML::LibXML -e 'print XML::LibXML->load_xml(string => "<a/>")->documentElement->nodeName, "\n"' ;;
    perl-dbi) perl -MDBI -e 'print join(" ", DBI->available_drivers), "\n"' ;;
    perl-sqlite) perl -MDBI -e 'my $dbh=DBI->connect("dbi:SQLite:dbname=:memory:"); print $dbh->selectrow_array("SELECT sqlite_version()"), "\n"' ;;
    perl-ssl) perl -MNet::SSLeay -e 'print Net::SSLeay::SSLeay_version(0), "\n"' ;;
    perl-html) perl -MHTML::Parser -e 'my $p=HTML::Parser->new(); $p->parse("<p>sample</p>"); $p->eof()' ;;
    nokogiri) ruby -rnokogiri -e 'abort unless Nokogiri::XML("<a/>").root.name == "a"; p Nokogiri::VERSION_INFO' ;;
    ruby-ffi) ruby -rffi -e 'p FFI.type_size(:int); abort unless FFI.type_size(:int) > 0' ;;
    ruby-sqlite) ruby -rsqlite3 -e 'p SQLite3::Database.new(":memory:").execute("SELECT sqlite_version()")' ;;
    zsh) zsh -f -c 'zmodload zsh/net/tcp zsh/zftp zsh/stat zsh/terminfo; zmodload' ;;
    sqlite)
        mapfile -t modules < <(shipped '/(libsqlite3-mod-|libsqlite3-ext-|sqlite/|sqlite3/|sqlite3-mod-)[^/]+\.so$')
        test "${#modules[@]}" -gt 0
        for module in "${modules[@]}"; do sqlite3 :memory: ".load $module"; done
        sqlite3 :memory: 'select sqlite_version()'
        ;;
    dlopen)
        mapfile -t libs < <(shipped '/lib[^/]+\.so\.[0-9.]+$')
        test "${#libs[@]}" -gt 0
        /output/dlopen "${libs[@]}"
        ;;
    *) exit 2 ;;
esac
