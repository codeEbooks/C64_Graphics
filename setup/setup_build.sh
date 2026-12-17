#!/bin/bash
# setup_build.sh -- the machine that builds C64 VIC-II Graphics.
#
# Ubuntu 24.04 (or WSL on Windows). The lab of C64 SID Audio, without what
# was there for sound:
#   * ACME 0.97 "Zem", the assembler of the series;
#   * VICE 3.10, built from its source with the headless user interface, so
#     that x64sc runs with no window -- with SID's one patch, because 3.10
#     crashes at start-up when its standard output is not a terminal
#     (log.c hands NULL to strlen; see vice-3.10-log.patch);
#   * RECOIL 7.0.1's recoil2png, the independent reader of appendix G;
#   * LibreOffice and the fonts, with the aliases Garamond -> EB Garamond 12
#     and Consolas -> DejaVu Sans Mono, without which every page count moves.
# VICE's source carries the C64 ROMs; they are used, never copied into the
# repository.
#
#   sudo bash setup_build.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
HERE=$(cd "$(dirname "$0")" && pwd)

apt-get update -q
apt-get install -y -q \
  acme \
  build-essential pkg-config flex bison xa65 dos2unix texinfo \
  libpng-dev zlib1g-dev \
  libreoffice-writer poppler-utils qpdf imagemagick \
  fonts-ebgaramond fonts-dejavu-core \
  python3-pip curl
pip install --break-system-packages -q python-docx pillow numpy pymupdf pikepdf img2pdf

acme --version | grep -q '0.97' || { echo "ACME is not 0.97"; exit 1; }

VICE=/opt/vice-3.10
SRC=/opt/src
if ! "$VICE/bin/x64sc" -version 2>/dev/null | grep -q 'VICE 3.10'; then
  mkdir -p "$SRC"
  rm -rf "$SRC/vice-3.10"
  curl -sSL -o "$SRC/vice-3.10.tar.gz" \
    https://downloads.sourceforge.net/project/vice-emu/releases/vice-3.10.tar.gz
  echo "8e5bac18cbcb9f192380ad3ef881f8790f5b75c41d7b3da65d831985d864d6d1  $SRC/vice-3.10.tar.gz" \
    | sha256sum -c -
  tar xzf "$SRC/vice-3.10.tar.gz" -C "$SRC"
  (cd "$SRC" && patch -p0 < "$HERE/vice-3.10-log.patch")
  (cd "$SRC/vice-3.10" && ./configure --prefix="$VICE" --enable-headlessui \
      --without-pulse --without-alsa --without-oss --without-portaudio \
      --without-libcurl --disable-pdf-docs --disable-html-docs \
      --disable-realdevice >/dev/null && make -j"$(nproc)" >/dev/null && make install >/dev/null)
fi
ln -sf "$VICE/bin/x64sc" /usr/local/bin/x64sc
ln -sf "$VICE/bin/petcat" /usr/local/bin/petcat
ln -sf "$VICE/bin/c1541" /usr/local/bin/c1541

# RECOIL 7.0.1 (Piotr Fusik, MIT licence), a viewer of the picture formats of
# old computers that shares no code with the book: appendix G hands it every
# picture file the book writes. Only its command-line tool is built,
# recoil2png, with the command of RECOIL's own Makefile.
RECOIL=/opt/recoil-7.0.1
if ! "$RECOIL/bin/recoil2png" --version 2>/dev/null | grep -q '7.0.1'; then
  mkdir -p "$SRC" "$RECOIL/bin"
  rm -rf "$SRC/recoil-7.0.1"
  curl -sSL -o "$SRC/recoil-7.0.1.tar.gz" \
    https://downloads.sourceforge.net/project/recoil/recoil/7.0.1/recoil-7.0.1.tar.gz
  echo "ad2a27e8490a1a1f0eddfe390d297f252291c862b79d4677a10324570311815f  $SRC/recoil-7.0.1.tar.gz" \
    | sha256sum -c -
  tar xzf "$SRC/recoil-7.0.1.tar.gz" -C "$SRC"
  (cd "$SRC/recoil-7.0.1" && cc -O2 -Wall recoil2png.c pngsave.c recoil-stdio.c recoil.c \
      -lpng -lz -o "$RECOIL/bin/recoil2png")
fi
ln -sf "$RECOIL/bin/recoil2png" /usr/local/bin/recoil2png

cat > /etc/fonts/local.conf <<'XML'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <alias binding="same">
    <family>Garamond</family>
    <prefer><family>EB Garamond 12</family><family>EB Garamond</family></prefer>
  </alias>
  <alias binding="same">
    <family>Consolas</family>
    <prefer><family>DejaVu Sans Mono</family></prefer>
  </alias>
</fontconfig>
XML
fc-cache -f >/dev/null

echo "acme:   $(acme --version | head -1)"
echo "x64sc:  $(x64sc -version 2>&1 | head -1)"
echo "recoil: $(recoil2png --version | head -1)"
echo "Garamond -> $(fc-match Garamond)"
echo "Consolas -> $(fc-match Consolas)"
