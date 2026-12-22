# TKProdos – Porte do ProDOS 2.4.3 para o TK2000 (rota 64K) – v1.20

## v1.29 (22/12/2026): duas correções achadas no TK2000 real

- **Situação da v1.28:** o Bitsy Bye rodou num TK2000 real de 64K, com boot direto do disco de testes, e abriu pasta. As correções abaixo foram conferidas no simulador.
- **O prompt volta sozinho depois de `CAT` e dos outros comandos de disco.** O `BASIC.SYSTEM` devolvia "apagar" (`$88`) com a linha vazia. A ROM do Apple responde com um prompt novo; a do TK2000 só espera outra tecla. Agora ele devolve RETURN (`$8D`).
- **Bitsy Bye v1.02:** ao entrar numa pasta, a tela era limpa com o vídeo ainda invertido e ficava branca. Corrigido.

## v1.28 (22/12/2026): Bitsy Bye, `BYE` e `STARTUP`

- **Bitsy Bye do TK2000 (v1.01).** O original escreve na tela de texto do Apple (`$0400`), usa instruções do 65C02 e caía no monitor. O novo é código próprio, com o mesmo modo de usar. Entra com `BYE` ou `-QUIT.SYSTEM`.
- **Teclas.** Seta para cima/baixo: escolher (repete se ficar presa). RETURN: abrir. Esquerda: voltar uma pasta. Direita: outro disco. Letra: pula para o próximo arquivo que começa com ela.
- **O que abre.** Pastas; SYS direto; BAS e BIN pelo `BASIC.SYSTEM` da raiz do mesmo volume. Outros tipos: bipe.
- **Onde fica.** 768 bytes em `$C400` e 128 em `$D980` (lugar do original), mais 699 em `$C700`, trazidos de dois blocos novos no fim do arquivo `PRODOS`. Roda em `$1000-$163A`.
- **Programas SYS para o TK2000.** O Bitsy Bye carrega o programa com a página 2 de vídeo na tela. O programa precisa fazer `LDA $C054` para voltar à página 1.
- **`STARTUP` corrigido.** O `BASIC.SYSTEM` põe o nome do programa inicial no buffer `$0200` junto com o prompt. A ROM do TK2000 limpa esse buffer logo depois do prompt, e o nome sumia. Agora ele é posto na primeira leitura de tecla. Vale para o `STARTUP` e para o programa escolhido no Bitsy Bye.
- **Dois discos com o mesmo nome de volume:** o ProDOS só enxerga um. Por isso o disco de testes se chama `/TESTE.BYE`.
- **Disco de testes.** `TKProdos_v1.29_BitsyBye.po/.dsk` entra direto no Bitsy Bye. Feito com `patch_prodos_v1.29.py ORIGEM.po DESTINO.po bye`, mais `OLA` e `PASTA` criados no simulador.

### Os utilitários do disco original no TK2000

| Programa | Resultado no simulador |
|---|---|
| MAKE.SMALL.P8 | Roda. O PRODOS reduzido que ele cria não foi testado. |
| README | Só texto; falta um leitor. |
| VIEW.README | Fica com a tela vazia: carrega o texto em `$2000`, que é a tela do TK2000. |
| BITSY.BOOT, COPYIIPLUS.8.4, UNSHRINK, FASTDSK.SYSTEM, MINIBAS | Caem no monitor. |
| CAT.DOCTOR | Trava. |
| BLOCKWARDEN, MR.FIXIT.Y2K | Mostram um pedaço de mensagem e desistem. |
| CD.EXT, FASTDSK | Não testados. |

Motivos: são carregados em `$2000` (a tela do TK2000), leem o teclado em `$C000`, escrevem em `$0400`, chamam rotinas da ROM do Apple e usam 80 colunas ou language card.

## v1.27 (22/12/2026): volumes de até 32 MB, relógio e dois volumes ao mesmo tempo

**Situação:** rodou num **TK2000 real de 64K** em 22/12/2026, com boot direto de um volume de 32 MB, `CAT` e `SAVE`. Os dois volumes ao mesmo tempo e os comandos em programas foram testados só no simulador. Precisa da placa MasterEMU com firmware v1.53. Sem a placa, funciona como antes, com o Disk II.

- **Volumes da placa.** Aparecem como slot 7, drives 1 e 2: `CAT,S7` ou `PREFIX /TKHD`. Até 65.535 blocos (32 MB) cada.
- **Como funciona.** Escrever `$7C` em `$C09B` troca o Disk II pelos registradores de bloco da placa, no mesmo endereço; `$80` devolve. O PRODOS reconhece a placa lendo `$4D` em `$C09A`, duas vezes. Nesses endereços, um Disk II de verdade só escolhe o drive 2 e volta ao drive 1.
- **Driver.** Roda em `$C200`, na RAM livre sob a ROM do TK2000. Fica no último bloco do arquivo `PRODOS`, que no original era esparso (só zeros).
- **Boot direto do volume.** A ROM de boot da placa mostra a abertura, acha o arquivo `PRODOS` no volume 1, carrega e salta. No simulador, o prompt aparece em cerca de 4 segundos.
- **Relógio.** Os arquivos passam a ter data e hora, com o horário da placa.
- **Defeito antigo corrigido.** As rotinas que guardam `$46-$49` ficavam em `$D900`, que é a tabela de volumes do ProDOS (4 vagas de 32 bytes). Com dois volumes no ar, a tabela passava por cima delas e o sistema caía. Agora ficam em `$C300`.

Fontes: `porte/volume_v1.27.s` e `porte/faz_volume_v1.01.py`, que cria um volume de até 32 MB a partir de um disco de 140 KB.

## v1.26 (21/12/2026)

**Situação:** testada no simulador; falta testar no TK2000 real. Corrige quatro defeitos antigos, todos ligados a comandos de disco **dentro de programas**:

- **`RUN` mostrava `#10 OI`, e `PRINT CHR$(4);"CAT"` só imprimia o texto.** O BASIC.SYSTEM deixa o rastreio do BASIC ligado para ver cada comando antes de ele rodar, e esconde o `#10` conferindo na pilha de onde ele veio. Procurava o endereço do Apple (`$D812`); no TK2000 é `$CB2C`.
- **Texto lido do disco saía com palavras trocadas** (`/PRODOS.2.4.3/` virava `/PROPRINTOS.2.TEXT.3/`). Sem o bit 7, os códigos `$1E-$45` são teclas de palavra no TK2000. Agora o bit 7 é ligado antes de a linha ir para o `INPUT`.
- **`OPEN` dentro de um programa travava.** A partida a frio do TK2000 deixa HIMEM em `$96FF`, e a limpeza de memória do BASIC.SYSTEM só termina com uma página inteira (`$9600`). Corrigido na carga.
- **`SOUND`** tem no TK2000 o código do `FLASH` do Apple, que o BASIC.SYSTEM tratava de modo especial. Agora é um comando comum.

Também saíram dois testes de Control-C que liam `$C000` como teclado do Apple.

**Testes no simulador:** `RUN`, `TRACE`/`NOTRACE`, `SOUND`, `INPUT`, `ONERR`, e em programas `PREFIX`, `CAT`, `CATALOG`, `OPEN`/`WRITE`/`READ`/`CLOSE`, `RUN`, `BSAVE`, `BLOAD`, `DELETE`.

## v1.23 a v1.25 (21/12/2026)

A v1.24 e a v1.25 só mudam o texto da abertura: linha "DEZ/2026 - TABAJARA LABS" e o aviso "(IGNORE EVENTUAIS PONTOS DE RUIDO NA TELA)".

**Situação:** a v1.25 rodou num **TK2000 real de 64K** (interface MasterEMU) em 21/12/2026: abertura limpa, `CAT` e `SAVE`. No simulador também passaram `LOAD`, `LIST` e `RUN`.

- **SETTXT:** `JSR $FB39` passou a `JSR $FB3B` (2 lugares no PRODOS, 1 no QUIT.SYSTEM). Em `$FB39` há dois `$FF`, que o 6502 real executa como uma instrução ilegal de 3 bytes, desalinhando o código. Emuladores que pulam o `$FF` não mostram o erro. Correção de **SASI / Phtomas**, no TK2000 físico (disco `TKProdos_v1.22_fb3b`).
- **Abertura limpa:** o texto do TK2000 é desenhado em `$2000-$3FFF`, onde o PRODOS e o BASIC.SYSTEM são carregados, e isso aparecia como lixo. Agora o bloco 0 lê o bloco 1 (vazio no original), que escreve a abertura, copia para a página 2 de vídeo (`$A000-$BFFF`) e a mostra (`$C055`). O carregador do BASIC.SYSTEM sai de cima da tela (vai para `$1000`, o corpo para `$5000`), devolve a abertura à página 1 (`$C054`) e só então se instala em `$9A00`. Fonte: `porte/abertura_v1.27.s`.
- **Teste de 80 colunas do Apple IIe** (PRODOS `$223B` e `$2253`): virou NOP, porque trocava a página de vídeo do TK2000.
- **`LDA #$15 / JSR COUT`** no BASIC.SYSTEM: virou NOP, porque escrevia `DIM` na tela.
- **Limites:** as linhas 6, 7, 14, 15, 22 e 23 mostram pontos da página global (`$BF00`) durante a carga; se o primeiro `.SYSTEM` do disco não for o BASIC.SYSTEM, a tela fica na página 2 (falta um `$C054` no programa).
- **`RUN` mostrando `#10 OI`:** resolvido na v1.26.

## Estado na v1.11 (histórico)

O ProDOS 2.4.3 (rota de 64K, sem a expansão de 128K) **dá boot no emulador do TK2000**, chega ao prompt do BASIC.SYSTEM e executa `CAT`/`CATALOG` listando o volume inteiro. Falta testar em hardware real (o autor não tem interface de disco) e fechar os itens pendentes no final.

Script de patch atual: `porte/patch_prodos_v1.27.py ORIGEM.po DESTINO.po` (cumulativo; o original nunca é alterado).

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
