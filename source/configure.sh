#!/bin/bash
# usage: configure.sh SRC BUILD
mkdir -p "$2"; cd "$2"
PKG_CONFIG_LIBDIR=/home/claude/xbuild/pc PKG_CONFIG_PATH= cmake "$1" -G Ninja -Wno-dev -DCMAKE_TOOLCHAIN_FILE=/home/claude/xbuild/toolchain.cmake -DCMAKE_BUILD_TYPE=Release -DGLES=ON \
 -DFREETYPE_INCLUDE_DIRS="/home/claude/xbuild/inc/freetype2" -DFREETYPE_INCLUDE_DIR_ft2build=/home/claude/xbuild/inc/freetype2 -DFREETYPE_INCLUDE_DIR_freetype2=/home/claude/xbuild/inc/freetype2 -DFREETYPE_LIBRARY=/home/claude/xbuild/stubs/libfreetype.so \
 -DFreeImage_INCLUDE_DIR=/home/claude/xbuild/inc -DFreeImage_LIBRARY=/home/claude/xbuild/stubs/libfreeimage.so \
 -DSDL2_INCLUDE_DIR=/home/claude/xbuild/inc/SDL2 -DSDL2_LIBRARY=/home/claude/xbuild/stubs/libSDL2-2.0.so -DSDLMIXER_INCLUDE_DIR=/home/claude/xbuild/inc/SDL2 -DSDLMIXER_LIBRARY=/home/claude/xbuild/stubs/libSDL2_mixer-2.0.so \
 -DCURL_INCLUDE_DIR=/home/claude/xbuild/inc -DCURL_LIBRARY=/home/claude/xbuild/stubs/libcurl.so -DRAPIDJSON_INCLUDE_DIRS=/home/claude/xbuild/inc -DRAPIDJSON_INCLUDE_DIR=/home/claude/xbuild/inc \
 -DALSA_INCLUDE_DIR=/home/claude/xbuild/inc -DALSA_LIBRARY=/home/claude/xbuild/stubs/libasound.so -DOPENGLES_INCLUDE_DIR=/home/claude/xbuild/inc -DOPENGLES_gl_LIBRARY=/home/claude/xbuild/stubs/libGLESv1_CM.so -DOPENGLES_LIBRARIES=/home/claude/xbuild/stubs/libGLESv1_CM.so
