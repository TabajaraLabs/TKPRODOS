; TKProDOS v1.29 - volumes ProDOS da placa MasterEMU (ate 32 MB, slot 7, drives 1 e 2) e relogio.
; Fica no ultimo bloco do arquivo PRODOS ($6200, esparso no original). A instalacao roda depois da varredura de dispositivos; o driver vai
; para a RAM livre em $C200 (sob a ROM do TK2000), que esta sempre ligada quando o ProDOS chama um driver.
        .setcpu "6502"
R    = $C090
RAM  = $C05B
ROM  = $C05A
        .segment "INST"
; Guarda e repoe $46-$49 (estado da tela do TK2000) em volta de cada chamada do MLI. Ate a v1.26 ficavam em $D900, que e a tabela de
; volumes do ProDOS (4 x 32 bytes): com dois volumes ela passava por cima. Agora rodam em $C300.
g0:     sta $C344
        lda $46
        sta $C340
        lda $47
        sta $C341
        lda $48
        sta $C342
        lda $49
        sta $C343
        lda $C344
        jmp $DE00               ; entrada original do MLI
        .res $20 - (* - g0), 0
        php
        pha
        lda $C340
        sta $46
        lda $C341
        sta $47
        lda $C342
        sta $48
        lda $C343
        sta $49
        pla
        plp
        jmp $BFA0               ; saida original
        .res $40 - (* - g0), 0
inst:   jsr $267B               ; a varredura original
        lda RAM
        ldx #$3F
:       lda g0,x
        sta $C300,x
        dex
        bpl :-
        ldx #0                  ; v1.28: segunda parte do Bitsy Bye, do fim do arquivo PRODOS para a RAM livre em $C700
:       lda $6400,x
        sta $C700,x
        lda $6500,x
        sta $C800,x
        lda $6600,x
        sta $C900,x
        inx
        bne :-
        lda #$7C                ; pede os registradores de bloco. Num Disk II de verdade isto so escolhe o drive 2...
        sta R+11
        lda R+10                ; ... e isto volta ao drive 1
        cmp #$4D
        bne fim
        lda R+10
        cmp #$4D
        bne fim
        lda #$80
        sta R+11
        lda RAM
        ldx #tam
:       lda drv-1,x
        sta $C1FF,x
        dex
        bne :-
        ldx #5                  ; $42-$47: o TK2000 guarda o estado da tela em $46-$49
:       lda $42,x
        pha
        dex
        bpl :-
        lda #$70
        jsr um
        lda #$F0
        jsr um
        ldx #0
:       pla
        sta $42,x
        inx
        cpx #6
        bne :-
        lda #<(relog-drv+$C200)
        sta $BF07
        lda #>(relog-drv+$C200)
        sta $BF08
        lda #$4C
        sta $BF06
        lda $BF98               ; MACHID: tem relogio
        ora #$01
        sta $BF98
fim:    lda ROM
        rts
um:     sta $43                 ; registra a unidade se houver volume nela
        ldx #$00
        stx $42
        jsr $C200
        bcs :+
        ldx $BF31
        inx
        stx $BF31
        lda $43
        sta $BF32,x
        ldy #$0E                ; $BF10 + 2 * 7, ou + 16 para o drive 2
        asl a
        bcc d1
        ldy #$1E
d1:     lda #$00
        sta $BF10,y
        lda #$C2
        sta $BF11,y
:       rts
; --- driver, roda em $C200: $42 comando, $43 unidade, $44/$45 buffer, $46/$47 bloco
drv:    lda #$7C
        sta R+11
        lda $43
        asl a
        lda #$00
        rol a
        sta R+1
        lda $46
        sta R+2
        lda $47
        sta R+3
        sta R+10
        ldy #$00
        ldx $42
        cpx #$02
        bne cmd
w1:     lda ($44),y
        sta R+9
        iny
        bne w1
        inc $45
w2:     lda ($44),y
        sta R+9
        iny
        bne w2
        dec $45
cmd:    stx R+0
esp:    lda R+0
        bmi esp
        asl a
        bmi erro
        dex
        bmi stat
        bne ok
r1:     lda R+8
        sta ($44),y
        iny
        bne r1
        inc $45
r2:     lda R+8
        sta ($44),y
        iny
        bne r2
        dec $45
ok:     clc
        lda #$00
sai:    pha
        lda #$80
        sta R+11
        pla
        rts
stat:   ldx R+6
        ldy R+7
        bcc ok                  ; (C = 0, do ASL)
erro:   lda R+5
        sec
        bcs sai
relog:  lda #$7C
        sta R+11
        ldx #3
        ldy #0
:       lda R+12,x              ; +15 data baixa, +14 data alta, +13 minuto, +12 hora -> $BF90-$BF93
        sta $BF90,y
        iny
        dex
        bpl :-
        clc
        bcc sai
tam = * - drv
