#!/usr/bin/env python3
"""Remendos binarios no arquivo PRODOS de uma imagem .po do ProDOS 8 para rodar no TK2000.
Uso: patch_prodos_v1.27.py ORIGEM.po DESTINO.po   (origem -> destino; o original nunca e alterado)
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
            out.append((0x2000 + i + 1, bytes([0x2F, 0xFB]), bytes([0x3B, 0xFB]), "JSR $FB2F (INIT) -> JSR $FB3B (SETTXT)"))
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
# v1.27: ficam em $C300-$C344 (RAM livre sob a ROM), copiadas para la pela instalacao. Enderecos ja usados e abandonados: $DA00 (buffer do
# bitmap de volume) e $D900 (tabela de volumes: 4 x 32 bytes; com dois volumes no ar o sistema caia). Fonte: volume_v1.27.s.
PATCHES += [
    (0x219F, bytes([0x8D,0x00,0xD0]), bytes([0xEA,0xEA,0xEA]), "init: STA $D000 (marca $EE do banco 2 do language card) -> NOP: na RAM plana do TK2000 isso estragava o primeiro byte (CLD) do driver do Disk II em $D000"),
    (0x2ECD + 1, bytes([0x00, 0xDE]), bytes([0x00, 0xC3]), "pagina global: JMP $DE00 -> JMP $C300 (entrada do MLI via rotina de guarda)"),
    (0x2000 + 0x10A0 + 1, bytes([0xA0, 0xBF]), bytes([0x20, 0xC3]), "saida do MLI: JMP $BFA0 -> JMP $C320 (rotina de reposicao)"),
]

FILE_PATCHES = [
    (b'QUIT.SYSTEM', 0x0D, bytes([0x2F, 0xFB]), bytes([0x3B, 0xFB]), "JSR $FB2F (INIT) -> JSR $FB3B (SETTXT)"),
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

# v1.26: o BASIC.SYSTEM deixa o rastreio do Applesoft ligado ($F2) para ver cada comando antes de ele rodar (e assim que o
# PRINT CHR$(4) funciona dentro de programas) e esconde o "#10" conferindo na pilha se o '#' veio da rotina de rastreio da ROM.
# No Apple o retorno e $D812; no TK2000 e $CB2C. Sem isto o RUN mostrava "#10 OI" e os comandos de disco em programas falhavam.
for _o, _a, _b in ((0x439, 0x12, 0x2C), (0x440, 0xD8, 0xCB), (0x842, 0x12, 0x2C), (0x849, 0xD8, 0xCB)):
    FILE_PATCHES.append((b'BASIC.SYSTEM', _o, bytes([_a]), bytes([_b]), "origem do '#' do rastreio: $D812 -> $CB2C"))
# O codigo $9F e FLASH no Applesoft e SOUND no TK2000: deixa de ter tratamento especial.
FILE_PATCHES.append((b'BASIC.SYSTEM', 0x2297, bytes([0x56]), bytes([0x9F]), "tabela de comandos: $9F (FLASH no Apple, SOUND no TK2000) -> comum"))

# v1.26: linhas de texto vindas do disco (INPUT de arquivo, PREFIX em programa). O BASIC.SYSTEM as entrega em $0200 sem o bit 7; no TK2000
# os codigos $1E-$45 sem o bit 7 sao teclas de palavra ("D" virava PRINT, "4" virava TEXT). Uma rotina liga o bit 7 da linha. Ela ocupa os
# dois testes de Control-C por $C000 do Apple, que no TK2000 leriam o barramento solto.
_LINHA = bytes([0xD0,0x14,                                   # 9BC0 BNE $9BD6 (sempre: veio de CMP/BEQ)
                0x8A,0x48,0xF0,0x0B,                         # 9BC2 TXA / PHA / BEQ fim
                0xCA,0x1E,0x00,0x02,0x38,0x7E,0x00,0x02,     # 9BC6 DEX / ASL $0200,X / SEC / ROR $0200,X
                0x8A,0xD0,0xF5,                              # 9BCE TXA / BNE $9BC6
                0x68,0xAA,0x4C,0x30,0x9C])                   # 9BD1 fim: PLA / TAX / JMP $9C30
assert len(_LINHA) == 22
FILE_PATCHES += [
    (b'BASIC.SYSTEM', 0x5C0, bytes.fromhex("ad00c01011c983d00d2060b3ad42bed0398d10c0f034"), _LINHA, "Control-C por $C000 -> rotina que liga o bit 7 da linha lida"),
    (b'BASIC.SYSTEM', 0x62D, bytes.fromhex("ad00c01008c983d0042c10c060"), bytes.fromhex("4c3a9ca98dac40be1860eaeaea"), "Control-C por $C000 -> fim da rotina: LDA #$8D / LDY $BE40 / CLC / RTS"),
    (b'BASIC.SYSTEM', 0x697, bytes.fromhex("a98dac"), bytes.fromhex("4cc29b"), "fim da leitura de linha -> rotina"),
    (b'BASIC.SYSTEM', 0x794, bytes.fromhex("a98d60"), bytes.fromhex("4cc29b"), "fim da resposta do PREFIX -> rotina"),
]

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

# v1.23: SETTXT. No TK2000 a rotina comeca em $FB3B; em $FB39 ha dois $FF, que o 6502 real executa como instrucao ilegal de 3 bytes
# e desalinha o resto (os emuladores pulam). Correcao de SASI / Phtomas, no TK2000 fisico.
#
# v1.23: abertura limpa (fonte: abertura_v1.27.s). O bloco 0 le o bloco 1 (vazio no original) em $1400: ele escreve a abertura, copia
# para a pagina 2 de video ($A000) e a mostra ($C055). O carregador do BASIC.SYSTEM sai de cima da tela (vai para $1000, e o corpo
# para $5000), devolve a abertura a pagina 1, volta para ela ($C054) e so entao se instala em $9A00.
BOOT_PATCHES = [
    (0x070, bytes.fromhex("c8 84 46 a9 0c 85 61 85 4b"), bytes.fromhex("205509a90c8561854b"), "bloco 0: chama a abertura antes de ler o diretorio"),
    (0x132, bytes.fromhex("a9 9f 48 a9 ff 48 a9 01 a2 00 4c 79 f4"), bytes.fromhex("cfc3d3c9c4a0cfcea0cfd2d2c5"), "bloco 0: texto do erro (no lugar do codigo do Apple III)"),
    (0x13F, None, bytes.fromhex("ad54c0203bfb2058fca00cb9320920edfd8810f730fe8446a9148561201209b003200014e64660"), "bloco 0: mensagem de erro do TK2000 e leitura do bloco 1"),
    (0x200, bytes(279), bytes.fromhex("a24fb5209d8015ca10f82084fe203bfb2058fca000b95014f00620edfdc8d0f5a000b900209900a0c8d0f7ee2414ee2714ad2414c940d0eaa9548d78a0a94b8d79a0ad55c0a24fbd80159520ca10f8608d8d8d8d8d8d8d8d8da0a0a0a0a0a0a0a0a0a0a0a0a0d4cbd0d2cfc4cfd3a0b2aeb4aeb38d8da0a0a0a0a0a0a0d0d2cfc4cfd3a0d0c1d2c1a0d4cbb2b0b0b0a0ada0d6b1aeb2b78d8da0a0a0a0a0a0a0a0c4c5daafb2b0b2b6a0ada0d4c1c2c1cac1d2c1a0ccc1c2d38d8d8d8da0a0a0a0a0a0a0a0a0a0a0a0a0c3c1d2d2c5c7c1cec4cfaeaeae8d8da0a0a0a0a0a0a0a0a8c9c7cecfd2c5a0c5d6c5ced4d5c1c9d3a0d0cfced4cfd38da0a0a0a0a0a0a0a0a0a0a0c4c5a0d2d5c9c4cfa0cec1a0d4c5ccc1a900"), "bloco 1: tela de abertura"),
]
_REL = [0x205A,0x2063,0x20A8,0x20B5,0x20E7,0x212E,0x213D,0x2143,0x214D,0x2153,0x216C,0x2174,0x2179,0x217C,0x217F,0x218D,0x2197,0x21A1,0x21AA,
        0x21C5,0x21D1,0x21DA,0x21E0,0x21E6,0x21EC,0x2215,0x221B,0x221D,0x2220,0x2233]
BS_ABERTURA = [
    (0x047, bytes([0xA9,0x9A,0x85]), bytes([0x4C,0x00,0x23]), "carregador: LDA #$9A / STA -> JMP $2300"),
    (0x064, bytes([0xA9,0x15,0x20,0xED,0xFD]), bytes([0xEA]*5), "LDA #$15 / JSR COUT (desliga 80 colunas no Apple) -> NOP: no TK2000 o codigo $15 escrevia DIM"),
    (0x11B, bytes([0xA9,0x96,0x85,0x74]), bytes([0x20,0x66,0x13,0xEA]), "HIMEM: LDA #$96 / STA $74 -> rotina que tambem zera $73 e $6F (no TK2000 ficava $96FF e o OPEN em programas travava)"),
    (0x04C, bytes([0x24]), bytes([0x50]), "carregador: o corpo agora esta em $5000"),
    (0x300, bytes(113), bytes.fromhex("a90085008502a8a9248501a9508503a22420c420a9208501a9108503a20420c4204c2413ad78a0c954d01dad79a0c94bd016a9a08501a9208503a21f20c4109899003fc8d0faf011a9208503a220989102c8d0fbe603cad0f6ad54c08c78a0a99a85034c4b10a9008573856fa996857460"), "carregador: sai de cima da tela e volta a pagina 1"),
]

# O teste de 80 colunas do Apple IIe mexe em $C055/$C054, que no TK2000 trocam a pagina de video.
PATCHES += [(x, bytes([0x8D, y, 0xC0]), bytes([0xEA]*3), "teste de 80 colunas: STA $C0%02X -> NOP (trocava a pagina de video)" % y) for x, y in ((0x223B, 0x55), (0x2253, 0x54))]

# v1.27: volumes ProDOS da placa MasterEMU (slot 7, ate 32 MB) e relogio. Fonte: volume_v1.27.s. O codigo ocupa o ultimo bloco do
# PRODOS (esparso no original) e e chamado no lugar da varredura de dispositivos. Sem a placa, nada muda.
PATCHES.append((0x215A, bytes([0x20,0x7B,0x26]), bytes([0x20,0x40,0x62]), "varredura de dispositivos -> varredura + volumes do MasterEMU"))
VOLUME = bytes.fromhex("8d44c3a5468d40c3a5478d41c3a5488d42c3a5498d43c3ad44c34c00de0000000848ad40c38546ad41c38547ad42c38548ad43c3854968284ca0bf0000000000207b26ad5bc0a23fbd00629d00c3ca10f7a97c8d9bc0ad9ac0c94dd04dad9ac0c94dd046a9808d9bc0ad5bc0a28abdd6629dffc1cad0f7a205b54248ca10faa97020ae62a9f020ae62a200689542e8e006d0f8a9748d07bfa9c28d08bfa94c8d06bfad98bf09018d98bfad5ac0608543a20086422000c2b01dae31bfe88e31bfa5439d32bfa00e0a9002a01ea9009910bfa9c29911bf60a97c8d9bc0a5430aa9002a8d91c0a5468d92c0a5478d93c08d9ac0a000a642e002d014b1448d99c0c8d0f8e645b1448d99c0c8d0f8c6458e90c0ad90c030fb0a302cca3021d014ad98c09144c8d0f8e645ad98c09144c8d0f8c64518a90048a9808d9bc06860ae96c0ac97c090edad95c038b0eaa97c8d9bc0a203a000bd9cc09990bfc8ca10f61890d4")      # carregado em $6200

def main(src, dst):
    shutil.copyfile(src, dst)
    img = bytearray(open(dst, 'rb').read())
    blocks, eof = find_file(img, b'PRODOS')
    def at(off): return blocks[off // 512] * 512 + off % 512
    for addr, old, new, desc in PATCHES + scan_patches(bytes(img[at(o)] for o in range(0, eof))):
        off = addr - 0x2000
        got = bytes(img[at(off + k)] for k in range(len(old)))
        if got != old: raise SystemExit("remendo %04X: esperado %s, achei %s" % (addr, old.hex(), got.hex()))
        for k, v in enumerate(new): img[at(off + k)] = v
        print("ok %04X %s" % (addr, desc))
    assert eof == 0x42E8 and len(blocks) == 34 and len(VOLUME) <= 512      # v1.27: no ultimo bloco
    if not blocks[-1]:                                                    # o ultimo bloco do original e esparso (so zeros): reserva um livre
        mapa = struct.unpack('<H', img[0x427:0x429])[0] * 512
        livre = next(b for b in range(280) if img[mapa + (b >> 3)] & (0x80 >> (b & 7)))
        img[mapa + (livre >> 3)] &= ~(0x80 >> (livre & 7)) & 255
        img[livre*512:livre*512+512] = bytes(512); blocks[-1] = livre; novo_bloco = livre
    else: novo_bloco = 0
    for k in range(512): img[at(0x4200 + k)] = VOLUME[k] if k < len(VOLUME) else 0
    n = 2
    while n:
        for i in range(13):
            q = n * 512 + 4 + i * 39
            if img[q] >> 4 and bytes(img[q+1:q+1+(img[q] & 15)]) == b'PRODOS':
                img[q+21:q+24] = max(eof, 0x4200 + len(VOLUME)).to_bytes(3, 'little')
                if novo_bloco:
                    idx = struct.unpack('<H', img[q+17:q+19])[0] * 512; k = len(blocks) - 1
                    img[idx+k] = novo_bloco & 255; img[idx+256+k] = novo_bloco >> 8
                    img[q+19:q+21] = (struct.unpack('<H', img[q+19:q+21])[0] + 1).to_bytes(2, 'little')
        n = struct.unpack('<H', img[n*512+2:n*512+4])[0]
    print("ok %04X volumes do MasterEMU: %d bytes no fim do PRODOS (bloco novo: %d)" % (0x6200, len(VOLUME), novo_bloco))
    # remendos em outros arquivos de sistema: (nome, deslocamento no arquivo, esperado, novo, descricao)
    for name, off, old, new, desc in FILE_PATCHES:
        blks, feof = find_file(img, name)
        pos = lambda o: blks[o // 512] * 512 + o % 512
        got = bytes(img[pos(off + k)] for k in range(len(old)))
        if got != old: raise SystemExit("%s +%X: esperado %s, achei %s" % (name.decode(), off, old.hex(), got.hex()))
        for k, v in enumerate(new): img[pos(off + k)] = v
        print("ok %s +%04X %s" % (name.decode(), off, desc))
    # v1.23: carregador do BASIC.SYSTEM em $1000: byte alto das referencias a ele mesmo
    blks, feof = find_file(img, b'BASIC.SYSTEM')
    pos = lambda o: blks[o // 512] * 512 + o % 512
    for a in _REL:
        v = img[pos(a - 0x2000)]
        if v not in (0x20, 0x21, 0x22): raise SystemExit("BASIC.SYSTEM %04X: esperado $20-$22, achei %02X" % (a, v))
        img[pos(a - 0x2000)] = v - 0x10
    for off, old, new, desc in BS_ABERTURA:
        got = bytes(img[pos(off + k)] for k in range(len(old)))
        if got != old: raise SystemExit("BASIC.SYSTEM +%X: esperado %s, achei %s" % (off, old.hex(), got.hex()))
        for k, v in enumerate(new): img[pos(off + k)] = v
        print("ok BASIC.SYSTEM +%04X %s" % (off, desc))
    for off, old, new, desc in BOOT_PATCHES:
        if old is not None and bytes(img[off:off+len(old)]) != old: raise SystemExit("boot +%X: diferente do esperado" % off)
        img[off:off+len(new)] = new
        print("ok boot +%04X %s" % (off, desc))
    swap_dir_entries(img, b'QUIT.SYSTEM', b'BASIC.SYSTEM')
    open(dst, 'wb').write(img)

if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
