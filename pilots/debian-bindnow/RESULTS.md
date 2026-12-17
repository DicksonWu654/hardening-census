# Debian sid amd64 default bindnow trial

**56 of 58 selected source packages have successful paired builds.**

| Trial total | Result |
| --- | ---: |
| Successful stock / bindnow builds | 57 / 56 |
| All ELF members scanned, stock / bindnow | 2454 / 2301 |
| Eligible ELF members with full RELRO across scanned arms, stock / bindnow | 799 / 1141 |
| Eligible ELF members with partial RELRO, stock / bindnow | 420 / 2 |
| Eligible ELF members without GNU_RELRO, stock / bindnow | 0 / 0 |
| Matched eligible paths moving from partial to full RELRO | 418 |
| Matched eligible paths remaining partial | 2 |
| Pairs with rebuilt versions and ELF hashes verified before and after tests | 56 |
| Pairs with verified installs and passing autopkgtests on both sides | 24 |
| Of those, pairs with superficial passes only | 3 |
| Pairs passing the additional runtime probe on both sides | 56 |
| Autopkgtest cases passed, stock / bindnow | 79 / 79 |
| Autopkgtest cases skipped, stock / bindnow | 10 / 10 |
| Autopkgtest cases failed, stock / bindnow | 2 / 2 |
| Libraries with completed paired timings | 14 |

Matching ELF members share the binary package name and installed path. The eligible counts cover dynamically linked executables and shared objects. The complete inventory includes static and debug ELF members, installer packages, and parse errors. [Machine-readable results](results.json) · [Method](METHOD.md)

## Per-package results

Paired columns list stock / bindnow. Installed integrity covers ELF hashes and local versions before and after testing. None indicates a source declares no autopkgtests. Pending indicates the stage has no recorded verdict.

| Source | Sid version | Builds | Full/eligible stock | Full/eligible bindnow | Partial to full | Autopkgtests | Runtime probe | Installed integrity |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| [libxss](logs/libxss/) | 1:1.2.3-1 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [libxxf86vm](logs/libxxf86vm/) | 1:1.1.4-2 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [libpciaccess](logs/libpciaccess/) | 0.19-2 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [pyyaml](logs/pyyaml/) | 6.0.3-1 | pass / pass | 2/2 | 2/2 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [p11-kit](logs/p11-kit/) | 0.26.6-2 | pass / pass | 7/7 | 7/7 | 0 | none / none | pass / pass | pass / pass |
| [pam](logs/pam/) | 1.7.0-8 | pass / pass | 53/53 | 53/53 | 0 | 2 pass / 2 pass | pass / pass | pass / pass |
| [gstreamer1.0](logs/gstreamer1.0/) | 1.28.10-1 | pass / pass | 1/16 | 16/16 | 15 | none / none | pass / pass | pass / pass |
| [gst-plugins-base1.0](logs/gst-plugins-base1.0/) | 1.28.10-1 | pass / pass | 49/49 | 49/49 | 0 | none / none | pass / pass | pass / pass |
| [gst-plugins-good1.0](logs/gst-plugins-good1.0/) | 1.28.10-1 | pass / fail 2 | 76/76 | - | - | none / pending | pass / pending | pass / pending |
| [gdk-pixbuf](logs/gdk-pixbuf/) | 2.44.8+dfsg-1 | pass / pass | 24/24 | 24/24 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [cyrus-sasl2](logs/cyrus-sasl2/) | 2.1.28+dfsg1-13 | pass / pass | 25/25 | 25/25 | 0 | 2 pass, 3 skip / 2 pass, 3 skip | pass / pass | pass / pass |
| [opensc](logs/opensc/) | 0.27.1-4 | pass / pass | 0/28 | 28/28 | 28 | none / none | pass / pass | pass / pass |
| [nss](logs/nss/) | 2:3.134-1 | pass / pass | 37/37 | 37/37 | 0 | none / none | pass / pass | pass / pass |
| [glib2.0](logs/glib2.0/) | 2.90.2-1 | pass / pass | 380/380 | 380/380 | 0 | 1 fail, 19 pass, 1 skip / 1 fail, 19 pass, 1 skip | pass / pass | pass / pass |
| [glib-networking](logs/glib-networking/) | 2.90.0-2 | pass / pass | 10/10 | 10/10 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [imagemagick](logs/imagemagick/) | 8:7.1.2.36+dfsg1-2 | pass / pass | 0/286 | 286/286 | 286 | 13 pass / 13 pass | pass / pass | pass / pass |
| [xorg-server](logs/xorg-server/) | 2:21.1.26-1 | pass / pass | 0/25 | 25/25 | 25 | 1 pass / 1 pass | pass / pass | pass / pass |
| [xserver-xorg-video-dummy](logs/xserver-xorg-video-dummy/) | 1:0.4.0-1.1 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [libx11](logs/libx11/) | 2:1.8.14-1 | pass / pass | 0/3 | 3/3 | 3 | none / none | pass / pass | pass / pass |
| [libxext](logs/libxext/) | 2:1.3.4-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxrender](logs/libxrender/) | 1:0.9.13-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxrandr](logs/libxrandr/) | 2:1.5.4-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxfixes](logs/libxfixes/) | 1:6.0.0-2 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxi](logs/libxi/) | 2:1.8.4-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxinerama](logs/libxinerama/) | 2:1.1.4-3 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxcursor](logs/libxcursor/) | 1:1.2.3-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [libxdamage](logs/libxdamage/) | 1:1.1.7-1 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [libxcomposite](logs/libxcomposite/) | 1:0.4.6-1 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [libxkbcommon](logs/libxkbcommon/) | 1.13.1-1 | pass / pass | 0/16 | 16/16 | 16 | 3 pass / 3 pass | pass / pass | pass / pass |
| [libxpm](logs/libxpm/) | 1:3.5.20-1 | pass / pass | 0/3 | 3/3 | 3 | none / none | pass / pass | pass / pass |
| [xcb-util-wm](logs/xcb-util-wm/) | 0.4.2-1 | pass / pass | 0/2 | 2/2 | 2 | none / none | pass / pass | pass / pass |
| [nss-mdns](logs/nss-mdns/) | 0.15.1-6 | pass / pass | 6/6 | 6/6 | 0 | 6 skip / 6 skip | pass / pass | pass / pass |
| [nss-wrapper](logs/nss-wrapper/) | 1.1.16-5 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [pam-p11](logs/pam-p11/) | 0.6.1-3 | pass / pass | 0/1 | 1/1 | 1 | none / none | pass / pass | pass / pass |
| [pam-ssh-agent-auth](logs/pam-ssh-agent-auth/) | 0.10.3-11 | pass / pass | 1/1 | 1/1 | 0 | none / none | pass / pass | pass / pass |
| [libpam-krb5](logs/libpam-krb5/) | 4.11-2 | pass / pass | 2/2 | 2/2 | 0 | none / none | pass / pass | pass / pass |
| [softhsm2](logs/softhsm2/) | 2.6.1-3.1 | pass / pass | 5/5 | 5/5 | 0 | none / none | pass / pass | pass / pass |
| [libp11](logs/libp11/) | 0.4.21-2 | pass / pass | 0/2 | 2/2 | 2 | 2 pass / 2 pass | pass / pass | pass / pass |
| [gst-plugins-ugly1.0](logs/gst-plugins-ugly1.0/) | 1.28.10-1 | pass / pass | 10/10 | 10/10 | 0 | none / none | pass / pass | pass / pass |
| [gst-libav1.0](logs/gst-libav1.0/) | 1.28.10-1 | pass / pass | 1/1 | 1/1 | 0 | none / none | pass / pass | pass / pass |
| [python-cffi](logs/python-cffi/) | 2.1.1-2 | pass / pass | 0/2 | 2/2 | 2 | 1 fail / 1 fail | pass / pass | pass / pass |
| [python-psutil](logs/python-psutil/) | 7.2.2-3 | pass / pass | 1/1 | 1/1 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [pillow](logs/pillow/) | 13.0.0-1 | fail 2 / fail 2 | - | - | - | pending / pending | pending / pending | pending / pending |
| [lxml](logs/lxml/) | 6.1.3-1.1 | pass / pass | 0/14 | 14/14 | 14 | none / none | pass / pass | pass / pass |
| [libxml-libxml-perl](logs/libxml-libxml-perl/) | 2.0207+dfsg+really+2.0134-9 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [libdbi-perl](logs/libdbi-perl/) | 1.656-1 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [libdbd-sqlite3-perl](logs/libdbd-sqlite3-perl/) | 1.78-1 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [libnet-ssleay-perl](logs/libnet-ssleay-perl/) | 1.96-2 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [libhtml-parser-perl](logs/libhtml-parser-perl/) | 3.87-1 | pass / pass | 1/1 | 1/1 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [ruby-nokogiri](logs/ruby-nokogiri/) | 1.19.7+dfsg-1 | pass / pass | 1/1 | 1/1 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [ruby-ffi](logs/ruby-ffi/) | 1.17.4+dfsg-1 | pass / pass | 1/1 | 1/1 | 0 | 2 pass / 2 pass | pass / pass | pass / pass |
| [ruby-sqlite3](logs/ruby-sqlite3/) | 2.10.2-2 | pass / pass | 1/1 | 1/1 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [zsh](logs/zsh/) | 5.9.2-2 | pass / pass | 39/39 | 39/39 | 0 | 3 pass / 3 pass | pass / pass | pass / pass |
| [icu](logs/icu/) | 78.3-2 | pass / pass | 23/23 | 23/23 | 0 | 2 pass / 2 pass | pass / pass | pass / pass |
| [harfbuzz](logs/harfbuzz/) | 14.4.0+ds-1 | pass / pass | 16/16 | 16/16 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [libxml2](logs/libxml2/) | 2.15.4+dfsg-1 | pass / pass | 5/5 | 5/5 | 0 | 2 pass / 2 pass | pass / pass | pass / pass |
| [libarchive](logs/libarchive/) | 3.8.11-1 | pass / pass | 5/5 | 5/5 | 0 | 1 pass / 1 pass | pass / pass | pass / pass |
| [sqlite3](logs/sqlite3/) | 3.55.0-1 | pass / pass | 12/14 | 12/14 | 0 | none / none | pass / pass | pass / pass |

## Warm-cache timing

All times are in milliseconds. Each delta is the median of the bindnow minus stock differences within pairs.

| Source | DSO | Pairs | Dlopen stock / bindnow | Dlopen delta | Startup stock / bindnow | Startup delta |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gstreamer1.0 | [libgstreamer-1.0.so.0.2810.0](logs/gstreamer1.0/timing.json) | 31 | 0.569 / 0.620 | +0.058 | 1.152 / 1.345 | +0.055 |
| gstreamer1.0 | [libgstbase-1.0.so.0.2810.0](logs/gstreamer1.0/timing.json) | 31 | 0.609 / 0.708 | +0.100 | 1.170 / 1.262 | +0.099 |
| gst-plugins-base1.0 | [libgstvideo-1.0.so.0.2810.0](logs/gst-plugins-base1.0/timing.json) | 31 | 0.909 / 0.911 | -0.000 | 1.517 / 1.518 | +0.003 |
| gdk-pixbuf | [libgdk_pixbuf-2.0.so.0.4400.8](logs/gdk-pixbuf/timing.json) | 31 | 1.870 / 1.820 | -0.024 | 2.565 / 2.651 | +0.044 |
| nss | [libnss3.so](logs/nss/timing.json) | 31 | 0.392 / 0.396 | -0.000 | 0.915 / 0.910 | -0.005 |
| glib2.0 | [libgio-2.0.so.0.9000.2](logs/glib2.0/timing.json) | 31 | 1.099 / 1.087 | -0.005 | 1.735 / 1.749 | -0.025 |
| glib2.0 | [libglib-2.0.so.0.9000.2](logs/glib2.0/timing.json) | 31 | 0.259 / 0.262 | +0.004 | 0.777 / 0.783 | +0.002 |
| imagemagick | [libMagickCore-7.Q16.so.10.0.3](logs/imagemagick/timing.json) | 31 | 1.794 / 1.887 | +0.159 | 2.462 / 2.679 | +0.120 |
| libx11 | [libX11.so.6.4.0](logs/libx11/timing.json) | 31 | 0.225 / 0.280 | +0.050 | 0.737 / 0.782 | +0.051 |
| icu | [libicui18n.so.78.3](logs/icu/timing.json) | 31 | 0.897 / 0.880 | +0.011 | 1.542 / 1.591 | +0.038 |
| icu | [libicuuc.so.78.3](logs/icu/timing.json) | 31 | 0.638 / 0.662 | +0.013 | 1.320 / 1.350 | +0.000 |
| harfbuzz | [libharfbuzz.so.0.61440.0](logs/harfbuzz/timing.json) | 31 | 0.673 / 0.669 | -0.003 | 1.245 / 1.238 | -0.000 |
| libxml2 | [libxml2.so.16.1.4](logs/libxml2/timing.json) | 31 | 0.307 / 0.310 | +0.002 | 0.892 / 0.892 | -0.004 |
| libarchive | [libarchive.so.13.8.11](logs/libarchive/timing.json) | 31 | 0.708 / 0.712 | -0.003 | 1.240 / 1.231 | -0.007 |

## GStreamer good installed probe

The supplemental packages used the same default comparison with build-time testing disabled in both arms. The installed probes returned pass / pass and package integrity returned pass / pass. The primary build table retains the ordinary build suite verdicts. [Supplemental evidence](logs/supplemental-gst-runtime/gst-plugins-good1.0/)


## Differential observations

[Diagnosis and reruns](DIFFERENTIALS.md)

- gst-plugins-good1.0 produced a different outcome for build. [Raw evidence](logs/gst-plugins-good1.0/)
