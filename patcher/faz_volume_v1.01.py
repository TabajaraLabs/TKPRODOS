#!/usr/bin/env python3
"""Cria um volume ProDOS de ate 32 MB (65535 blocos) com o conteudo de um disco de 140 KB.
Uso: faz_volume_v1.01.py ORIGEM.po DESTINO.hdv [NOME] [BLOCOS]     (origem -> destino)"""
import struct, sys
src = open(sys.argv[1], 'rb').read(); nome = (sys.argv[3] if len(sys.argv) > 3 else 'TKHD').upper().encode(); N = int(sys.argv[4]) if len(sys.argv) > 4 else 65535
assert len(src) % 512 == 0 and len(src) // 512 < N <= 65535 and 1 <= len(nome) <= 15
velho = len(src) // 512; mapa = struct.unpack_from('<H', src, 0x427)[0]; nb = (N + 4095) // 4096
v = bytearray(N * 512); v[:len(src)] = src
bits = bytearray(nb * 512)
for b in range(N): bits[b >> 3] |= 0x80 >> (b & 7)                       # tudo livre...
for b in range(velho):                                                    # ... menos o que o disco ja usava
    if not src[mapa * 512 + (b >> 3)] & (0x80 >> (b & 7)): bits[b >> 3] &= ~(0x80 >> (b & 7)) & 255
bits[mapa >> 3] |= 0x80 >> (mapa & 7); v[mapa * 512:mapa * 512 + 512] = bytes(512)      # o mapa antigo fica livre
for b in range(velho, velho + nb): bits[b >> 3] &= ~(0x80 >> (b & 7)) & 255              # o mapa novo vem logo depois
v[velho * 512:(velho + nb) * 512] = bits
struct.pack_into('<HH', v, 0x427, velho, N); v[0x404] = 0xF0 | len(nome); v[0x405:0x414] = nome.ljust(15, b'\0')
open(sys.argv[2], 'wb').write(v); print('ok', sys.argv[2], N, 'blocos, mapa no bloco', velho)
