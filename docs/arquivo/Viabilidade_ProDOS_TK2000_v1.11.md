# TKProdos – Porte do ProDOS 2.4.3 para o TK2000 (rota 64K) – v1.11

## Estado

O ProDOS 2.4.3 (rota de 64K, sem a expansão de 128K) **dá boot no emulador do TK2000**, chega ao prompt do BASIC.SYSTEM e executa `CAT`/`CATALOG` listando o volume inteiro. Falta testar em hardware real (o autor não tem interface de disco) e fechar os itens pendentes no final.

Script de patch atual: `porte/patch_prodos_v1.20.py ORIGEM.po DESTINO.po` (cumulativo; o original nunca é alterado).

## Descobertas desta rodada

1. **O MLI estraga a página zero $46–$49.** O MLI usa $3A–$4F como rascunho e não restaura. No TK2000 esses bytes guardam o estado do vídeo, e $48 é o byte alto da base de texto. Com $48 errado, as rotinas de glifos escreviam na pilha e na página zero e o `CAT` caía em BRK.
   *Correção:* dois stubs em RAM livre do kernel ($DA00 entrada, $DA20 saída) salvam e restauram $46–$49 ao redor de cada chamada MLI (preservando A e P).
2. **O texto do TK2000 é desenhado na página gráfica $2000–$3FFF**, onde ficam os carregadores do PRODOS e do BASIC.SYSTEM. O `JSR $FC58` (HOME) e o `JSR $FB2F` (INIT do Apple II+, que no TK2000 cai no meio de outra rotina) do carregador do BASIC.SYSTEM apagavam o próprio código.
   *Correção:* ambos viram NOP (BASIC.SYSTEM +$6C).
3. **O banner da inicialização** copiava texto e dava CRs com rolagem sobre o código em $2000. *Correção:* pular o banner (BASIC.SYSTEM +$198, `LDA $2236` → `LDA #1`).
4. **KSW padrão do TK2000 é $FD0F**, não $FD1B (Apple II+): fixado no carregador (+$209).
5. Prompt: Applesoft do TK2000 usa `>` ($BE); as comparações do BASIC.SYSTEM foram trocadas (Applesoft→$BE, Integer→$DD).
6. `JSR $FD10`→`$FD0C`; `JSR $FC9C` (meio do CLREOL do TK) → NOP; `JMP $FF69`→`$FF61`.

## Conjunto de patches (resumo)

- QUIT.SYSTEM e BASIC.SYSTEM trocados no diretório (o boot carrega BASIC.SYSTEM).
- Troca $C082/$C083/$C08B → $C05A/$C05B (ROM/RAM) no PRODOS e arredores.
- Patches de prompt, KSW, CLREOL, MONZ, banner e HOME/INIT acima.
- Stubs de salvar/restaurar $46–$49.
- Método: alinhamento por traços do emulador (`--mli-log`, `--zp-diff`, `--watch`, `--cout-s`, `--ring`).

## Verificado no emulador

Boot ao prompt `>`; `PREFIX`; `CAT` e `CATALOG` com listagem completa (FASTDSK.SYSTEM, MINIBAS, PRODOS, README.TXT…). `CATALOG` mostra agora blocos, datas e tamanhos corretos (ex.: `BLOCKS FREE: 26  BLOCKS USED: 254  TOTAL BLOCKS: 280`). `BLOAD FASTDSK.CONF,A24576` executa a sequência MLI completa (GET_FILE_INFO, OPEN, READ, CLOSE) sem erro.

## Bug do emulador encontrado (herdado do código original)

Os números saíam zerados porque a instrução `ROL abs` ($2E) calculava o carry com `operand` (já mascarado em 8 bits) em vez de `result`, então o carry de saída era sempre 0. A divisão decimal do BASIC.SYSTEM usa `ROL abs` e imprimia sempre 0. Corrigido em `src/Cpu6502.cpp` (vale para qualquer software que use essa instrução).

## Eco duplicado

Era artefato do console do emulador (ele imprime ao entrar em `$FDED`, e o hook do BASIC.SYSTEM chama `$FDED` duas vezes). O vídeo real desenha o caractere uma vez (`EC0A` é chamado uma única vez).

## Gravação (CREATE/BSAVE): duas causas-raiz achadas na v1.20

1. **As rotinas de guarda de `$46-$49` estavam em `$DA00-$DA44`, que é o buffer do bitmap de volume do ProDOS.** A primeira gravação (que lê o bitmap) as destruía. Agora ficam em `$D900-$D93F` (variáveis em `$D940-$D944`), carregadas de um bloco de origem de 256 bytes na cauda zerada do arquivo (offset `$40E8`), que também leva a cópia dos 128 bytes originais do segmento `$D980`.
2. **`STA $D000` no início do PRODOS** (marca `$EE` do banco 2 do language card) estragava o primeiro byte (`CLD`) do driver do Disk II, que na RAM plana do TK2000 está exatamente em `$D000`. O driver passava a executar `INC $BE20 / DEC $BD,X / STX $EAC0` e o `STX` sobrescrevia código do alocador de blocos em `$EAC0` (por isso o `BRK` em `$EAC1`). Leituras sobreviviam por sorte. Patch: esse `STA` vira NOP (PRODOS `$219F`).

Resultado no emulador: `BSAVE` agora executa `CREATE` com sucesso (A=0), sem travar o kernel.

**Emulador (corrigido):** a gravação no Disk II emulado posicionava cada nibble por `ciclos/32`, e o jitter de ciclos da CPU emulada (sem penalidade de cruzamento de página) corrompia os setores. Tentei somar a penalidade na CPU, mas isso quebrou o boot (o emulador de leitura dependia da temporização antiga) e foi revertido. Solução: em gravação contínua (nibbles a menos de 64 ciclos um do outro) os nibbles são colocados em sequência. Com isso `BSAVE TESTE,A24576,L256` cria o arquivo; o `CATALOG` mostra `TESTE  BIN  1` e os blocos livres passam de 26 para 25; `BLOAD TESTE,A28672` lê de volta o mesmo conteúdo.

## Testes de comandos (emulador, v1.20)

Com o `--type` do emulador ensinado a digitar símbolos com SHIFT (`! " # $ % & ' ( ) * + - = ; ^ @ /`), passaram: `CATALOG`, `PREFIX`, `BLOAD` (BIN), `BSAVE`, `SAVE HELLO` (programa BASIC, 22 bytes, aparece como `HELLO BAS` no catálogo), `NEW` + `LOAD HELLO` + `RUN` (o programa volta do disco e executa). `PR#0` aceito sem erro. `BLOAD` de arquivo SYS dá `FILE TYPE MISMATCH`, como deve ser.

## Pendências

- Referências restantes: `LDA $C081`, strobes `$C000/$C010`, tabela de dispositivos, ID de máquina ($FBB3), texto do QUIT.
- Renomear mensagens para TKProdos onde couber (mantendo o arquivo `PRODOS`).
- BLOAD/BRUN/PR# e leitura/gravação de arquivos.
- Gravação: validada só no emulador; falta hardware real.
- Teste em hardware real e modelo 128K.
