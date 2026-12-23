# TK2000 MemTest v1.04 — Manual de uso

*[English](MANUAL_MemTest_v1.04_en.md)*

Tabajara Labs · https://github.com/TabajaraLabs/TK2000-MemTest

O MemTest testa a RAM do TK2000: os 64K "normais" da placa-mãe e a expansão de memória de 64K ou 128K (a placa de 4 ou 8 blocos de 16K, esquema TO112 de 04/85). Ele roda de um disquete TKDOS 3.3 que boota direto no programa.

## 1. Como usar

1. Grave `memtest_v1.04.dsk` num disquete (ou use-o no seu emulador de drive / CF), coloque no drive 1 e ligue o TK2000.
2. O TKDOS carrega o `HELLO`, que executa `BRUN MEMTEST`. Aparece o menu.
3. Escolha:

| Tecla | Ação |
|---|---|
| 1 | teste completo (base + expansão) |
| 2 | somente a base (64K) |
| 3 | somente a expansão |
| D | diagnóstico dos modos da expansão (seção 5) |
| Q | reinicia o computador (o TK2000 não tem a tecla ESC) |

Se nenhuma expansão for detectada, o menu avisa e só a base é testada.

Para rodar fora do disco: carregue `MEMTEST` em $4000 (`BLOAD MEMTEST` e `CALL 16384`).

## 2. A tela de teste

```
TK2000 MEMTEST V1.04  TABAJARA LABS
ESPACO=PAUSA  Q=PARAR (VOLTA AO MENU)
PASSADA 000001  ERROS 00000006
TESTANDO $E000-$E3FF EXP B0 PARTE ALTA
ATIVO: *  ANTERIOR: 00000006
BITS COM ERRO: BASE 08 EXP 20

BASE 64K (CADA . = 1K)      ERR 000003
0000 ################
4000 ..........#####
8000 ################
C000 ################
EXPANSAO (1 LINHA = 16K, . = 1K)
B0 ########*.......    000000   00
...
ERRO $5123 ESP:00 LIDO:08 BASE
ERRO $D456 ESP:FF LIDO:DF EXP B2
```

- **Linha 3 (contadores):** número da passada e total de erros (acumulado desde que o teste começou).
- **Linha 4 (faixa):** o trecho de 1K em teste agora, e a região: `BASE RAM` ou `EXP Bn` (bloco n de 0 a 7) com `BANCO A`, `BANCO B` ou `PARTE ALTA` ($E000-$FFFF, comum aos dois bancos).
- **Linha 5 (animação):** o símbolo `- + *` gira a cada 1K testado; além dele, a célula `*` do mapa anda pela tela. Se parar de girar, o computador travou.
- **Linha 6:** OR dos bits que já falharam, na base e na expansão (ver seção 4).
- **Mapa:** cada célula é 1K. `.` ainda não testado, `*` em teste, `#` bom, `X` com erro, `-` bloco ausente. Ao lado de cada bloco da expansão: erros do bloco (6 dígitos) e bits com defeito (hex).
- **Duas últimas linhas:** os dois primeiros erros da lista: endereço, valor esperado, valor lido, região.
- **Teclas:** ESPAÇO pausa/continua; Q para e volta ao menu, mostrando o resumo da última execução.

## 3. O que cada passada faz

Cada 1K recebe, página por página: padrões fixos $00, $FF, $55, $AA (cada um gravado e conferido na página inteira) e dois padrões de endereço (byte = índice, e o seu complemento), que pegam falhas de decodificação/endereçamento (células "espelhadas"). Uma passada completa leva cerca de 30 s com 128K (1 MHz).

**O programa roda da RAM que testa.** Por isso há duas cópias do motor ($4000 e $6C00, 11K cada): enquanto uma testa tudo menos a si mesma, depois ela se copia para a outra região (já testada) e esta testa os 11K que faltavam, voltando depois. Páginas do sistema (pagina zero, pilha, $0200-$07FF e a tela de texto $2000-$3FFF) são salvas, testadas e restauradas. O trecho $C100-$FFFF é testado com a RAM de "bloco I" ligada ($C05B) e a ROM religada ($C05A) a cada 1K para a tela continuar funcionando. $C000-$C0FF (I/O) não é testado, então a base testada é 63,75K.

**Com interface de disco ligada, a página $C100-$C1FF não é testada** (v1.02). O sinal EXTC do conector P2 só decodifica o endereço, sem saber se $C05B ligou a RAM. Por isso a PROM da interface responde em $C100-$C1FF nos dois casos e desliga a memória interna (EXTM). Nem o ProDOS nem outro programa consegue usar essa RAM com a interface ligada. A v1.01 mostrava ali um erro falso ("ERRO $C100"). O menu avisa quando a página vai ser pulada, e a base testada passa a 63,5K. Para testar também esses 256 bytes, carregue o programa por cassete, sem a interface.

## 4. Como interpretar os erros

- **Endereço e região** dizem onde está o defeito. Na expansão: bloco 0-3 = fileira U12-U19, blocos 4-7 = fileira U20-U27 (placa de 128K).
- **Máscara de bits (BITS COM ERRO):** cada bit 1 é uma coluna de dados defeituosa. A RAM é 4164 de 1 bit: o bit n da máscara aponta o chip do bit n da fileira. Exemplo: máscara $20 na expansão = bit 5 (confira a posição do chip na sua placa).
- Erros em **todos os bits** de uma faixa grande: suspeite do endereçamento/decodificação, do multiplexador (74LS157/153) ou da lógica de seleção de bloco, não do chip.
- Erros só no padrão de endereço (e não nos $00/$FF/$55/$AA): linhas de endereço em curto ou abertas.
- Erros que mudam de passada para passada: contato ruim, chip aquecendo, alimentação.

## 5. Diagnóstico da expansão (tecla D)

Testa os modos de $C080-$C08B e compara com o comportamento previsto pelo esquema. Para cada modo mostra de onde veio a leitura e para onde foi a gravação, e `OK` ou `DIFERE`. Se algum modo DIFERIR no seu TK2000, anote a tela e abra uma issue no repositório: é a informação mais valiosa para fechar os pontos não confirmados abaixo.

## 6. Como o programa fala com a expansão

Deduzido do esquema da placa (folha TO112) e do manual técnico do TK2000 II (Apêndice H):

- Acessos (leitura ou escrita) a $C080-$C083 e $C088-$C08B alimentam um registrador de 4 bits: A0 = "dois acessos seguidos com A0=1 liberam a escrita", A0 XOR A1 = leitura de $D000-$FFFF vem da expansão, A3 = banco B.
- $C080 e $C088 = memória principal (ROM) para leitura e escrita. $C081 (2 acessos) = leitura+escrita na expansão; $C082 = leitura apenas; $C083 (2 acessos) = lê a principal, grava na expansão.
- Acessos a $C084-$C087 e $C08C-$C08F escolhem o bloco de 16K (0-3 e 4-7). O modo não muda.
- A expansão só enxerga $D000-$FFFF e só funciona com a ROM selecionada ($C05A).
- O programa usa só `LDA abs` nesses endereços (acessos indexados ou RMW tocariam em mais de um endereço e mudariam o modo).

## 7. Detecção da expansão

Antes do menu, o programa grava uma assinatura diferente em cada um dos 8 blocos e confere. 4 blocos respondendo = 64K, 8 = 128K. Se os blocos 4-7 forem espelhos dos 0-3, são considerados ausentes (placa de 64K). A mensagem "ATENCAO: BLOCOS QUE RESPONDERAM" aparece se a máscara de blocos for estranha (ex.: um bloco do meio ausente).

## 8. Estado de validação

| Item | Situação |
|---|---|
| Teste de base, detecção, mapa, contadores, log de erros | validado no emulador (falhas injetadas: bit preso na base e na expansão, com endereço/valor/bit corretos) |
| Boot da imagem pelo TKDOS (HELLO -> BRUN MEMTEST) e passada completa da base | validado num TK2000 real de 64K, com emulador de Disk II (21/12/2026) |
| Modelo da expansão (modos de $C080-$C08B) | deduzido do esquema; **não confirmado em hardware real** |
| Efeito da expansão com RAM de bloco I ligada ($C05B) | não verificado (o programa nunca usa os dois ao mesmo tempo) |
| Tecla para parar | o TK2000 real não tem ESC; desde a v1.02 é Q (ESC só vale em emuladores) |
| Mapeamento bit -> chip DRAM | não confirmado |

## 9. Gerando o disco

`build_v1.04.sh` (precisa do cc65) monta as duas cópias do motor e gera `memtest_A.bin`. O disco é feito por `monta_disco_v1.04.py`, a partir do disco da versão anterior: troca o `MEMTEST` (binário, $4000, 10240 bytes) e o `HELLO`, que mostra o aviso de carga e faz `BRUN MEMTEST`. Gera o `.dsk` e o `.po`.

## 10. Créditos e licença

Esquema e manual: Microdigital. Emulador usado nos testes: fork de TabajaraLabs/tk2000, a partir do emulador do Fábio Belavenuto. Fonte comentado: `memtest_v1.04.s`; listagem do montador: `memtest_v1.04_listagem.lst`.

## Histórico

- **v1.04 (21/12/2026):** aviso de carga. O TKDOS leva uns 15 segundos para carregar o programa, e a tela parada parecia esperar uma tecla.
- **v1.03 (21/12/2026):** contadores do menu com 6 dígitos (antes apareciam colados a um modelo de zeros; acima de 983.039 erros o menu mostra 999999); segunda linha do menu encurtada, porque passava de 40 colunas; versão, data e hora da montagem acima do endereço do GitHub.
- **v1.02 (21/12/2026):** pula $C100-$C1FF quando há interface de disco (erro falso visto no TK2000 real de 64K); Q no lugar de ESC, também durante a pausa.
- **v1.01:** primeira versão.
