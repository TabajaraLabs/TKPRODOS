; TKProDOS v1.29 - abertura limpa. O TK2000 desenha o texto em $2000-$3FFF, onde o PRODOS e o BASIC.SYSTEM sao carregados.
; Durante a carga mostramos a pagina 2 de video ($A000-$BFFF); antes de o BASIC.SYSTEM se instalar em $9A00, voltamos a pagina 1.
        .setcpu "6502"
HOME = $FC58
COUT = $FDED
; --- bloco 0, $0870: no lugar de INY / STY $46 / LDA #$0C / STA $61 / STA $4B ---
        .segment "B0A"
        jsr gancho
        lda #$0C
        sta $61
        sta $4B
; --- bloco 0, $0932 (13 bytes que so serviam ao Apple III) ---
        .segment "B0B"
erro:   .byte $CF,$C3,$D3,$C9,$C4,$A0,$CF,$CE,$A0,$CF,$D2,$D2,$C5     ; "ERRO NO DISCO" de tras para frente
; --- bloco 0, $093F: mensagem de erro e gancho, no lugar do "UNABLE TO LOAD PRODOS" ---
        .segment "B0C"
        lda $C054
        jsr $FB3B
        jsr HOME
        ldy #12
:       lda erro,y
        jsr COUT
        dey
        bpl :-
:       bmi :-
gancho: sty $46                 ; Y = 1: le o bloco 1 (a tela de abertura) em $1400
        lda #$14
        sta $61
        jsr $0912
        bcs :+
        jsr $1400
:       inc $46                 ; segue com o bloco 2, o diretorio
        rts
; --- bloco 1, roda em $1400 ---
        .segment "B1"
        ldx #$4F                ; a carga usa a pagina zero que a ROM tambem usa
:       lda $20,x
        sta $1580,x
        dex
        bpl :-
        jsr $FE84
        jsr $FB3B               ; SETTXT: refaz $46-$49, que a ROM usa para desenhar e a carga estragou
        jsr HOME
        ldy #0
:       lda msg,y
        beq :+
        jsr COUT
        iny
        bne :-
:       ldy #0                  ; copia a pagina 1 para a 2
c1:     lda $2000,y
c2:     sta $A000,y
        iny
        bne c1
        inc c1+2
        inc c2+2
        lda c1+2
        cmp #$40
        bne c1
        lda #'T'                ; marca num byte que a tela nao mostra
        sta $A078
        lda #'K'
        sta $A079
        lda $C055
        ldx #$4F
:       lda $1580,x
        sta $20,x
        dex
        bpl :-
        rts
.macro hi s
        .repeat .strlen(s), i
        .byte .strat(s,i) | $80
        .endrepeat
.endmacro
msg:    .res 9, $8D
        hi "             TKPRODOS 2.4.3"
        .byte $8D,$8D
        hi "       PRODOS PARA TK2000 - V1.29"
        .byte $8D,$8D
        hi "        DEZ/2026 - TABAJARA LABS"
        .byte $8D,$8D,$8D,$8D       ; linha 17: nas linhas 6, 7, 14, 15, 22 e 23 a pagina $BF00 aparece
        hi "             CARREGANDO..."
        .byte $8D,$8D
        hi "        (IGNORE EVENTUAIS PONTOS"
        .byte $8D
        hi "           DE RUIDO NA TELA)"
        .byte 0
; --- BASIC.SYSTEM, $2300 (zeros no original) ---
        .segment "BS"
novo:   lda #0
        sta $00
        sta $02
        tay
        lda #$24                ; o corpo do BASIC.SYSTEM sai de cima da tela: $2400-$47FF -> $5000
        sta $01
        lda #$50
        sta $03
        ldx #$24
        jsr $20C4
        lda #$20                ; o carregador tambem: $2000-$23FF -> $1000
        sta $01
        lda #$10
        sta $03
        ldx #$04
        jsr $20C4
        jmp cont-$1000
cont:   lda $A078
        cmp #'T'
        bne limpa
        lda $A079
        cmp #'K'
        bne limpa
        lda #$A0                ; a abertura volta para a pagina 1 (menos $BF00, a pagina global do ProDOS)
        sta $01
        lda #$20
        sta $03
        ldx #$1F
        jsr $10C4
        tya
:       sta $3F00,y
        iny
        bne :-
        beq vira
limpa:  lda #$20                ; nao veio do boot: tela limpa
        sta $03
        ldx #$20
        tya
:       sta ($02),y
        iny
        bne :-
        inc $03
        dex
        bne :-
vira:   lda $C054
        sty $A078
        lda #$9A                ; as duas instrucoes trocadas pelo JMP em $2047
        sta $03
        jmp $104B
himem:  lda #$00                ; v1.27: a partida a frio do TK2000 deixa HIMEM em $96FF; o BASIC.SYSTEM precisa de $9600
        sta $73
        sta $6F
        lda #$96
        sta $74
        rts
; v1.28: primeira tecla depois da partida do BASIC. Limpa a tela e devolve RETURN com "-NOME" na linha (o STARTUP, ou o programa escolhido
; no Bitsy Bye). O BASIC.SYSTEM original punha o nome em $0200 junto com o prompt; a ROM do TK2000 apaga $0200 logo depois do prompt.
NOME = $1006
TAM  = $1236                    ; 0 = o arquivo nao existe
linha:  tya
        pha
        jsr HOME
        pla
        tay
        ldx TAM
        beq :++
:       lda NOME,x
        ora #$80
        sta $0200,x
        dex
        bne :-
        lda #'-'|$80
        sta $0200
        ldx TAM
        inx
:       lda #$8D
        rts
