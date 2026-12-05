#!/bin/sh
# 本機預覽的素材：larch-preview 不跟出 vn/ 資料夾外的 symlink，所以 vn/local/ 用硬連結（不佔空間）。art/web、art/ui/web、audio/out 改過就重跑。
cd "$(dirname "$0")/.." && rm -rf vn/local && mkdir -p vn/local/cg vn/local/audio vn/local/ui && ln -f art/web/*.webp vn/local/cg/ && ln -f audio/out/*.mp3 vn/local/audio/ && ln -f art/ui/web/*.webp vn/local/ui/
