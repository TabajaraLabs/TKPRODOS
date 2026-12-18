#!/usr/bin/env python3
"""Converte imagem .po (ordem de setores ProDOS) em .dsk (ordem de setores DOS 3.3) e vice-versa.
Uso: po2dsk.py ORIGEM DESTINO   (a conversao e escolhida pela extensao de ORIGEM: .po -> .dsk, .dsk -> .po)"""
import sys
PRODOS_PHYS = [0,2,4,6,8,10,12,14,1,3,5,7,9,11,13,15]   # setor logico ProDOS -> setor fisico
DOS_PHYS    = [0,13,11,9,7,5,3,1,14,12,10,8,6,4,2,15]   # setor logico DOS 3.3 -> setor fisico
def convert(data, src_phys, dst_phys):
    assert len(data) == 143360, "imagem deve ter 143360 bytes (35 trilhas x 16 setores x 256)"
    out = bytearray(len(data))
    for t in range(35):
        for j, ph in enumerate(dst_phys):              # j = setor logico no destino
            i = src_phys.index(ph)                     # setor logico na origem com o mesmo setor fisico
            out[(t*16+j)*256:(t*16+j+1)*256] = data[(t*16+i)*256:(t*16+i+1)*256]
    return bytes(out)
if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    d = open(sys.argv[1], 'rb').read()
    if sys.argv[1].lower().endswith('.po'): r = convert(d, PRODOS_PHYS, DOS_PHYS)
    else: r = convert(d, DOS_PHYS, PRODOS_PHYS)
    open(sys.argv[2], 'wb').write(r); print("ok", sys.argv[1], "->", sys.argv[2])
