#!/usr/bin/env python3
"""Remendos binarios no arquivo PRODOS de uma imagem .po do ProDOS 8 para rodar no TK2000.
Uso: patch_prodos_v1.22.py ORIGEM.po DESTINO.po   (origem -> destino; o original nunca e alterado)
Cada remendo: (endereco de carga, bytes esperados, bytes novos). O PRODOS carrega em $2000."""
import struct, sys, shutil

PATCHES = [
    # (addr, esperado, novo, descricao)
    (0x2631, bytes([0x20, 0x58, 0xFC]), bytes([0xEA, 0xEA, 0xEA]), "JSR $FC58 (HOME) -> NOP: no TK2000 o texto e desenhado na pagina grafica $2000, e o HOME apagaria o proprio carregador"),
]

# Chave do language card do Apple II+ -> chave ROM/RAM do TK2000 ($C05A ROM+I/O, $C05B RAM).
# Varre o arquivo todo (carregador e kernel relocado) atras de LDA/STA/BIT absolutos em $C082/$C083/$C08B.
LC_MAP = {0x82: 0x5A, 0x83: 0x5B, 0x8B: 0x5B}
def scan_patches(data):
    out = []
    for i in range(len(data) - 2):
        if data[i] in (0xAD, 0x8D, 0x2C) and data[i+2] == 0xC0 and data[i+1] in LC_MAP and i + 0x2000 not in SKIP:
            r = data[i+1]
            out.append((0x2000 + i + 1, bytes([r, 0xC0]), bytes([LC_MAP[r], 0xC0]),
                        "$C0%02X -> $C0%02X (language card -> chave ROM/RAM)" % (r, LC_MAP[r])))
        if data[i:i+3] == bytes([0x20, 0x2F, 0xFB]):
            out.append((0x2000 + i + 1, bytes([0x2F, 0xFB]), bytes([0x39, 0xFB]), "JSR $FB2F (INIT) -> JSR $FB39 (SETTXT)"))
    return out
SKIP = set()
# Imagem do QUIT (768 bytes): no language card ficava no banco 2 de $D000 ($D100-$D3FF); na RAM plana do TK2000
# ela vai para $C400-$C6FF (RAM livre em modo $C05B), e a rotina de QUIT copia dali para $1000.
QUIT_PATCHES = [
    (0x2337, bytes([0xD1]), bytes([0xC4]), "tabela de carga 1: destino da imagem do QUIT $D100 -> $C400"),
    (0x2346, bytes([0xD1]), bytes([0xC4]), "tabela de carga 2: destino da imagem do QUIT $D100 -> $C400"),
    (0x4EAB, bytes([0xD1]), bytes([0xC4]), "copiador do QUIT: origem $D100 -> $C400"),
]
PATCHES += QUIT_PATCHES

# --- Preservacao da pagina zero do TK2000 em torno das chamadas MLI --------------------------------------------
# O MLI do ProDOS usa a pagina zero $40-$4F como area de trabalho e NAO a restaura. No TK2000 os bytes $46-$49 guardam
# o estado do video de texto ($48 = pagina alta do ecra), entao o primeiro MLI estraga o ecra (e a rotina de rolagem
# da ROM chega a escrever na pilha). Duas rotinas novas (carregadas em $DA00, area livre do kernel) guardam $46-$49
# na entrada do MLI e os repoem na saida, preservando A, X, Y e P.
# ATENCAO: $DA00-$DBFF e o buffer do bitmap de volume do ProDOS (usado por CREATE/escrita) -- a v1.16-v1.19 colocavam as rotinas
# ali e a primeira gravacao as destruia. Agora ficam em $D900-$D95F (zerado no carregamento e sem uso pelo kernel), com as
# variaveis em $D940-$D944. O bloco de origem ($100 bytes) fica na cauda zerada do arquivo (offset $40E8) e traz tambem a copia
# dos 128 bytes originais do segmento $D980 (antes em $5D00).
_STUB_ENTRY = bytes([0x8D,0x44,0xD9, 0xA5,0x46, 0x8D,0x40,0xD9, 0xA5,0x47, 0x8D,0x41,0xD9, 0xA5,0x48, 0x8D,0x42,0xD9, 0xA5,0x49, 0x8D,0x43,0xD9,
                     0xAD,0x44,0xD9, 0x4C,0x00,0xDE])
_STUB_EXIT  = bytes([0x08, 0x48,
                     0xAD,0x40,0xD9, 0x85,0x46, 0xAD,0x41,0xD9, 0x85,0x47, 0xAD,0x42,0xD9, 0x85,0x48, 0xAD,0x43,0xD9, 0x85,0x49,
                     0x68, 0x28, 0x4C,0xA0,0xBF])
_STUBS = _STUB_ENTRY + bytes(0x20 - len(_STUB_ENTRY)) + _STUB_EXIT
_ORIG_D980 = bytes(0x80)   # preenchido em main() com os 128 bytes do segmento $D980 lidos da SUA imagem (nao distribuimos codigo da Apple)
PATCHES += [
    (0x219F, bytes([0x8D,0x00,0xD0]), bytes([0xEA,0xEA,0xEA]), "init: STA $D000 (marca $EE do banco 2 do language card) -> NOP: na RAM plana do TK2000 isso estragava o primeiro byte (CLD) do driver do Disk II em $D000"),
    (0x2000 + 0x4168, bytes(0x80), _ORIG_D980, "copia dos 128 bytes originais do segmento $D980 para a nova origem ($60E8+$80)"),
    (0x2000 + 0x40E8, bytes(len(_STUBS)), _STUBS, "rotinas de guarda/reposicao de $46-$49 do TK2000 (carregadas em $D900/$D920)"),
    (0x2000 + 0x366 + 1, bytes([0x80, 0xD9, 0x80, 0x00, 0x00, 0x5D]), bytes([0x00, 0xD9, 0x00, 0x01, 0xE8, 0x60]), "tabela de carga: segmento $D980/$80 bytes (origem $5D00) passa a $D900/$100 bytes (origem $60E8)"),
    (0x2ECD + 1, bytes([0x00, 0xDE]), bytes([0x00, 0xD9]), "pagina global: JMP $DE00 -> JMP $D900 (entrada do MLI via rotina de guarda)"),
    (0x2000 + 0x10A0 + 1, bytes([0xA0, 0xBF]), bytes([0x20, 0xD9]), "saida do MLI: JMP $BFA0 -> JMP $D920 (rotina de reposicao)"),
]

FILE_PATCHES = [
    (b'QUIT.SYSTEM', 0x0D, bytes([0x2F, 0xFB]), bytes([0x39, 0xFB]), "JSR $FB2F (INIT) -> JSR $FB39 (SETTXT)"),
    (b'QUIT.SYSTEM', 0x0F, bytes([0x20, 0x58, 0xFC]), bytes([0xEA, 0xEA, 0xEA]), "JSR $FC58 (HOME) -> NOP (apagaria a pagina $2000 onde ele proprio esta)"),
]


# BASIC.SYSTEM: chamadas ao Applesoft do Apple II+ (ROM $D000-$F7FF) -> enderecos equivalentes na ROM do TK2000.
# Tabela gerada alinhando as duas ROMs (instrucoes com operandos mascarados); (deslocamento do JSR/JMP, antigo, novo).
BS_CALLS = [(1354, 54335, 50990), (1365, 55397, 52106), (1377, 62067, 58842), (2294, 55328, 52026), (2359, 55328, 52026), (2381, 60708, 57406), (5568, 54885, 51580), (5596, 54885, 51580), (5610, 55250, 51948), (5613, 62067, 58842), (5641, 54885, 51580), (5651, 54335, 50990), (5825, 54810, 51505)]
for _off, _old, _new in BS_CALLS:
    FILE_PATCHES.append((b'BASIC.SYSTEM', _off + 1, bytes([_old & 255, _old >> 8]), bytes([_new & 255, _new >> 8]),
                         "JSR/JMP $%04X (Applesoft Apple II+) -> $%04X (Applesoft TK2000)" % (_old, _new)))
# verificacao de presenca do Applesoft no carregador e partida a frio: $E000 -> $C2D0
FILE_PATCHES += [
    (b'BASIC.SYSTEM', 0x97, bytes([0x00, 0xE0]), bytes([0xD0, 0xC2]), "LDA $E000 (Applesoft presente?) -> LDA $C2D0"),
    (b'BASIC.SYSTEM', 0xD5, bytes([0xDD]), bytes([0xBE]), "armadilha de 1a saida: CMP #']' (prompt do Applesoft) -> CMP #'>' (prompt do TK2000)"),
    (b'BASIC.SYSTEM', 0xAF, bytes([0x00, 0xE0]), bytes([0xD0, 0xC2]), "JMP $E000 (partida a frio) -> JMP $C2D0"),
]

# O prompt do Applesoft e ']' ($DD) no Apple II+ e '>' ($BE) no TK2000; o BASIC.SYSTEM so aceita comandos DOS quando $33 = prompt.
for _o in (0x58E, 0x622, 0x775, 0x859, 0x889):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o, bytes([0xDD]), bytes([0xBE]), "CMP #']' (prompt) -> CMP #'>'"))
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x611, bytes([0xDD]), bytes([0xBE]), "LDA #']' (prompt) -> LDA #'>'"))

# RDKEY do Apple II+ tem um ponto de entrada interno em $FD10 (depois de LDY $24 / LDA ($28),Y); na ROM do TK2000 $FD0C ja e JMP ($38).
for _o in (0x4C6, 0x59B):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o, bytes([0x10]), bytes([0x0C]), "JSR $FD10 (meio do RDKEY do Apple II+) -> JSR $FD0C (RDKEY do TK2000)"))

# Os testes de "prompt Integer BASIC" ($BE) passam a testar $DD (que nunca ocorre no TK2000): o '>' do TK2000 e o Applesoft.
for _o in (0x5A0, 0x5BC, 0x641, 0x69E, 0x6B7, 0x745):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o+1, bytes([0xBE]), bytes([0xDD]), "CMP #'>' (Integer) -> CMP #']' (nunca)"))

# Tabelas de vetores de E/S (slot 0) do BASIC.SYSTEM trazem o KEYIN do Apple II+ ($FD1B); o KSW padrao do TK2000 e $FD0F (SETKBD da ROM).
for _o in (0x2720, 0x2732):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o, bytes([0x1B]), bytes([0x0F]), "KSW padrao: $FD1B -> $FD0F"))

# O BASIC.SYSTEM restaura o KSW lendo $BE20/$BE21 (tabela que, no TK2000, chega com valor corrompido); forca o KSW padrao do TK2000 ($FD0F).
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x209, bytes([0xAD,0x20,0xBE,0x85,0x38,0xAD,0x21,0xBE,0x85,0x39]), bytes([0xA9,0x0F,0xEA,0x85,0x38,0xA9,0xFD,0xEA,0x85,0x39]), "KSW fixo $FD0F (em vez de ler $BE20/$BE21)"))

# CLREOL do Apple II+ e $FC9C; na ROM do TK2000 $FC9C cai no meio de outra rotina (desbalanceia a pilha). Cosmetico: vira NOP.
for _o in (0x10B4, 0x25BE):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o, bytes([0x20,0x9C,0xFC]), bytes([0xEA,0xEA,0xEA]), "JSR $FC9C (CLREOL Apple) -> NOP"))
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x25C1, bytes([0x4C,0x69,0xFF]), bytes([0x4C,0x61,0xFF]), "JMP $FF69 (MONZ Apple) -> JMP $FF61 (MONZ do TK2000)"))

# O carregador do BASIC.SYSTEM chama INIT ($FB2F) e HOME ($FC58) do Apple II+. No TK2000 o texto fica na pagina $2000 -- justamente onde esse
# carregador esta (HOME apagaria o proprio codigo) -- e $FB2F cai no meio de outra rotina. As duas chamadas viram NOP.
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x6C, bytes([0x20,0x2F,0xFB,0x20,0x58,0xFC]), bytes([0xEA]*6), "carregador: JSR INIT / JSR HOME -> NOP (a tela de texto do TK2000 ocupa $2000)"))

# A inicializacao (trap do primeiro '>') copia o banner para $0400 (variaveis do TK2000) e imprime 3 CR com rolagem, o que sobrescreve o proprio
# codigo em $2000-$3FFF (tela de texto). Forca o desvio que pula o banner.
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x198, bytes([0xAD,0x36,0x22]), bytes([0xA9,0x01,0xEA]), "inicializacao: pula o banner (LDA $2236 -> LDA #1)"))

# Nome oficial: ProDOS -> TKProdos na mensagem de erro (mesmo tamanho: 16 caracteres)
PATCHES.append((0x60A1, b'ProDOS Error = $', b'TKProdos Err = $', "mensagem de erro: TKProdos"))

def find_file(img, name):
    blk = lambda n: img[n*512:(n+1)*512]
    n = 2
    while n:
        b = blk(n)
        for i in range(13):
            e = b[4+i*39:4+(i+1)*39]
            nl = e[0] & 15
            if (e[0] >> 4) and e[1:1+nl] == name:
                key = struct.unpack('<H', e[17:19])[0]; st = e[0] >> 4
                eof = e[21] | e[22] << 8 | e[23] << 16
                if st == 1: return [key], eof
                if st == 2:
                    idx = blk(key)
                    return [idx[j] | idx[256+j] << 8 for j in range((eof+511)//512)], eof
                raise SystemExit("tipo de armazenamento nao suportado")
        n = struct.unpack('<H', b[2:4])[0]
    raise SystemExit("arquivo nao encontrado")

def swap_dir_entries(img, name_a, name_b):
    """Troca de lugar duas entradas do diretorio do volume (a ordem decide qual .SYSTEM o PRODOS executa primeiro)."""
    n = 2; found = {}
    while n:
        b = img[n*512:(n+1)*512]
        for i in range(13):
            e = bytes(b[4+i*39:4+(i+1)*39]); nl = e[0] & 15
            if (e[0] >> 4) and e[1:1+nl] in (name_a, name_b): found[e[1:1+nl]] = (n*512 + 4 + i*39, e)
        n = struct.unpack('<H', b[2:4])[0]
    (pa, ea), (pb, eb) = found[name_a], found[name_b]
    img[pa:pa+39], img[pb:pb+39] = eb, ea
    print("ok diretorio: %s e %s trocados de lugar (BASIC.SYSTEM passa a ser o primeiro .SYSTEM)" % (name_a.decode(), name_b.decode()))

# v1.22: limpar a tela no primeiro prompt.
# O texto do TK2000 vive na pagina grafica $2000-$3FFF, onde o PRODOS e o BASIC.SYSTEM foram carregados; sem HOME o
# codigo/dados do boot aparecem como "lixo" colorido. Mas o carregador ainda e usado DEPOIS da partida a frio do BASIC:
# o gancho de saida ($20D4) espera o primeiro '>' e instala o gancho de teclado ($2209), que injeta um RETURN na
# primeira leitura de tecla e se desliga. So depois desse RETURN o carregador esta morto e a tela pode ser apagada.
# Solucao: o bloco do banner (codigo morto desde a v1.18, $219D-$21C0) passa a copiar uma rotina de 14 bytes para
# $0300 (pagina 3, livre no TK2000) e o fim do $2209 ("LDA #$8D / RTS") passa a ser "JMP $0300", que salva X e Y,
# chama o HOME da ROM ($FC58, apaga $2000-$3FFF), restaura X e Y e volta com A=$8D como antes.
_NEW219D = bytes([0xA2,0x0D, 0xBD,0xAB,0x21, 0x9D,0x00,0x03, 0xCA, 0x10,0xF7,   # copia 14 bytes de $21AB para $0300
                  0x4C,0xC1,0x21,                                               # JMP $21C1 (continua o gancho)
                  0x8A,0x48, 0x98,0x48, 0x20,0x58,0xFC, 0x68,0xA8, 0x68,0xAA,   # $0300: TXA PHA TYA PHA JSR HOME PLA TAY PLA TAX
                  0xA9,0x8D, 0x60])                                             #        LDA #$8D / RTS
assert len(_NEW219D) == 28
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x19B, bytes([0xD0,0x24]), bytes([0xEA,0xEA]),
                     "deixa de pular o bloco do banner (agora ele copia a rotina de limpeza para $0300)"))
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x19D, bytes.fromhex("20 09 22 a2 1c bd 67 22 9d 00 04 ca 10 f7 a2 1f bd 84 22 9d 80 04 ca 10 f7 a9 8d 20"),
                     _NEW219D, "banner morto -> copia da rotina HOME para $0300"))
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x217, bytes([0xA9,0x8D,0x60]), bytes([0x4C,0x00,0x03]),
                     "fim do gancho de teclado $2209: LDA #$8D/RTS -> JMP $0300 (limpa a tela e retorna igual)"))

def main(src, dst):
    shutil.copyfile(src, dst)
    img = bytearray(open(dst, 'rb').read())
    blocks, eof = find_file(img, b'PRODOS')
    def at(off): return blocks[off // 512] * 512 + off % 512
    orig_d980 = bytes(img[at(0x3D00 + k)] for k in range(0x80))   # segmento $D980 original (origem $5D00 = arquivo +$3D00)
    plist = [(a, o, (orig_d980 if n is _ORIG_D980 else n), d) for a, o, n, d in PATCHES]
    for addr, old, new, desc in plist + scan_patches(bytes(img[at(o)] for o in range(0, eof))):
        off = addr - 0x2000
        got = bytes(img[at(off + k)] for k in range(len(old)))
        if got != old: raise SystemExit("remendo %04X: esperado %s, achei %s" % (addr, old.hex(), got.hex()))
        for k, v in enumerate(new): img[at(off + k)] = v
        print("ok %04X %s" % (addr, desc))
    # remendos em outros arquivos de sistema: (nome, deslocamento no arquivo, esperado, novo, descricao)
    for name, off, old, new, desc in FILE_PATCHES:
        blks, feof = find_file(img, name)
        pos = lambda o: blks[o // 512] * 512 + o % 512
        got = bytes(img[pos(off + k)] for k in range(len(old)))
        if got != old: raise SystemExit("%s +%X: esperado %s, achei %s" % (name.decode(), off, old.hex(), got.hex()))
        for k, v in enumerate(new): img[pos(off + k)] = v
        print("ok %s +%04X %s" % (name.decode(), off, desc))
    swap_dir_entries(img, b'QUIT.SYSTEM', b'BASIC.SYSTEM')
    open(dst, 'wb').write(img)

if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
