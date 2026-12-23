# TKProdos — ProDOS 8 2.4.3 para o Microdigital TK2000

> ## ⚠️ PROJETO EXPERIMENTAL
>
> **O TKProdos é um trabalho em andamento.** Em 21 e 22/12/2026 ele rodou num **TK2000 real de 64 KB** com emulador de Disk II:
> boot, `CAT`, `SAVE` e, na v1.28, o **Bitsy Bye** novo. As duas correções da v1.29 foram conferidas só no simulador. O restante foi
> verificado **somente em simulador**, e nada foi testado com uma unidade de disquete de verdade.
>
> - Não use em disquetes ou discos com dados que você não possa perder.
> - Use sempre **cópias** das suas imagens. O patcher nunca altera o arquivo de origem.
> - Relatos de teste em máquina real (com sucesso **ou** com falha) são muito bem-vindos — veja
>   [Como ajudar](#14-como-ajudar-testes-em-hardware-real).

**TKProdos** é o nome oficial do porte do **ProDOS 8 versão 2.4.3** (o ProDOS "atual", mantido por John Brooks)
para o **TK2000 / TK2000 II** da Microdigital, um clone brasileiro do Apple II+ que, apesar da aparência, **não é
compatível com o Apple II+ no nível do hardware**. O porte é feito por **remendos binários** (patches) aplicados
a uma imagem de disco original do ProDOS 2.4.3, sem usar código-fonte do ProDOS e sem trocar nenhum chip da placa
original do TK2000: o ProDOS roda na RAM plana de 64 KB, **sem usar a expansão de 128 KB**.

Este repositório contém:

- o **patcher** (`patcher/patch_prodos_v1.29.py`), que transforma uma imagem `.po` original do ProDOS 2.4.3 em
  uma imagem TKProdos;
- a **documentação completa** de como o porte foi feito, o que cada remendo faz e por quê
  (este README e `docs/`);
- **aplicativos prontos** para o TK2000 em [`aplicativos/`](aplicativos/LEIA-ME.md): o gerenciador de discos
  [COPY2TK2000](https://github.com/TabajaraLabs/COPY2TK2000) e o
  [MemTest](https://github.com/TabajaraLabs/TK2000-MemTest);
- o registro das descobertas técnicas (inclusive os becos sem saída), para que o trabalho possa ser
  conferido, reproduzido e continuado.

**Imagens e ROMs incluídas (por decisão e sob responsabilidade do mantenedor):** a pasta `imagens/` traz a
`ProDOS_2_4_3.po` original e a `TKProdos_v1.29` já remendada, em `.po` e `.dsk`; a pasta `roms/` traz a ROM do TK2000
(`TK2000-I-II.rom`) e a ROM P5 do Disk II (`DISKII_P5_341-0027.bin`), usadas nos testes do emulador; `telas/` tem
capturas de tela do emulador. Esses arquivos pertencem a seus respectivos titulares (Apple, Microdigital) e
**não** estão cobertos por nenhuma licença deste projeto — veja [§17](#17-licença-direitos-e-créditos). O ProDOS
2.4.3 também pode ser baixado do site oficial em <https://prodos8.com/releases/prodos-243/>.

---

## Sumário

1. [Estado atual do projeto](#1-estado-atual-do-projeto)
2. [Contexto: por que o ProDOS no TK2000 é um problema interessante](#2-contexto-por-que-o-prodos-no-tk2000-é-um-problema-interessante)
3. [Visão geral da solução](#3-visão-geral-da-solução)
4. [Requisitos](#4-requisitos)
5. [Como usar](#5-como-usar)
6. [Como o TKProdos foi criado (história técnica)](#6-como-o-tkprodos-foi-criado-história-técnica)
7. [Catálogo completo dos remendos](#7-catálogo-completo-dos-remendos)
8. [Mapa de memória do TKProdos](#8-mapa-de-memória-do-tkprodos)
9. [Bugs de emulador encontrados e corrigidos no caminho](#9-bugs-de-emulador-encontrados-e-corrigidos-no-caminho)
10. [Ferramentas de depuração usadas](#10-ferramentas-de-depuração-usadas)
11. [O que foi testado (e o que não foi)](#11-o-que-foi-testado-e-o-que-não-foi)
12. [Limitações e problemas conhecidos](#12-limitações-e-problemas-conhecidos)
13. [Roteiro (o que falta fazer)](#13-roteiro-o-que-falta-fazer)
14. [Como ajudar (testes em hardware real)](#14-como-ajudar-testes-em-hardware-real)
15. [Estrutura do repositório](#15-estrutura-do-repositório)
16. [Histórico de versões do patcher](#16-histórico-de-versões-do-patcher)
17. [Licença, direitos e créditos](#17-licença-direitos-e-créditos)
18. [Glossário](#18-glossário)

---

## 1. Estado atual do projeto

| Item | Situação |
|---|---|
| Boot do TKProdos a partir de disco (Disk II) | ✅ no emulador · ✅ TK2000 real de 64 KB (v1.25) |
| Prompt do BASIC.SYSTEM (`>`) | ✅ no emulador · ✅ TK2000 real |
| `CATALOG` / `CAT` (blocos, datas, tamanhos corretos) | ✅ no emulador · ✅ `CAT` no TK2000 real |
| `PREFIX` | ✅ no emulador |
| `BLOAD` de arquivo BIN | ✅ no emulador |
| `BSAVE` (criar e gravar arquivo) | ✅ no emulador (depende da correção do emulador, ver §9) · ❓ hardware real |
| `SAVE` / `NEW` / `LOAD` / `RUN` de programa BASIC | ✅ no emulador · ✅ `SAVE` no TK2000 real |
| Comandos de disco em programas (`PRINT CHR$(4)`), arquivos de texto | ✅ no simulador (v1.26) · ❓ TK2000 real |
| `BRUN` (programa em linguagem de máquina) | ✅ no emulador (testado com um programa de 1 byte, `RTS`) |
| `PR#0` | ⚠️ aceito sem erro; efeito na tela não conferido |
| Programas `.SYSTEM` de Apple II (Copy II Plus, etc.) | ❌ quase todos falham no simulador (ver `docs/`) |
| `BYE` e Bitsy Bye próprio do TK2000 | ✅ no simulador · ✅ TK2000 real (v1.28) |
| `STARTUP` na partida | ✅ no simulador (v1.28) |
| Gravação de disco em hardware real | ✅ `SAVE`, com emulador de Disk II · ❌ disquete de verdade |
| Uso da expansão de 128 KB | 🚫 de propósito não usado (rota de 64 KB) |
| Teclado e vídeo em 80 colunas, relógio, mouse, interrupções | ❌ não tratados |

Legenda: ✅ verificado em emulador · ⚠️ parcialmente verificado · ❌ não verificado · 🚫 fora do escopo

**Versão atual do patcher:** `v1.29` (Bitsy Bye do TK2000, `BYE` e `STARTUP`, ver [§6.20](#620-bitsy-bye-bye-e-startup-v128-e-v129)). As versões anteriores ficam em `patcher/arquivo/` e `imagens/arquivo/`.

---

## 2. Contexto: por que o ProDOS no TK2000 é um problema interessante

### 2.1 O que é o TK2000

O **TK2000** (Microdigital, Brasil, 1984) é um microcomputador baseado no **6502**, vendido como "compatível
com o Apple II+". Internamente ele descende do **MPF-II** (Multitech/Acer, Taiwan), que por sua vez é um clone
do Apple II+. Características relevantes para este porte:

- **64 KB de RAM plana** (não existe "language card").
- **16 KB de ROM** (`$C000–$FFFF`), contendo o BASIC (Applesoft-like, com mensagens em português) e o monitor.
- **Uma chave de hardware** que liga/desliga a ROM:
  - `$C05A` → ROM (e I/O) visíveis em `$C100–$FFFF`;
  - `$C05B` → RAM visível em `$C100–$FFFF`.
- **Vídeo de texto desenhado por software** na página de gráficos `HGR 1` (`$2000–$3FFF`): a ROM desenha cada
  caractere (8 linhas de varredura por linha de texto) direto nessa área. **Não existe tela de texto em
  `$0400`** como no Apple II.
- **Teclado em matriz**, lido por varredura (a ROM escreve uma máscara de linha em `$C000` e lê o resultado).
- **Interface de disco Disk II** em cartão no slot 1 (a ROM de boot P5, `341-0027`, ocupa `$C100`).
- **Expansão opcional de 128 KB** (não usada neste projeto).

### 2.2 O que o ProDOS espera de um Apple II+

O ProDOS 8 foi projetado para o Apple II com **64 KB e language card**. Isso significa que ele conta com:

1. **Language card** (`$C080–$C08F`): 16 KB de RAM extra em `$D000–$FFFF`, com **dois bancos** em
   `$D000–$DFFF` e uma chave para escolher entre ROM e essa RAM. É lá que o kernel do ProDOS (o MLI) mora.
2. **ROM do Apple II+** em endereços conhecidos (Applesoft, monitor) — o `BASIC.SYSTEM` chama rotinas do
   Applesoft e do monitor por endereço.
3. **Tela de texto** em `$0400`, teclado por strobe em `$C000/$C010`.
4. **Identificação de máquina** pelo byte `$FBB3` e por assinaturas nas ROMs de slot (`$Cn01/$Cn03/$Cn05`).
5. **Slots de expansão** com ROM própria em `$Cn00`.

### 2.3 Onde o TK2000 diverge (os "pontos de atrito")

| # | Apple II+ com language card | TK2000 | Consequência |
|---|---|---|---|
| 1 | Chave ROM/RAM em `$C080–$C08B` | Chave em `$C05A/$C05B` | Todo acesso a `$C08x` precisa ser reescrito |
| 2 | Dois bancos de RAM em `$D000` | RAM plana, banco único | Kernel e imagem de QUIT precisam ser realocados; marcas de banco corrompem dados |
| 3 | Applesoft em endereços do Apple II+ | Applesoft/monitor da ROM do TK2000 em outros endereços | Todas as chamadas do `BASIC.SYSTEM` à ROM precisam ser reapontadas |
| 4 | ID de máquina `$FBB3 = $EA` | `$FBB3 = $98` | Detecção de máquina diferente |
| 5 | Texto em `$0400` | Texto desenhado em `$2000–$3FFF` | O texto "come" a memória onde o ProDOS carrega |
| 6 | Prompt do Applesoft `]` | Prompt do TK2000 `>` | O `BASIC.SYSTEM` reconhece o prompt para ligar seus ganchos |
| 7 | Teclado por strobe `$C000/$C010` | Teclado em matriz varrido por software | O gancho de entrada precisa chamar a rotina certa da ROM |
| 8 | Página zero livre para o MLI usar | Páginas zero `$46–$49` guardam o estado do vídeo | O MLI estraga o vídeo a cada chamada |

Cada um desses pontos virou um ou mais remendos, descritos em [§7](#7-catálogo-completo-dos-remendos).

---

## 3. Visão geral da solução

O porte é uma **transformação de uma imagem de disco** (`.po`, 143.360 bytes, 280 blocos de 512 bytes, ordem
ProDOS). O patcher:

1. copia a imagem de origem para um arquivo de destino (a origem **nunca** é alterada);
2. localiza os arquivos `PRODOS`, `BASIC.SYSTEM` e `QUIT.SYSTEM` navegando no diretório do volume;
3. aplica uma lista de remendos, cada um com **bytes esperados** e **bytes novos**. Se os bytes esperados não
   baterem, o patcher **aborta** — isso garante que ele só aplica na imagem exata do ProDOS 2.4.3 e que um erro
   de endereço não corrompa silenciosamente nada;
4. troca de lugar as entradas `QUIT.SYSTEM` e `BASIC.SYSTEM` no diretório, para que o `BASIC.SYSTEM` seja o
   primeiro programa `.SYSTEM` (é ele que o ProDOS executa depois do boot).

O nome interno do arquivo `PRODOS` **não** foi alterado: o boot procura exatamente por esse nome. O nome
**TKProdos** aparece na mensagem de erro do kernel e no nome da imagem gerada.

### Rota de 64 KB (por que não usar os 128 KB)

Havia duas rotas possíveis: usar a expansão de 128 KB do TK2000 como se fosse um "language card" grande, ou
rodar tudo na RAM plana de 64 KB. Escolheu-se a **segunda**, porque:

- nem todo TK2000 tem a expansão;
- a rota de 64 KB exige menos remendos e menos hardware;
- o kernel do ProDOS (≈ 16 KB) cabe em `$D000–$FFFF` quando a chave `$C05B` deixa a RAM visível.

O preço é que, enquanto a ROM do TK2000 precisa estar visível (para o BASIC e para desenhar texto), o kernel
fica coberto por ela; por isso o MLI **liga a RAM** (`$C05B`) ao entrar e **religa a ROM** (`$C05A`) ao sair.
É exatamente isso que o par de remendos `$C082/$C083/$C08B → $C05A/$C05B` faz.

---

## 4. Requisitos

**Para gerar a imagem:**

- Python 3 (sem dependências externas).
- A imagem original **`ProDOS_2_4_3.po`** (143.360 bytes). Obtenha em
  <https://prodos8.com/releases/prodos-243/> (o patcher confere os bytes e aborta se a imagem for outra).

**Para testar (opcional, recomendado antes de gravar em disquete):**

- O emulador de TK2000 do fork <https://github.com/TabajaraLabs/tk2000> (branch `disk2-ram128-headless`),
  baseado no emulador de Fábio Belavenuto (FBLabs, GPL).
- A **ROM do TK2000** (16 KB) e a **ROM P5 da interface Disk II** (`341-0027`). **Elas não são distribuídas**
  com este projeto nem com o emulador; você precisa ter as suas.

**Para usar em hardware real (por sua conta e risco):**

- Um TK2000 com **interface de disco Disk II** (cartão no slot 1 com a ROM P5) e uma unidade de disco.
- Um meio de levar a imagem `.po` para um disquete de 5¼" (por exemplo, um emulador/gravador de Disk II ou
  uma ferramenta de transferência que você já use).

---

## 5. Como usar

### 5.1 Gerar a imagem TKProdos

```bash
# 1) baixe ProDOS_2_4_3.po de https://prodos8.com/releases/prodos-243/
# 2) gere a imagem (ordem: ORIGEM  DESTINO)
python3 patcher/patch_prodos_v1.29.py ProDOS_2_4_3.po TKProdos.po
```

A saída lista cada remendo aplicado (`ok ENDEREÇO descrição`). Se algum remendo não encontrar os bytes
esperados, o script termina com uma mensagem como `remendo XXXX: esperado …, achei …` e **não gera** uma imagem
parcial confiável — nesse caso a imagem de origem não é a 2.4.3 original.

Para conferir que você obteve a mesma imagem que foi testada no emulador, o resultado é determinístico
(ver `docs/`).

### 5.1.1 Formato `.dsk` (ordem de setores DOS 3.3)

Algumas ferramentas e emuladores de Disk II (inclusive o portal/gravador usado com o TK2000) só aceitam `.dsk`.
A imagem `imagens/TKProdos_v1.29.dsk` é **exatamente a mesma imagem** em ordem de setores DOS 3.3 (o conteúdo não
muda, só a ordem dos 16 setores de cada trilha). Para gerar você mesmo:

```bash
python3 patcher/po2dsk.py TKProdos.po TKProdos.dsk    # .po -> .dsk (e .dsk -> .po, pela extensão da origem)
```

Conferências feitas: a conversão ida-e-volta devolve o `.po` idêntico, e o emulador dá boot idêntico (mesmos
ciclos e mesmo estado final) com o `.po` e com o `.dsk`.

### 5.2 Testar no emulador (recomendado)

Compile o emulador do fork (há uma versão sem janela, `tk2000cli`, em `headless/`) e rode:

```bash
./tk2000cli --disk-rom "ROM_P5_341-0027.bin" --disk1 TKProdos.po \
            --run-ms 75000 --type 'CATALOG\r' --run-ms 50000 --screen
```

Observações importantes sobre o emulador:

- O boot do TKProdos leva **≈ 50 s de tempo emulado**. Só digite depois de ≈ 70 s; teclas digitadas antes
  disso se perdem.
- Use `--run-ms` fixo (a opção `--run-until` não é confiável nesse cenário).
- O `--type` conhece as letras, os dígitos e os símbolos `! " # $ % & ' ( ) * + - = ; ^ @ / : ? , .`.
- A opção `--screen` mostra o que passou pela rotina de saída da ROM; **caracteres aparecem duplicados nessa
  listagem** — isso é um artefato do console do emulador (a rotina de saída é chamada duas vezes por causa do
  gancho do BASIC.SYSTEM); no vídeo real o caractere é desenhado uma vez.

### 5.3 Primeiros comandos

Depois do boot você deve ver o prompt `>` do TKProdos. Alguns comandos para experimentar:

```
CATALOG
PREFIX
10 PRINT "OLA TKPRODOS"
SAVE HELLO
NEW
LOAD HELLO
RUN
```

### 5.4 Em hardware real

Ver [§14](#14-como-ajudar-testes-em-hardware-real). Em resumo: grave a imagem num disquete (ou num emulador de
Disk II), dê boot pela interface de disco do TK2000 e compare com o que está descrito aqui. **Comece sempre
por um disco descartável.**

---

## 6. Como o TKProdos foi criado (história técnica)

Esta seção conta o caminho completo, incluindo as dúvidas, as suposições que se mostraram erradas e os
becos sem saída. O objetivo é que alguém consiga **conferir** cada decisão.

### 6.1 Pergunta inicial e estudo de viabilidade (10/12/2026)

A pergunta original foi avaliar a possibilidade de portar o ProDOS do Apple II+ para o TK2000: usando o
**ProDOS antigo (1.x)**, que roda no Apple II+ com 64 KB, ou o **ProDOS atual (2.4.3)**, possivelmente com a
expansão de 128 KB se necessário. O estudo de viabilidade (`docs/Viabilidade_ProDOS_TK2000_v1.06.*`) concluiu:

- **É viável.** O TK2000 tem RAM plana de 64 KB e uma chave de ROM, o que equivale funcionalmente a um Apple II+
  com language card.
- **A expansão de 128 KB não é necessária.**
- O ProDOS 2.4.3 **roda em Apple II+** (confirmado pelo site oficial), então é um bom candidato ao porte —
  melhor que o 1.x.
- O **fonte do ProDOS 2.4.x não é público** (apenas o do 2.0.3 está no GitHub), então o porte tem que ser por
  **remendo binário**, não por recompilação.

O estudo listou as estratégias possíveis (ProDOS 1.x; 2.4.3 remendado; language card por hardware numa placa
nova; núcleo "p8fs"; uso dos 128 KB) e recomendou o remendo binário do 2.4.3 sobre a placa original como
primeiro passo.

### 6.2 Decisão: rota de 64 KB

O autor optou pela **rota que permite usar apenas 64 KB**. Desde então, todo o trabalho assume RAM plana e a
chave `$C05A/$C05B`.

### 6.3 Ferramenta de teste: o emulador do Fábio

Testar um sistema de disco só com a máquina real exigiria interface de disco e um ciclo lento de gravar
disquetes. Em vez disso, adotou-se o **emulador de TK2000 do Fábio Belavenuto (FBLabs, 2024, GPL)**. Ele não
tinha disco. Foi feito um **fork** (<https://github.com/TabajaraLabs/tk2000>) e acrescentado:

- **troca ROM/RAM** em `$C05A/$C05B`;
- **Disk II** (emulação por nibbles, com a ROM P5 do slot 1; leitura e gravação);
- **expansão de 128 KB** (experimental);
- uma **versão sem janela** (`tk2000cli`) com opções de depuração (ver [§10](#10-ferramentas-de-depuração-usadas))
  para executar testes de forma automática e reproduzível.

> O Fábio faleceu; o emulador dele foi a base indispensável para este trabalho e os créditos dele foram
> mantidos integralmente.

### 6.4 Primeiro remendo e primeiros resultados

O primeiro teste mostrou o boot do ProDOS chegando ao loader, mas o texto aparecia como ruído. O primeiro
remendo conceitual foi o do **HOME**: o carregador do `PRODOS` chamava a rotina de limpar tela do Apple II+
(`JSR $FC58`). No TK2000 o texto é desenhado em `$2000–$3FFF` — **exatamente onde o `PRODOS` é carregado** —
então o HOME apagava o próprio carregador. Virou NOP.

### 6.5 A chave de ROM/RAM

O kernel do ProDOS troca entre ROM e a RAM do language card por acessos a `$C082`, `$C083` e `$C08B`. O
patcher varre **o arquivo inteiro** (carregador e kernel relocado) procurando `LDA/STA/BIT` absolutos nesses
endereços e os troca por `$C05A` (ROM) e `$C05B` (RAM). Também troca `JSR $FB2F` (INIT do Apple II+) por
`JSR $FB3B` (SETTXT do TK2000), porque `$FB2F` no TK2000 cai no meio de outra rotina. (Até a v1.22 era `$FB39`,
errado: ver [§6.16](#616-o-settxt-errado-no-tk2000-físico).)

### 6.6 A imagem do QUIT e os "dois bancos" de `$D000`

No Apple II+, o ProDOS guarda a imagem de QUIT (768 bytes) no **banco 2** de `$D000`. Na RAM plana do TK2000 só
há um banco, e `$D100–$D3FF` pertence ao kernel. A imagem foi **realocada para `$C400–$C6FF`** (RAM livre
quando a chave está em `$C05B`), com três remendos: duas tabelas de carga e a rotina de cópia do QUIT.

### 6.7 BASIC.SYSTEM: traduzindo o BASIC e o monitor

O `BASIC.SYSTEM` chama rotinas do Applesoft e do monitor do Apple II+ **por endereço absoluto**. A tabela de
equivalências foi montada **alinhando as duas ROMs** (Apple II+ e TK2000) comparando instruções com os
operandos mascarados, o que gerou uma tabela de 13 chamadas reapontadas. Além disso:

- a verificação "há Applesoft?" (`LDA $E000`) e a partida a frio (`JMP $E000`) foram apontadas para
  `$C2D0`, a partida a frio do BASIC do TK2000 (`$C2D0 = JMP $E442`);
- o **prompt**: o Applesoft do Apple II+ mostra `]` e o do TK2000 mostra `>`. O `BASIC.SYSTEM` reconhece o
  prompt para instalar seus ganchos de entrada/saída (a "armadilha de primeira saída"). Cinco comparações com
  `$DD` (`]`) viraram `$BE` (`>`), e as seis comparações que reconheciam o prompt do **Integer BASIC** (que
  no Apple era `>`) foram trocadas para `$DD`, para que as duas não se confundam;
- o gancho de teclado: a rotina de leitura de tecla do Apple II+ tem um ponto de entrada interno em `$FD10`
  (depois de `LDY $24 / LDA ($28),Y`); na ROM do TK2000 o equivalente útil é `$FD0C` (`JMP ($38)`), então
  duas chamadas a `$FD10` foram trocadas por `$FD0C`.

### 6.8 O vetor de teclado quebrado (KSW)

A entrada de teclado não chegava ao BASIC.SYSTEM. A investigação mostrou que o vetor de teclado guardado pelo
BASIC.SYSTEM (`$38/$39`) ficava com `$FD1B` (+4 sobre o padrão do Apple II+) e, depois de um remendo, `$FD13`
— ambos apontando para o **meio** de código do TK2000. Isso causava **recursão** na rotina de teclado e
"vazamento" de pilha. O valor correto do TK2000 é **`$FD0F`** (`JMP $FB02`). O carregador foi remendado para
**fixar o KSW em `$FD0F`**, em vez de ler da tabela.

### 6.9 O MLI estraga o vídeo (a descoberta principal)

Com a digitação funcionando, `CAT` imprimia o cabeçalho `/PRODOS.2.4.3` e **travava** com um `BRK`. A
depuração (rastros de PCs, observação de bytes e comparação da página zero antes/depois de cada chamada MLI)
revelou:

- o **MLI usa `$3A–$4F` e `$BF` da página zero como rascunho e não restaura**;
- no TK2000, `$46–$49` guardam o **estado do vídeo**, e `$48` é o byte alto da base do texto (`$20`);
- depois da primeira chamada MLI, `$48` estava com lixo (`$D8`, `$04`, `$34`, `$00`…); como a ROM calcula o
  endereço do glifo com `$48`, as rotinas de desenho passaram a **escrever na pilha e na página zero**, o que
  derrubava o sistema.

**Solução:** duas rotinas pequenas que **guardam `$46–$49` na entrada do MLI e os repõem na saída**,
preservando A, X, Y e os flags. O ponto de entrada da página global (`$BF00` → `JMP $BFB7` → … `JMP $DE00`) e
a saída do kernel (`$DEA0: JMP $BFA0`) foram redirecionados para essas rotinas.

### 6.10 O texto em `$2000` e o carregador

Com `$48` corretamente preservado em `$20`, o motor de texto passou a **realmente desenhar em
`$2000–$3FFF`**, e isso expôs outro problema: o carregador do `BASIC.SYSTEM` (que também vive em
`$2000–$22FF`) chamava `JSR $FB2F` (INIT) e `JSR $FC58` (HOME), que apagavam o próprio carregador. Essas duas
chamadas viraram NOP. A inicialização também imprimia um *banner* que rolava a tela por cima do código; o
banner foi pulado (`LDA $2236` → `LDA #1`).

Resultado: o `CATALOG` completo passou a funcionar.

### 6.11 Blocos e datas zerados no `CATALOG`

A lista de arquivos aparecia, mas com **0 blocos, datas zeradas e tamanhos zerados**. A rotina de impressão
decimal do `BASIC.SYSTEM` divide por 10 com `ROL` em memória absoluta. O emulador calculava o *carry* de
saída de `ROL abs` (`$2E`) a partir de um valor já mascarado em 8 bits — sempre 0. **Era um bug do emulador
(herdado do código original)**, não do porte. Corrigido; os números passaram a sair certos.

### 6.12 Gravação: duas causas-raiz

`BSAVE` travava. Duas causas independentes, ambas no porte:

1. **As rotinas de guarda do §6.9 estavam em `$DA00`**, que é o **buffer do bitmap de volume** do ProDOS.
   A primeira gravação lê o bitmap e as sobrescrevia. Foram movidas para `$D900–$D93F` (variáveis em
   `$D940–$D944`), carregadas de um bloco de origem de 256 bytes colocado na **cauda zerada** do arquivo
   `PRODOS` (offset `$40E8`), que também leva a cópia dos 128 bytes originais do segmento `$D980`. (Na v1.27 mudaram de novo, para `$C300`: ver
   [§6.19](#619-rotinas-de-guarda-fora-da-tabela-de-volumes-v127).)
2. **`STA $D000` no início do `PRODOS`** (que grava a marca `$EE` do "banco 2" do language card) corrompia o
   primeiro byte do **driver do Disk II**, que na RAM plana do TK2000 está justamente em `$D000`. O `CLD`
   (`$D8`) virava `INC` (`$EE`), e o driver passava a executar `INC $BE20 / DEC $BD,X / STX $EAC0`, onde o
   `STX` sobrescrevia código do alocador de blocos. As leituras sobreviviam por sorte. Esse `STA` virou NOP.

### 6.13 Gravação no emulador

Mesmo com o MLI correto, o Disk II emulado gravava **setores com dados errados**. O emulador posicionava cada
nibble gravado em `ciclos/32`, e o jitter de ciclos da CPU emulada (que não soma penalidades de cruzamento de
página) bagunçava a posição. Tentou-se corrigir a CPU para somar essas penalidades — **isso quebrou o boot**
(a leitura emulada dependia da temporização antiga) e foi **revertido**. A solução adotada foi no Disk II:
nibbles de uma gravação contínua (a menos de 64 ciclos um do outro) são colocados **em sequência**. Depois
disso, `BSAVE` e `SAVE` funcionaram.

### 6.14 Nome TKProdos

O nome oficial do porte é **TKProdos**. Onde foi possível sem arriscar o código, o nome foi aplicado: a
mensagem de erro do kernel `ProDOS Error = $` virou `TKProdos Err = $` (mesmo comprimento: 16 caracteres,
por isso é seguro). O banner "PRODOS BASIC 1.7" está desligado pelo remendo do §6.10, e o arquivo `PRODOS`
mantém o nome por exigência do boot.

### 6.15 Lixo na tela após o boot (v1.22)

**Relato (hardware real, 18/12/2026):** o porte funcionou, mas a tela ficou cheia de "lixo" colorido.

**Causa (reproduzida no emulador olhando o vídeo, `tk2000cli --screen`):** o texto do TK2000 é desenhado na página
gráfica `$2000–$3FFF`, que é exatamente onde o `PRODOS` e o `BASIC.SYSTEM` foram carregados do disco. No Apple II+ o
texto fica em `$0400` e nada precisa ser limpo em `$2000`; aqui, os remendos da §6.10 tiraram os `HOME` do carregador
(eles apagavam o próprio carregador) e **nada mais limpava a tela**: o código e os dados do boot ficavam à mostra
como pontos coloridos. (Nos testes anteriores eu só olhava o texto do console do emulador, que não mostra isso.)
Ao rolar a tela com alguns `CATALOG`, o lixo ia sumindo, o que confirma a causa.

**Por que não bastava um `HOME`:** o carregador em `$2000–$23FF` ainda é usado **depois** da partida a frio do
BASIC. O gancho de saída (`$20D4`) espera o primeiro `>` para instalar os ganchos definitivos, e o gancho de teclado
(`$2209`) injeta um RETURN na primeira leitura de tecla. Um `HOME` antes disso derruba o sistema (testado: tela
preta e laço de `BRK`).

**Solução (v1.22):** o bloco do banner, que é código morto desde a v1.18, passa a copiar para `$0300` (página 3,
livre no TK2000) uma rotina de 14 bytes: `TXA PHA TYA PHA JSR $FC58 PLA TAY PLA TAX LDA #$8D RTS`. O fim do gancho
de teclado `$2209` (`LDA #$8D / RTS`) vira `JMP $0300`. Assim, na primeira leitura de tecla, depois que o carregador
cumpriu seu papel, a tela é apagada (HOME da ROM) e tudo volta como antes, com A=`$8D`, X e Y preservados.

**Teste (emulador):** tela limpa no primeiro prompt (`telas/tela_v1.22_a.png`); depois de dois `CAT` que rolam a
tela, `PRINT 6*7` responde `42` (`telas/tela_v1.22_b.png`). Antes: `telas/tela_boot_lixo_v1.01.png`.

**Limitações novas:** a página 3 (`$0300–$030D`) passa a ser usada no boot; e os caminhos que reentram no
carregador depois do boot (`JMP $20A8`, usado por comandos que reinicializam o BASIC) dependem de código que agora
é apagado — não foram testados.

### 6.16 O SETTXT errado no TK2000 físico

A v1.22 rodava no emulador, mas falhava no TK2000 físico. **SASI / Phtomas** achou a causa e corrigiu três bytes:
`JSR $FB39` passou a `JSR $FB3B`, em dois pontos do `PRODOS` e um do `QUIT.SYSTEM`.

Na ROM do TK2000, a rotina SETTXT começa em `$FB3B`; os dois bytes antes dela são `$FF $FF`. O 6502 real executa
`$FF` como uma instrução ilegal de 3 bytes (`ISB abs,X`), que engole o primeiro byte da rotina e desalinha tudo o
que vem depois. Emuladores que tratam `$FF` como "não faz nada" pulam os dois bytes e escondem o erro.

Com a correção, o TKProdos subiu num TK2000 de 64 KB em 21/12/2026.

### 6.17 Abertura limpa (v1.23 a v1.25)

A v1.22 limpava a tela no fim, mas durante a carga o lixo continuava aparecendo: os programas são carregados em
`$2000–$3FFF`, que é a própria tela. A solução usa a **página 2 de vídeo** do TK2000 (`$A000–$BFFF`, `$C055`):

1. o bloco 0 lê o bloco 1 (vazio no disco original) em `$1400` e o executa;
2. ele escreve a abertura, copia a tela para a página 2 e a mostra. A carga segue escondida na página 1;
3. o carregador do `BASIC.SYSTEM` sai de cima da tela (vai para `$1000`, e o corpo do programa para `$5000`), copia a
   abertura de volta para a página 1, volta para ela (`$C054`) e só então se instala em `$9A00`, que faz parte da
   página 2;
4. no primeiro prompt a tela é limpa, como na v1.22.

Dois acertos vieram junto: o teste de 80 colunas do Apple IIe no `PRODOS` (`STA $C055` / `STA $C054`) trocava a página
de vídeo e virou NOP; e o `LDA #$15 / JSR COUT` do `BASIC.SYSTEM`, que no Apple desliga as 80 colunas, escrevia `DIM`
na tela e também virou NOP. O fonte está em `patcher/abertura_v1.29.s` (ca65, com `patcher/abertura.cfg`), e a tela em
`telas/abertura_v1.25.png`.

### 6.18 Comandos de disco dentro de programas (v1.26)

Até a v1.25, comandos digitados funcionavam, mas dentro de um programa não. Eram quatro defeitos:

- **Rastreio.** O `BASIC.SYSTEM` deixa o rastreio do BASIC ligado (`$F2`) para ver cada comando antes de ele rodar, e
  esconde o `#10` conferindo na pilha de onde ele veio. Procurava o endereço do Apple (`$D812`); no TK2000 é `$CB2C`.
  Por isso `RUN` mostrava `#10 OI`, e `PRINT CHR$(4);"CAT"` só imprimia o texto.
- **Texto lido do disco.** O `BASIC.SYSTEM` entrega a linha em `$0200` sem o bit 7. No TK2000, os códigos `$1E–$45` sem o
  bit 7 são teclas de palavra: `D` virava `PRINT`, `4` virava `TEXT`. Uma rotina nova liga o bit 7. Ela ocupa dois testes
  de Control-C que liam `$C000` como o teclado do Apple.
- **`OPEN` travava.** A partida a frio do TK2000 deixa HIMEM em `$96FF`, e a limpeza de memória do `BASIC.SYSTEM` só termina
  com uma página inteira (`$9600`). O carregador agora acerta `$73` e `$6F`.
- **`SOUND`** tem no TK2000 o código do `FLASH` do Apple, que recebia tratamento especial. Agora é um comando comum.

### 6.19 Rotinas de guarda fora da tabela de volumes (v1.27)

As rotinas que guardam `$46–$49` ficavam em `$D900`, que é a **tabela de volumes** do ProDOS (4 vagas de 32 bytes). Com mais volumes
no ar, a tabela passava por cima delas e o sistema caía. Agora ficam em `$C300`. A v1.27 também traz código reservado para uso
futuro, que não muda nada num Disk II comum.

### 6.20 Bitsy Bye, `BYE` e `STARTUP` (v1.28 e v1.29)

- **Bitsy Bye do TK2000.** O original escreve na tela de texto do Apple (`$0400`), usa instruções do 65C02 e caía no monitor. O novo
  é código próprio (`patcher/bye_v1.02.s`), com o mesmo modo de usar: setas escolhem, RETURN abre, esquerda volta uma pasta,
  direita troca de disco, letra procura. Entra com `BYE` ou `-QUIT.SYSTEM`.
- **`STARTUP`.** O nome do programa inicial ia para o buffer `$0200` junto com o prompt, e a ROM do TK2000 limpa esse buffer logo
  depois. Agora ele é posto na primeira leitura de tecla.
- **Prompt depois de `CAT` (v1.29).** O `BASIC.SYSTEM` devolvia "apagar" (`$88`) com a linha vazia; a ROM do TK2000 ficava esperando
  outra tecla. Agora devolve RETURN.
- **Tela branca ao abrir pasta no Bitsy Bye (v1.29).** A tela era limpa com o vídeo invertido.
- **Para quem escreve programas `SYS`:** faça `LDA $C054` no começo, para voltar à página 1 de vídeo.
- Para um disco que entra direto no Bitsy Bye: `patch_prodos_v1.29.py ORIGEM.po DESTINO.po bye`.

---

## 7. Catálogo completo dos remendos

Endereços de **carga** (o `PRODOS` carrega em `$2000`; o offset no arquivo é `endereço − $2000`).
`+XXXX` indica deslocamento dentro do arquivo indicado. O patcher confere os bytes antigos antes de escrever.

### 7.1 Arquivo `PRODOS`

| Endereço | Antes → Depois | Motivo |
|---|---|---|
| `$2631` | `20 58 FC` → `EA EA EA` | `JSR $FC58` (HOME) apagaria o carregador (texto em `$2000`) |
| `$219F` | `8D 00 D0` → `EA EA EA` | `STA $D000` corrompia o driver do Disk II (§6.12 item 2) |
| `$223B`, `$2253` | `8D 55 C0`, `8D 54 C0` → `EA EA EA` | (v1.23) teste de 80 colunas trocava a página de vídeo |
| varredura | `AD/8D/2C 82 C0` → `… 5A C0` | chave do language card → ROM+I/O do TK2000 |
| varredura | `AD/8D/2C 83 C0` e `… 8B C0` → `… 5B C0` | chave do language card → RAM do TK2000 |
| varredura | `20 2F FB` → `20 3B FB` | INIT do Apple II+ → SETTXT do TK2000 |
| `$2337`, `$2346` | `D1` → `C4` | tabelas de carga: destino da imagem do QUIT `$D100` → `$C400` |
| `$4EAB` | `D1` → `C4` | rotina de cópia do QUIT: origem `$D100` → `$C400` |
| `$215A` | `20 7B 26` → `20 40 62` | (v1.27) varredura de dispositivos + instalação das rotinas de guarda |
| `$2ECE` | `00 DE` → `00 C3` | página global: `JMP $DE00` → `JMP $C300` (entrada via rotina de guarda; `$D900` até a v1.26) |
| `$30A1` | `A0 BF` → `20 C3` | saída do MLI: `JMP $BFA0` → `JMP $C320` (rotina de reposição) |
| `$6200…` | bloco esparso → código novo | (v1.27) rotinas de guarda, instalação e código reservado |
| `$60A1` | `ProDOS Error = $` → `TKProdos Err = $` | nome oficial na mensagem de erro (mesmo tamanho) |

> Os valores com `…` indicam que há várias ocorrências ou blocos contíguos; a lista exata e atualizada é a
> saída do próprio patcher (`ok ENDEREÇO descrição`).

**As rotinas de guarda** (código novo escrito para este projeto):

```
entrada @ $C300:  STA $C344            ; guarda A
                  LDA $46  STA $C340   ; guarda $46..$49
                  LDA $47  STA $C341
                  LDA $48  STA $C342
                  LDA $49  STA $C343
                  LDA $C344            ; restaura A
                  JMP $DE00            ; entrada original do MLI
saída   @ $C320:  PHP  PHA
                  LDA $C340 STA $46    ; repõe $46..$49
                  LDA $C341 STA $47
                  LDA $C342 STA $48
                  LDA $C343 STA $49
                  PLA  PLP
                  JMP $BFA0            ; saída original (… PLA / RTI)
```

### 7.2 Arquivo `QUIT.SYSTEM`

| Deslocamento | Antes → Depois | Motivo |
|---|---|---|
| `+000D` | `2F FB` → `3B FB` | `JSR $FB2F` (INIT) → `JSR $FB3B` (SETTXT) |
| `+000F` | `20 58 FC` → `EA EA EA` | `JSR $FC58` (HOME) apagaria a página `$2000` onde ele próprio está |

### 7.3 Arquivo `BASIC.SYSTEM`

| Deslocamento / grupo | Antes → Depois | Motivo |
|---|---|---|
| 13 chamadas `JSR/JMP` à ROM | endereços do Applesoft/monitor do Apple II+ → equivalentes no TK2000 | tabela obtida por alinhamento das duas ROMs |
| `+0097` | `LDA $E000` → `LDA $C2D0` | "há Applesoft?" |
| `+00AF` | `JMP $E000` → `JMP $C2D0` | partida a frio (`$C2D0 = JMP $E442`) |
| `+00D5` | `CMP #$DD` → `CMP #$BE` | armadilha de primeira saída: prompt `]` → `>` |
| 5 locais (≈ `+058E`, `+0622`, `+0775`, `+0859`, `+0889`) | `CMP #$DD` → `CMP #$BE` | reconhecimento do prompt do Applesoft |
| `+0611` | `LDA #$DD` → `LDA #$BE` | idem |
| 6 locais (≈ `+05A1`, `+05BD`, `+0642`, `+069F`, `+06B8`, `+0746`) | `CMP #$BE` → `CMP #$DD` | prompt do Integer BASIC fica distinto |
| `+04C5`, `+059A` | `JSR $FD10` → `JSR $FD0C` | RDKEY: entrada interna do Apple II+ → `JMP ($38)` do TK2000 |
| `+2720`, `+2732` | `1B` → `0F` | tabela de KSW padrão `$FD1B` → `$FD0F` |
| `+0209` | `AD 20 BE 85 38 AD 21 BE 85 39` → `A9 0F EA 85 38 A9 FD EA 85 39` | KSW fixo em `$FD0F` |
| `+10B4`, `+25BE` | `JSR $FC9C` → `NOP NOP NOP` | `$FC9C` do Apple II+ cai no meio do CLREOL do TK2000 (`$FC9B`) |
| `+25C1` | `JMP $FF69` → `JMP $FF61` | MONZ do TK2000 |
| `+006C` (6 bytes) | `JSR $FB2F / JSR $FC58` → `NOP`×6 | INIT e HOME no carregador apagariam o próprio carregador |
| `+0198` | `LDA $2236` → `LDA #$01` | pula o banner (que rolava a tela sobre o código) |
| `+019B` | `D0 24` → `EA EA` | (v1.22) o bloco do banner passa a executar |
| `+019D` (28 bytes) | código do banner → cópia da rotina HOME para `$0300` | (v1.22) ver §6.15 |
| `+0217` | `A9 8D 60` → `4C 00 03` | (v1.22) fim do gancho de teclado `$2209`: limpa a tela e retorna igual |

| `+0047` | `A9 9A 85` → `4C 00 23` | (v1.23) desvia para a rotina da abertura |
| `+004C` | `24` → `50` | (v1.23) o corpo do programa passa a ser copiado de `$5000` |
| `+0064` | `A9 15 20 ED FD` → `NOP`×5 | (v1.23) o código `$15` escrevia `DIM` |
| 30 bytes altos do carregador | `$20–$22` → `$10–$12` | (v1.23) o carregador passa a rodar em `$1000` |
| `+0300` | zeros → rotina nova | (v1.23) sai de cima da tela e volta à página 1 |

| `+0439`/`+0440`, `+0842`/`+0849` | `12`/`D8` → `2C`/`CB` | (v1.26) origem do `#` do rastreio |
| `+05C0`, `+062D`, `+0697`, `+0794` | testes de Control-C → rotina nova | (v1.26) liga o bit 7 da linha lida do disco |
| `+011B` | `A9 96 85 74` → `20 66 13 EA` | (v1.26) HIMEM = `$9600` |
| `+2297` | `56` → `9F` | (v1.26) `SOUND` como comando comum |

> Os deslocamentos "≈" são aproximados nesta tabela; a lista exata está no patcher.

### 7.4 Diretório do volume

As entradas `QUIT.SYSTEM` e `BASIC.SYSTEM` são **trocadas de lugar**, para que o `BASIC.SYSTEM` seja o
primeiro programa `.SYSTEM` do volume (é ele que o ProDOS executa após o boot).

### 7.4.1 Blocos de boot (v1.23)

| Bloco e deslocamento | Mudança | Motivo |
|---|---|---|
| 0, `+070` | chama a rotina nova | lê o bloco 1 antes do diretório |
| 0, `+132` e `+13F` | mensagem de erro própria do TK2000 e leitura do bloco 1 | no lugar do código do Apple III e do "UNABLE TO LOAD PRODOS" |
| 1 | zeros → tela de abertura | ver §6.17 |

### 7.5 Sobre direitos autorais no patcher

O patcher **não embute código do ProDOS**: os "bytes esperados" são trechos curtos (de 1 a 10 bytes) usados
só para conferência. (Entre a v1.21 e a v1.26, também copiava 128 bytes lidos da imagem que você fornece; a v1.27 não precisa
mais disso.) As rotinas de guarda e os demais bytes novos são código original deste projeto.

---

## 8. Mapa de memória do TKProdos

### 8.1 Visão geral (RAM plana de 64 KB)

```
$0000-$00FF  Página zero  ($46-$49: vídeo do TK2000 — preservado em cada chamada MLI)
$0100-$01FF  Pilha
$0200-$02FF  Buffer de linha / área de trabalho do BASIC.SYSTEM
$0300-$03FF  (livre para o usuário, exceto os vetores da ROM)
$0400-$07FF  (NÃO é tela de texto no TK2000)
$0800-$1FFF  Programas
$2000-$3FFF  *** Tela de texto/gráfica HGR 1 *** — a ROM desenha o texto aqui
             (durante o boot também abriga o carregador do PRODOS e do BASIC.SYSTEM)
$4000-$95FF  Programas / BASIC
$9A00-$BCFF  BASIC.SYSTEM residente
$BE00-$BEFF  Área de comandos / ganchos do BASIC.SYSTEM
$BF00-$BFFF  Página global do ProDOS (entrada do MLI em $BF00)
$C100-$FFFF  ROM do TK2000 (chave $C05A) ou RAM do kernel (chave $C05B)
```

### 8.2 Kernel (visível com `$C05B`)

```
$C200-$C2FF  >> Reservado (código novo) <<
$C300-$C344  >> Rotinas de guarda/reposição de $46-$49 e suas variáveis (código novo) <<
$C400-$C6FF  Imagem do QUIT (realocada; no Apple II+ ficava no banco 2 de $D100)
$D000-$D6FF  Drivers de disco (Disk II) — $D000 é o primeiro byte do driver
$D700-$D8FF  Variáveis do kernel
$D900-$D97F  Tabela de volumes (4 x 32 bytes)   (NÃO usar — foi o erro da v1.20–v1.26)
$D980-$D9FF  Dados originais do kernel (128 bytes)
$DA00-$DBFF  Buffer do bitmap de volume   (NÃO usar — foi o erro da v1.16–v1.19)
$DE00-$FEFF  Kernel (MLI)
$FF00-$FFFF  Vetores e rotinas curtas do kernel
```

> O mapa é derivado de observação no emulador e do próprio código do ProDOS; não é uma especificação
> oficial e pode ter imprecisões nas bordas.

### 8.3 Fluxo de uma chamada MLI no TKProdos

```
JSR $BF00 → JMP $BFB7 → (BIT $C05B ×2: RAM ligada) → JMP $C300      [rotina de guarda: salva $46-$49]
         → JMP $DE00 (MLI)  ... executa o comando ... 
         → JMP $C320 [rotina de reposição: repõe $46-$49] → JMP $BFA0 → (… PLA / RTI) → volta ao chamador
```

---

## 9. Bugs de emulador encontrados e corrigidos no caminho

Parte do esforço foi **distinguir bug do porte de bug do emulador**. Os problemas do emulador (base do Fábio +
extensões) foram corrigidos no fork <https://github.com/TabajaraLabs/tk2000>:

| Bug | Sintoma | Correção |
|---|---|---|
| `ROL abs` (`$2E`): carry de saída sempre 0 | números decimais do `CATALOG` saíam 0 | usar o resultado do deslocamento, como nas demais variantes |
| Disk II: gravação posicionada por `ciclos/32` | setores gravados com dados errados | nibbles contínuos colocados em sequência |
| Escritas em `$C080–$C08F` | não existe language card no TK2000 | passam a ser ignoradas |
| (harness) `--watch` lia a RAM pelo modo ROM/RAM | observações enganosas | lê a RAM direta |
| (harness) `--type` sem símbolos | `(`, `)`, `+`, `$`, `#` perdidos | tabela de teclas com SHIFT |

Uma tentativa **revertida**: somar a penalidade de cruzamento de página nos ciclos da CPU emulada. Era a
"correção correta" em tese, mas quebrou o boot pelo Disk II emulado (a leitura dependia da temporização
antiga). Fica como melhoria futura do emulador.

---

## 10. Ferramentas de depuração usadas

O `tk2000cli` (versão sem janela do emulador) ganhou opções específicas para este trabalho:

| Opção | Para que serve |
|---|---|
| `--mli-log` | imprime cada chamada MLI (comando, parâmetros, endereço de origem, retorno, `$48` antes/depois) |
| `--zp-diff` | mostra os bytes da página zero que mudaram a cada chamada MLI |
| `--mli-ring` | despeja o histórico de PCs no primeiro retorno do MLI |
| `--watch ADDR` | imprime cada mudança de um byte de RAM e o PC que a causou |
| `--cout-s` | imprime `[chr@PC S=xx]` a cada caractere enviado à rotina de saída |
| `--log-at ADDR` (repetível) | imprime A/X/Y/S e o topo da pilha a cada passagem por um endereço |
| `--rec-cmd HEX` | após uma chamada MLI com esse comando, registra os PCs (primeira ocorrência de cada) e as transições ROM/RAM |
| `--trace`, `--ring`, `--ring-at` | histórico de PCs (buffer de 262.144 entradas, ROM resumida como `[ROM a..b]`) |
| `--peek`, `--poke`, `--regs`, `--dump-ram`, `--reset` | inspeção e controle básicos |
| `--type "texto\r"` | digita no teclado emulado (`\r` = RETURN) |
| `--disk-rom`, `--disk1`, `--disk2`, `--ram128` | configuração de Disk II e expansão |

**Método que mais rendeu:** comparar a execução com e sem o remendo, observar a **página zero ao redor de
cada chamada MLI** e usar `--watch` para achar quem escreve num endereço suspeito (foi assim que se achou o
`STX $EAC0` do §6.12).

---

## 11. O que foi testado (e o que não foi)

### 11.1 Testado no emulador (versão 1.20 do patcher)

- Boot até o prompt `>`.
- `PREFIX`, `CATALOG` (saída completa: 14 arquivos, `BLOCKS FREE: 26  BLOCKS USED: 254  TOTAL BLOCKS: 280`).
- `BLOAD` de arquivo BIN; `BLOAD` de arquivo SYS dá `FILE TYPE MISMATCH`, como deve.
- `BSAVE` (cria o arquivo; o `CATALOG` seguinte mostra o arquivo e os blocos livres passam de 26 para 25).
- Releitura do arquivo gravado (`BLOAD`), com o mesmo conteúdo.
- `SAVE`, `NEW`, `LOAD`, `RUN` de um programa BASIC de uma linha.
- `BRUN` de um programa de 1 byte (`RTS`), com o sistema íntegro depois.
- Testes de regressão do emulador: troca ROM/RAM, boot por Disk II, 128 KB (scripts em `tests/` do fork).

### 11.2 Não testado

- **Em hardware real:** tudo além de boot, `CAT` e `SAVE`; e o uso com uma unidade de disquete de verdade.
- Interrupções; 80 colunas; mouse.
- Gravação em volumes grandes ou com muitos arquivos; formatação (`INIT`/`FORMAT`).
- Desempenho (o boot em hardware real deve ser bem mais rápido que os "50 s emulados").
- Comportamento com a expansão de 128 KB instalada (o TKProdos **não** a usa, mas ela pode estar presente).

---

## 12. Limitações e problemas conhecidos

1. **Experimental**: em hardware real, só boot, `CAT` e `SAVE` foram conferidos (ver o aviso no topo).
2. **Referências remanescentes ao Apple II+** no `BASIC.SYSTEM`/`PRODOS` ainda não traduzidas: `LDA $C081`
   (em `$21C6` e `$2EDA`, ligadas ao tratamento de interrupções), acessos de strobe do teclado
   (`$C000/$C010`), tabela de dispositivos e ID de máquina (`$FBB3`). Não deram sintoma nos testes, mas podem
   afetar programas que usem esses recursos.
3. **Texto em `$2000–$3FFF`:** qualquer programa que use essa área para dados (inclusive o carregador de
   programas `.SYSTEM` típicos, que costumam carregar em `$2000`) vai disputar a memória com a tela de texto.
   Isso é uma característica do TK2000, não do porte, mas limita muito o uso de programas existentes.
4. **Banner de inicialização e algumas mensagens do `BASIC.SYSTEM`** ainda dizem "PRODOS"; o banner está
   desligado de propósito.
5. **Eco duplicado** só no console do emulador (artefato); o vídeo real não deve duplicar, mas isso também
   não foi visto em hardware real.
6. **Sem suporte à expansão de 128 KB** (por escolha de projeto).
7. **Pontos na tela durante a carga:** a página global do ProDOS (`$BF00`) fica dentro da página 2 de vídeo.
8. **Outro programa `.SYSTEM` no lugar do `BASIC.SYSTEM` no boot** fica com a página 2 na tela, até acessar `$C054`.
9. O patcher só funciona na imagem **ProDOS 2.4.3 original e exata**; outras versões e outras imagens
   serão recusadas (por segurança).

---

## 13. Roteiro (o que falta fazer)

- [x] Teste em hardware real: boot, `CAT` e `SAVE` (21/12/2026).
- [ ] Continuar em hardware real: `BLOAD`, `BSAVE`, e uma unidade de disquete de verdade.
- [x] Esconder o rastreio de linhas (`#10`) no `RUN` (v1.26).
- [ ] Testar no TK2000 real os comandos de disco em programas.
- [ ] Traduzir as referências remanescentes (`$C081`, strobes `$C000/$C010`, ID de máquina, tabela de
      dispositivos).
- [x] `BYE`, com Bitsy Bye próprio (v1.28).
- [ ] Decidir sobre o texto: manter em `$2000` ou relocar a tela de texto, se a ROM permitir.
- [ ] Aplicar o nome TKProdos em mais mensagens do `BASIC.SYSTEM` onde couber.
- [ ] Verificar a formatação de discos (`INIT`/`FORMAT`) e a gravação de volumes maiores.
- [ ] Opcionalmente, rota com a expansão de 128 KB (mais espaço para o kernel e para programas).
- [ ] Melhorar a temporização da CPU/Disk II do emulador (penalidade de cruzamento de página sem quebrar a
      leitura).
- [ ] Estudar a rota "language card por hardware" para a placa nova do TK2000 (projeto à parte), em que o
      ProDOS 2.4.3 rodaria quase sem remendos.

---

## 14. Como ajudar (testes em hardware real)

Se você tem um **TK2000 com interface de disco**, o teste mais valioso é simples. **Use um disquete
descartável.**

1. Gere a imagem (§5.1) e grave-a em um disquete 5¼" (ou num emulador de Disk II).
2. Dê boot pelo disco. Anote **o que aparece** (inclusive "lixo" na tela).
3. Se chegar ao prompt `>`: teste `CATALOG`, depois `BLOAD`, depois — só em disco descartável — `BSAVE`.
4. Abra uma *issue* informando: modelo do TK2000 (I ou II), versão da ROM, tipo de interface de disco,
   unidade, o que funcionou, o que não funcionou e, se possível, uma foto da tela.

Também são bem-vindos: revisão dos remendos, ajuda com as referências remanescentes, e testes em outros
clones do Apple II+ (a metodologia pode servir para eles).

### 14.1 Como compartilhar e contribuir

O repositório é **público**: para compartilhar, basta enviar o link
<https://github.com/TabajaraLabs/TKPRODOS>. Quem só quer testar não precisa de conta no GitHub: abre o
repositório, baixa a imagem de `imagens/` (`.dsk` ou `.po`, conforme o gravador ou emulador de Disk II usado) ou
o repositório inteiro em **Code → Download ZIP**.

Há três formas de colaborar, da mais simples à mais completa:

1. **Relatar um teste (issue).** Abra uma *issue* em português com o modelo do TK2000, a versão da ROM, a
   interface de disco, o arquivo usado (nome e versão da imagem) e uma foto da tela. Informar **qual imagem
   estava montada** evita confusão: a `ProDOS_2_4_3.po` original, sem remendo, também mostra a tela cheia de
   "lixo" no TK2000.
2. **Propor uma mudança (fork e pull request).** Faça um *fork*, altere (patcher, documentação, aplicativos) e
   abra um *pull request*. Gere sempre a imagem pelo patcher (`patcher/patch_prodos_v1.xx.py ORIGEM DESTINO`) e
   descreva o que mudou e como foi testado (emulador ou hardware real).
3. **Colaborador direto.** O mantenedor pode convidar a conta do parceiro em *Settings → Collaborators* do
   repositório, para que ele envie mudanças direto, sem fork.

Regras do projeto: textos e commits em **português**; cada alteração do patcher ganha um **número de versão novo**
(três dígitos, por exemplo `1.30`) e a versão anterior vai para a pasta `arquivo/`; o conteúdo novo fica sob a
mesma licença CC BY‑NC 4.0 (§17) e deve citar a origem de qualquer material de terceiros.

---

## 15. Estrutura do repositório

```
TKPRODOS/
├── README.md                     (este arquivo)
├── README.pdf                    (cópia em PDF)
├── patcher/
│   ├── po2dsk.py                 (converte .po <-> .dsk; origem -> destino)
│   ├── patch_prodos_v1.29.py     (gera a imagem TKProdos a partir da ProDOS 2.4.3 original)
│   ├── abertura_v1.29.s / abertura.cfg   (fonte da tela de abertura, ca65/ld65)
│   ├── bye_v1.02.s / bye.cfg     (fonte do Bitsy Bye do TK2000)
│   └── arquivo/                  (versões anteriores)
├── imagens/
│   ├── ProDOS_2_4_3.po           (imagem original, intacta)
│   ├── TKProdos_v1.29.po         (imagem remendada; contém também os programas de exemplo do ProDOS)
│   ├── TKProdos_v1.29.dsk        (mesma imagem em ordem de setores DOS 3.3)
│   └── arquivo/                  (imagens anteriores)
│   ├── TKProdos_v1.29_BitsyBye.po / .dsk   (disco de testes que entra direto no Bitsy Bye)
├── aplicativos/
│   ├── COPY2TK2000/              (gerenciador de arquivos e discos: discos e manual)
│   └── TK2000-MemTest/           (teste de RAM: discos e manual)
├── roms/
│   ├── TK2000-I-II.rom           (ROM de 16 KB do TK2000)
│   └── DISKII_P5_341-0027.bin    (ROM P5 do Disk II, 16 setores)
├── telas/                        (capturas de tela do emulador)
└── docs/
    ├── Viabilidade_ProDOS_TK2000_v1.06.md / .pdf   (estudo de viabilidade e primeiros testes)
    ├── Viabilidade_ProDOS_TK2000_v1.20.md / .pdf   (registro das descobertas e do estado atual)
    └── arquivo/                                    (versões anteriores)
```

O **emulador** e suas ferramentas de depuração estão no repositório <https://github.com/TabajaraLabs/tk2000>.

---

## 16. Histórico de versões do patcher

| Versão | Mudança principal |
|---|---|
| v1.01–v1.08 | primeiros remendos: HOME, chave ROM/RAM, QUIT realocado, tabela de chamadas à ROM, troca de diretório |
| v1.09–v1.11 | prompt `]`→`>` (Applesoft) e troca das comparações do Integer BASIC |
| v1.12–v1.13 | vetor de teclado fixo em `$FD0F` (fim da recursão de KSW) |
| v1.14 | CLREOL (`$FC9C`) e MONZ (`$FF61`) |
| v1.15–v1.16 | rotinas de guarda de `$46–$49` (fim do travamento do `CAT`) |
| v1.17 | HOME/INIT do carregador do BASIC.SYSTEM viram NOP |
| v1.18 | banner de inicialização pulado |
| v1.19 | nome `TKProdos` na mensagem de erro |
| v1.20 | rotinas de guarda movidas para `$D900`; `STA $D000` neutralizado — **gravação funciona** |
| v1.21 | idêntica à v1.20 na saída; os 128 bytes originais do segmento `$D980` passam a ser **lidos da imagem do usuário** (o patcher não embute mais nenhum trecho do ProDOS) |
| v1.22 | tela limpa após o boot: rotina de HOME copiada para `$0300` e chamada no fim do gancho de teclado `$2209` (§6.15) |
| v1.23 | **SETTXT corrigido para `$FB3B`** (SASI / Phtomas), que fez o TKProdos rodar no TK2000 real (§6.16); **abertura limpa** (§6.17) |
| v1.24 | texto da abertura |
| v1.25 | aviso sobre os pontos na tela durante a carga |
| v1.26 | comandos de disco dentro de programas: `PRINT CHR$(4)`, arquivos de texto, `OPEN`, `RUN` sem `#10` (§6.18) |
| v1.27 | rotinas de guarda fora da tabela de volumes (§6.19) |
| v1.28 | Bitsy Bye próprio do TK2000, `BYE` e `STARTUP` (§6.20) |
| **v1.29** | prompt volta sozinho depois de `CAT`; Bitsy Bye sem tela branca (§6.20) |

---

## 17. Licença, direitos e créditos

- **ProDOS** © Apple Computer, Inc.; a versão 2.4.3 é mantida por John Brooks e distribuída em
  <https://prodos8.com>. **As imagens e ROMs incluídas neste repositório (`imagens/`, `roms/`) são de terceiros
  (Apple, Microdigital, e os programas de exemplo da imagem do ProDOS) e foram incluídas por decisão e sob
  responsabilidade do mantenedor.** Elas não estão cobertas por qualquer licença deste projeto; se você for o
  titular de algum desses direitos e quiser a remoção, abra uma *issue*.
- **Correção do SETTXT (`$FB39` → `$FB3B`)**, que fez o TKProdos rodar no TK2000 físico: **SASI / Phtomas**.
- **Emulador de TK2000** © 2024 FBLabs (Fábio Belavenuto), GPL — base do emulador usado nos testes. Os
  créditos foram integralmente mantidos no fork.
- **Patcher, rotinas de guarda e documentação:** trabalho do projeto Tabajara Labs
  (<https://tabalabs.com.br>), desenvolvido com assistência do Claude (Anthropic).
- **Licença deste repositório:** o conteúdo original (patcher, rotinas de guarda, documentação, aplicativos de
  Tabajara Labs) está sob **CC BY‑NC 4.0**: uso livre, inclusive em outros projetos, desde que citada a origem
  (Tabajara Labs) e sem fins comerciais. Resumo em [`LICENCA.md`](LICENCA.md); texto legal em `LICENSE`. O
  material de terceiros (ProDOS, ROMs, programas de exemplo) **não** é coberto e mantém seus próprios direitos.
- **Marcas:** Apple, Apple II, Applesoft e ProDOS são marcas da Apple Inc.; TK2000 e Microdigital pertencem
  aos respectivos titulares. O uso aqui é apenas para identificar compatibilidade.

---

## 18. Glossário

- **MLI** — *Machine Language Interface*, o kernel do ProDOS; chamado por `JSR $BF00` seguido do código do
  comando e do endereço dos parâmetros.
- **Language card** — placa de 16 KB de RAM do Apple II+ que ocupa `$D000–$FFFF` em lugar da ROM.
- **KSW / CSW** — vetores de entrada (`$38/$39`) e saída (`$36/$37`) de caracteres da página zero.
- **Gancho (hook)** — substituição temporária de KSW/CSW pelo `BASIC.SYSTEM` para interceptar comandos.
- **Bitmap de volume** — mapa de blocos livres/ocupados do volume ProDOS; durante a gravação o MLI o lê para
  `$DA00–$DBFF`.
- **Disk II** — controlador de disquete 5¼" do Apple II; no TK2000, em cartão no slot 1.
- **ROM P5 (`341-0027`)** — ROM de boot de 256 bytes da interface Disk II.
- **`.po`** — imagem de disco em ordem de setores ProDOS (143.360 bytes para um disco de 140 KB).
- **HGR** — gráfico de alta resolução do Apple II; no TK2000, também onde o texto é desenhado.
- **Remendo / patch** — alteração binária byte a byte, com verificação dos bytes originais.

## Licença

Conteúdo original sob **CC BY‑NC 4.0**: uso livre, inclusive em outros projetos, **desde que citada a origem (Tabajara Labs)** e **sem fins comerciais**. Detalhes em [`LICENCA.md`](LICENCA.md); texto legal em `LICENSE`. Material de terceiros mantém as licenças originais.
