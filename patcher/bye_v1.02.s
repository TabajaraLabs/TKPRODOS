; BITSY BYE do TK2000, v1.02 - seletor de programas do TKProDOS (Tabajara Labs). Codigo proprio, com o modo de usar do Bitsy Bye
; original, que escreve na tela de texto do Apple ($0400) e por isso nao roda no TK2000.
; O comando QUIT do ProDOS copia 768 bytes de $C400 e 128 de $D980 para $1000-$137F e salta para $1000. O resto fica em $C700.
        .setcpu "6502"
MLI    = $BF00
CH     = $24
CV     = $25
INV    = $32
HOME   = $FC58
RDKEY  = $FD0C
COUT1  = $FDF0
IOBUF  = $0800                  ; buffer de E/S do ProDOS (1K)
BLOCO  = $0C00                  ; bloco do diretorio
CAMINHO= $0280
LISTA  = $4000                  ; 18 bytes por arquivo: tamanho, nome (15), tipo, livre
LINHAS = 17
P      = $D0                    ; ponteiro para a lista
D      = $D2                    ; ponteiro no bloco
N      = $D4                    ; quantos arquivos
SEL    = $D5
TOPO   = $D6
I      = $D7
T      = $D8
VOL    = $D9                    ; indice do volume atual (0-15)
S      = $DA
ULT    = $DD                    ; ultima tecla
        .segment "A"
        .org $1000
ini:    cld
        lda $C05B               ; traz o resto do programa (RAM sob a ROM)
        ldx #$00
c1:     lda $C700,x
        sta $1380,x
        lda $C800,x
        sta $1480,x
        lda $C900,x
        sta $1580,x
        inx
        bne c1
        lda $C05A
        lda $C054               ; pagina 1 de video (no boot estava na 2)
        ldx #$FF
        txs
        stx VOL
        jsr $FE84
        jsr $FB3B
        jsr $FE93
        jsr $FE89
        cli
        ldx #$17                ; mapa de memoria do ProDOS: tudo livre
        lda #$00
        sta $A078
m1:     sta $BF58,x
        dex
        bpl m1
        lda #$CF
        sta $BF58
        inc $BF6F
        jsr MLI                 ; fecha tudo
        .byte $CC
        .word p_close0
        jsr MLI
        .byte $C7               ; prefixo atual
        .word p_pref
        lda CAMINHO
        bne abre
proxv:  jsr volume
abre:   jsr le_dir
        bcs proxv
tela:   jsr quadro
espera: lda #23
        sta CV
        lda #38
        sta CH
        jsr tecla
        ldx SEL
        cmp #$F0
        beq sobe
        cmp #$F1
        beq desce
        cmp #$8D
        beq vai
        cmp #$88
        beq pai
        cmp #$95
        beq proxv
        cmp #$9B
        beq pai
        cmp #$C1
        bcc espera
        jmp letra
sobe:   txa
        beq espera
        dex
        bpl muda
desce:  inx
        cpx N
        bcs espera
muda:   lda SEL                 ; apaga a barra antiga e desenha a nova, ou rola a lista
        stx SEL
        cpx TOPO
        bcc rola
        pha
        txa
        sec
        sbc TOPO
        cmp #LINHAS
        pla
        bcs rola
        jsr linha
        lda SEL
        jsr linha
        jmp espera
rola:   jsr ajusta
        jsr lista
        jmp espera
pai:    ldx CAMINHO             ; tira a ultima parte do caminho
        dex                     ; (termina em /)
p1:     dex
        beq espera
        lda CAMINHO,x
        and #$7F
        cmp #$2F
        bne p1
        cpx #$01
        beq espera              ; ja esta na raiz do volume
        stx CAMINHO
        jsr poe_pref
        jmp abre
vai:    lda N
        beq espera
        lda SEL
        jsr aponta
        ldy #$10
        lda (P),y
        cmp #$0F
        bne prog
        jsr junta               ; pasta: entra
        jsr poe_pref
        jmp abre
prog:   jmp roda
; ---- le o diretorio do prefixo atual para a lista. C = 1: erro
le_dir: lda #$00
        sta N
        sta SEL
        sta TOPO
        sta P
        lda #>LISTA
        sta P+1
        jsr MLI
        .byte $C7
        .word p_pref
        lda CAMINHO
        beq ld_er
        jsr MLI
        .byte $C8
        .word p_open
        bcs ld_er
        lda o_ref
        sta r_ref
        lda #<BLOCO
        sta r_buf
        lda #>BLOCO
        sta r_buf+1
        lda #$00
        sta r_tam
        lda #$02
        sta r_tam+1
        ldx #$2B                ; no primeiro bloco pula o cabecalho do diretorio (4 + 39)
        lda #12
ld1:    stx D
        sta I
        jsr MLI
        .byte $CA
        .word p_read
        bcs ld_f
        lda #>BLOCO
        sta D+1
ld2:    ldy #$00
        lda (D),y
        and #$0F
        beq ld4                 ; apagado
        sta (P),y
        tay
ld3:    lda (D),y
        sta (P),y
        dey
        bne ld3
        ldy #$10
        lda (D),y
        sta (P),y
        clc
        lda P
        adc #18
        sta P
        bcc :+
        inc P+1
:       inc N
        lda N
        cmp #$FA
        bcs ld_f
ld4:    clc
        lda D
        adc #39
        sta D
        bcc :+
        inc D+1
:       dec I
        bne ld2
        ldx #$04
        lda #13
        bne ld1
ld_f:   jsr MLI
        .byte $CC
        .word p_close0
        clc
        rts
ld_er:  sec
        rts
; ---- proximo volume: ONLINE de todos, escolhe o seguinte com nome
volume: jsr MLI
        .byte $C5
        .word p_onl
        ldy #17
v1:     dey
        beq v9                  ; nenhum
        inc VOL
        lda VOL
        and #$0F
        sta VOL
        asl a
        asl a
        asl a
        asl a
        tax
        lda BLOCO,x
        and #$0F
        beq v1
        sta T
        lda #$2F
        sta CAMINHO+1
        ldy #$02
v2:     inx
        lda BLOCO,x
        sta CAMINHO,y
        iny
        dec T
        bne v2
        dey
        sty CAMINHO
poe_pref:
        jsr MLI
        .byte $C6
        .word p_pref
v9:     rts
; ---- P = LISTA + A * 18
aponta: ldx #>LISTA
        stx P+1
        ldx #$00
        stx P
        tax
        beq a9
a1:     clc
        lda P
        adc #18
        sta P
        bcc :+
        inc P+1
:       dex
        bne a1
a9:     rts
; ---- CAMINHO += nome apontado por P
junta:  ldx CAMINHO
        ldy #$00
        lda (P),y
        sta T
j1:     iny
        inx
        lda (P),y
        sta CAMINHO,x
        cpy T
        bne j1
        stx CAMINHO
        rts
ajusta: lda SEL                 ; TOPO de modo que SEL apareca
        cmp TOPO
        bcs :+
        sta TOPO
:       sec
        sbc TOPO
        cmp #LINHAS
        bcc a9
        lda SEL
        sbc #LINHAS-1
        sta TOPO
        rts
        .res $1300 - *, 0
        .segment "B"
        .org $1300
; ---- parametros do MLI (128 bytes que vem de $D980)
p_close0: .byte 1, 0
p_pref: .byte 1
        .word CAMINHO
p_open: .byte 3
        .word CAMINHO, IOBUF
o_ref:  .byte 0
p_read: .byte 4
r_ref:  .byte 0
r_buf:  .word BLOCO
r_tam:  .word $0200
        .word 0
p_onl:  .byte 2, 0
        .word BLOCO
p_eof:  .byte 2, 0
        .res 3
basic:  .byte 12, "BASIC.SYSTEM"
tipos:  .byte $0F, "DIR", $FF, "SYS", $FC, "BAS", $06, "BIN", $04, "TXT", 0
; ---- letra: vai para o proximo arquivo que comeca com ela
letra:  and #$7F
        sta T
        lda N
        sta I
        beq l9
l1:     inx
        cpx N
        bcc :+
        ldx #$00
:       txa
        pha
        jsr aponta
        pla
        tax
        ldy #$01
        lda (P),y
        cmp T
        beq l8
        dec I
        bne l1
l9:     jmp espera
l8:     jmp muda
        .res $1380 - *, 0
        .segment "C"
        .org $1380
; ---- roda o programa selecionado
roda:   sta T                   ; tipo
        cmp #$FF
        beq sys
        cmp #$FC
        beq pelo_bas
        cmp #$06
        beq pelo_bas
        jsr $FBDD               ; nao sabe rodar: bipe
        jmp espera
sys:    jsr junta
        jsr carrega
        bcs falha
        jmp parte
pelo_bas:                       ; BAS e BIN: BASIC.SYSTEM da raiz do volume, com o caminho do programa em $2006
        jsr junta
        ldx CAMINHO
b1:     lda CAMINHO,x           ; guarda o caminho completo
        sta $0300,x
        dex
        bpl b1
        ldx #$01                ; /VOLUME/ + BASIC.SYSTEM
b2:     inx
        lda CAMINHO,x
        and #$7F
        cmp #$2F
        bne b2
        stx CAMINHO
        lda #<basic
        sta P
        lda #>basic
        sta P+1
        jsr junta
        jsr carrega
        bcs falha
        ldx $0300
b3:     lda $0300,x
        and #$7F
        sta $2006,x
        dex
        bpl b3
        lda $0300
        sta $2006
parte:  jmp $2000
falha:  pha
        jsr MLI
        .byte $CC
        .word p_close0
        lda $C054
        jsr HOME
        ldx #m_err-textos
        jsr escreve
        pla
        jsr hexa
        jsr $FBDD
        jsr tecla
        jsr MLI                 ; o prefixo nao mudou
        .byte $C7
        .word p_pref
        jmp abre
; ---- le CAMINHO inteiro em $2000. O programa cai em cima da tela: mostra a pagina 2 com o aviso ate o BASIC.SYSTEM devolver
carrega:
        jsr MLI
        .byte $C8
        .word p_open
        bcs c9
        lda o_ref
        sta r_ref
        sta p_eof+1
        jsr MLI
        .byte $D1
        .word p_eof
        bcs c9
        lda #$00
        sta INV
        jsr HOME
        lda #11
        sta CV
        lda #12
        sta CH
        ldx #m_carr-textos
        jsr escreve
        jsr pagina2
        lda #$00
        sta r_buf
        lda #$20
        sta r_buf+1
        lda p_eof+2
        sta r_tam
        lda p_eof+3
        sta r_tam+1
        jsr MLI
        .byte $CA
        .word p_read
        bcs c9
        jsr MLI
        .byte $CC
        .word p_close0
c9:     rts
pagina2:
        lda #$20
        sta P+1
        lda #$A0
        sta D+1
        ldy #$00
        sty P
        sty D
        ldx #$1F               ; 31 paginas: $BF00 e a pagina global do ProDOS
g1:     lda (P),y
        sta (D),y
        iny
        bne g1
        inc P+1
        inc D+1
        dex
        bne g1
        lda #'T'
        sta $A078
        lda #'K'
        sta $A079
        lda $C055
        rts
; ---- tela
quadro: lda #$00                ; v1.02: a barra de selecao deixava o video invertido e a tela era limpa em branco
        sta INV
        jsr HOME
        lda #$7F
        sta INV
        ldx #m_tit-textos
        jsr escreve
        lda #$00
        sta INV
        sta CH
        lda #$01
        sta CV
        ldx #$00                ; caminho
q1:     inx
        cpx CAMINHO
        beq :+
        bcs q2
:       cpx #39
        bcs q2
        lda CAMINHO,x
        jsr poe
        bne q1
q2:     lda #21
        sta CV
        lda #0
        sta CH
        ldx #m_aj1-textos
        jsr escreve
        lda #22
        sta CV
        lda #0
        sta CH
        ldx #m_aj2-textos
        jsr escreve
lista:  lda #$00
        sta S
li1:    clc
        lda S
        adc TOPO
        jsr linha
        inc S
        lda S
        cmp #LINHAS
        bcc li1
        rts
linha:  pha                     ; desenha o arquivo A (vazio se passar do fim)
        sec
        sbc TOPO
        clc
        adc #$03
        sta CV
        lda #$01
        sta CH
        lda #$00
        sta INV
        pla
        cmp N
        bcs vazia
        pha
        cmp SEL
        bne :+
        lda #$7F
        sta INV
:       pla
        jsr aponta
        ldy #$00
        lda (P),y
        sta T
n1:     iny
        lda #$A0
        cpy T
        beq :+
        bcs n2
:       lda (P),y
n2:     jsr poe
        cpy #17
        bne n1
        ldy #$10                ; tipo
        lda (P),y
        ldx #$00
t1:     cmp tipos,x
        beq t2
        inx
        inx
        inx
        inx
        cpx #20
        bcc t1
        pha
        lda #'$'
        jsr poe
        pla
        jmp hexa
t2:     ldy #$03
t3:     inx
        lda tipos,x
        jsr poe
        dey
        bne t3
        rts
vazia:  ldy #21
va1:    lda #$A0
        jsr poe
        dey
        bne va1
        rts
hexa:   pha
        lsr a
        lsr a
        lsr a
        lsr a
        jsr h1
        pla
        and #$0F
h1:     ora #$30
        cmp #$3A
        bcc poe
        adc #$06
poe:    ora #$80                ; guarda X e Y; volta com Z = 0
        sty $DB
        stx $DC
        jsr COUT1
        ldx $DC
        ldy $DB
        lda #$01
        rts
escreve:
        lda textos,x
        beq :+
        jsr poe
        inx
        bne escreve
:       rts
; ---- le uma tecla. O $FD0C do TK2000 nao espera a tecla anterior soltar: esperamos aqui (as setas repetem se ficarem presas)
tecla:  ldx #$00
k1:     jsr $F043               ; varre o teclado: C = 1 se ha tecla
        bcc k2
        lda ULT
        and #$FE
        cmp #$F0
        bne k1
        inx
        bne k1
        beq k3
k2:     jsr $F01B               ; espera 5 leituras seguidas sem tecla
k3:     jsr RDKEY
        sta ULT
        rts
textos:
m_tit:  .byte " BITSY BYE TK2000 V1.02  TABAJARA LABS ", 0
m_aj1:  .byte " SETAS: ESCOLHER   RETURN: ABRIR", 0
m_aj2:  .byte " ESQUERDA: VOLTAR  DIREITA: OUTRO DISCO", 0
m_carr: .byte "CARREGANDO...", 0
m_err:  .byte "NAO CONSEGUI ABRIR. ERRO $", 0
fim:
