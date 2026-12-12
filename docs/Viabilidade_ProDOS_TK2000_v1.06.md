# Viabilidade de portar o ProDOS para o TK2000 — v1.02 (10/12/2026)

Pasta do projeto: Documents/Claude/TK2000/TKProdos

## 1. Resposta curta

**É viável.** O TK2000 tem 64K de RAM plana e uma ROM de 16K que pode ser desligada por uma chave de hardware ($C05A/$C05B). Isso é, na prática, o mesmo que um Apple II+ com language card: o ProDOS precisa de ~16K de RAM "por cima" da ROM, e o TK2000 tem isso. **A expansão de 128K NÃO é necessária.**

O que NÃO é igual (e dá o trabalho do porte) não é a quantidade de memória, e sim:

1. a chave de ROM/RAM é outra ($C05A/B em vez dos $C080–$C08B do language card);
2. o TK2000 não tem os "2 bancos de $D000" do language card (só RAM plana);
3. o Applesoft do TK2000 fica em endereços diferentes dos do Apple II+ (afeta o BASIC.SYSTEM);
4. o byte de identificação de máquina ($FBB3) é diferente (vale $98, e o Apple II+ tem $EA);
5. o ProDOS procura as placas de disco por uma "assinatura" na ROM de slot ($Cn01/$Cn03/$Cn05), e no TK2000 a região $C100–$CFFF é ROM do próprio computador;
6. teclado e vídeo são diferentes (matriz de teclado, sem 80 colunas).

**Recomendação:** usar o **ProDOS 2.4.3 (o atual)**, não o 1.x. Dois caminhos:

- **Caminho C (o melhor, se você vai mesmo refazer a placa):** implementar um *language card de verdade* dentro da CPLD/GAL da placa nova. Aí o ProDOS 2.4.3 roda quase sem alteração, e sobram só os itens 3 a 6.
- **Caminho B (placa original, só software):** remendar o ProDOS 2.4.3 para usar $C05A/$C05B no lugar do language card.

## 2. O que foi verificado e o que é dedução

| Afirmação | Situação | Fonte |
|---|---|---|
| ProDOS 2.4.x roda em todos os Apple II, inclusive Apple II e II+ | verificado | prodos8.com/about, página da release 2.4.3 |
| ProDOS no II+ exige 64K, ou seja, language card | verificado | Wikipedia, retroisle, applefritter (mensagem "REQUIRES 64K") |
| ProDOS 1.0.1 removeu o código que permitia boot em máquina de 48K | verificado | prodos8.com/docs/technote/23 |
| O fonte do ProDOS 2.4.x não é público; o do 2.0.3 está no GitHub | verificado, mas pode estar desatualizado | README do p8fs (patricksurry), que cita markpmlim/ProDOS8 |
| A Apple mantém o copyright; 2.4.x é distribuído gratuitamente por John Brooks | verificado em parte | Wikipedia ("Apple Software License Agreement"), prodos8.com |
| Mapa de memória do TK2000, chave $C05A/$C05B, bancos da expansão 128K | verificado | hw.def do Compactiboot + PAL do Victor Trucco (na árvore do conhecimento) |
| ROM do TK2000: IRQ em $FA40 igual ao do Apple II+ (JMP ($03FE)); COUT em $FDED igual; $FBB3 = $98 | verificado no arquivo TK2000-I-II.rom | análise do ROM feita aqui |
| Applesoft do TK2000 em $C2D0 (frio) / $C2D3 (quente), contra $E000/$E003 no Apple II+ | verificado | Applesoft.def do Compactiboot |
| ROM de slot do controlador de disco, endereço dos soft switches do disco por slot, protocolo do $Cn5C | **a confirmar** | Compactiboot indica que o $Cn5C existe; falta ver a ROM DISKII-1.BIN |
| Se o ProDOS usa o 2º banco de $D000 e para quê | **a confirmar** no Memory Use do techref | prodos8.com/docs/techref/memory-use/ |
| Chave de ROM/RAM: `$C05A` liga ROM e I/O em `$C000–$FFFF`; `$C05B` liga RAM em `$C100–$FFFF`; no 64K a ROM vem ligada ao ligar a máquina; os primeiros 256 bytes (`$C000–$C0FF`) são I/O | **confirmado no manual técnico do TK2000 II** (arquivo TK2000_II-Manual_teecnico_1.pdf, com camada de texto; o PDF do Clemar Folly é só imagem) | Manual técnico TK2000 II, cap. V e VII |

Observação sobre "software livre": o ProDOS 2.4.3 é gratuito para usar e distribuir, mas não é open source no sentido estrito. O código-fonte que existe publicamente é o do 2.0.3 (versão da Apple de 1993), e continua com copyright da Apple. Isso afeta *como* fazer o porte (veja a seção 5), mas não impede o uso pessoal.

## 3. Como é o TK2000 (o que vale para o porte)

Do PAL do U41 (Victor Trucco) e do hw.def do Compactiboot:

- **RAM:** 64K planos. Com a ROM ligada ela fica "por baixo" de $C100–$FFFF.
- **ROM:** 16K, mapeada em $C000–$FFFF. A página $C000–$C0FF é de I/O (DEVSEL); o resto ($C100–$FFFF) é ROM, e **inclui trechos do Applesoft** (o Applesoft começa em $C2D0).
- **Chave de ROM:** ler $C05B desliga a ROM e liga a RAM superior; ler $C05A liga a ROM de volta. É **tudo ou nada** de $C100 a $FFFF (não há a divisão do language card entre $D000–$FFFF e o resto).
- **Expansão 128K do TK2000 II:** usa $C080–$C08F como chaves de banco (leitura/escrita, sub-bancos A/B). Esses são justamente os endereços do slot 0, onde ficaria o language card do Apple.
- **Teclado:** varredura de matriz ($C000 seleciona linha, $C010 lê; $C05E/$C05F selecionam as teclas extras). Não é o latch do Apple II.
- **Vídeo:** $C050/$C051 selecionam cor/preto e branco do texto; não há 80 colunas.
- **Disco:** interface compatível com a Disk II, com soft switches $C0n0–$C0nF do slot e sub-rotina de leitura de setor em $Cn5C (usada pelo CompatiBoot). A interface fica "pendurada" no barramento, com endereço de I/O e de ROM configurável por jumper (segundo o projeto TK2000_DiskInterface_REDUX).

Comparação direta com o Apple II+ com language card:

| Item | Apple II+ + LC | TK2000 |
|---|---|---|
| RAM total | 64K (48K + 16K do LC) | 64K planos |
| Região sobreposta à ROM | $D000–$FFFF (12K + banco de 4K) | $C100–$FFFF (15,75K) |
| Chave | $C080–$C08B, sequência de 2 leituras para habilitar escrita | $C05A / $C05B, leitura simples |
| Bancos de $D000 | 2 (banco 1 e banco 2) | só 1 |
| ROM visível em $C100–$CFFF com LC ligado | sim (ROM de slot) | **não** (ela some junto com a ROM) |
| Applesoft | $D000–$F7FF | em $C2D0 e adjacências |
| ID de máquina $FBB3 | $EA | $98 |

## 4. Por que o ProDOS "quase" cabe

O ProDOS 8 mantém o MLI (o kernel) na RAM de $D000–$FFFF. Quando um programa chama o MLI, o ponto de entrada em $BF00 (sempre em RAM normal) liga a RAM, executa a chamada e depois devolve a ROM. **O TK2000 oferece essa mesma troca com $C05B e $C05A.** Ou seja, o mecanismo é equivalente. O que muda são os detalhes abaixo.

### Pontos de atrito (em ordem de risco)

1. **BASIC.SYSTEM e o Applesoft.** O BASIC.SYSTEM se acopla ao Applesoft da ROM (endereços fixos de rotinas, vetores, tratamento de erro). No TK2000 o Applesoft está em outros endereços. Sem o BASIC.SYSTEM o ProDOS funciona (programas SYS, utilitários, jogos), mas você perde os comandos `CATALOG`, `LOAD`, `SAVE` etc. no BASIC. *Isso é o maior risco do projeto.* Mitigação: fazer um "BASIC.SYSTEM TK" com a tabela de endereços trocada, o que exige desmontar o BASIC.SYSTEM e a ROM do TK2000 (sua análise de ROM em andamento ajuda aqui).
2. **Banco duplo de $D000.** Se o ProDOS usa o banco 2 do $D000 para alguma coisa, é preciso achar um lugar para isso (há RAM de sobra em $C100–$CFFF com a ROM desligada, que o Apple não tem).
3. **Detecção de dispositivos.** O ProDOS varre os slots 1–7 procurando a assinatura de uma placa de disco na ROM de slot. No TK2000 essa região é a ROM do computador. A solução é **forçar a tabela de dispositivos** na inicialização (o ProDOS tem uma tabela em $BF10, e dá para preenchê-la sem varredura).
4. **Identificação de máquina.** O ProDOS lê $FBB3 e arredores para saber se é II, II+, IIe, IIc ou IIgs. Com $98 ele pode rejeitar a máquina ou escolher o ramo errado. Remendar para se identificar como "II+".
5. **Chave de ROM.** Trocar as sequências de language card por $C05A/$C05B no MLI, no carregador do arquivo PRODOS e no trecho que testa se há 64K.
6. **Teclado, vídeo e interrupções.** O kernel não lê teclado/vídeo diretamente (usa as rotinas da ROM via vetores KSW/CSW), então o impacto é pequeno: utilitários que presumem 80 colunas ou o teclado do Apple não funcionarão. As interrupções vão pelo $03FE, como no II+, e o TK2000 não tem fonte de IRQ conhecida, então isso não deve dar problema. Reset e NMI com a ROM desligada precisam de vetores válidos na RAM.

### Parte boa

- O TK2000 usa um 6502 comum (NMOS). O ProDOS 2.4.3 roda em NMOS (o II+ original também é NMOS).
- Disco: o CompatiBoot já mostra que o TK2000 inicializa por um setor de boot no estilo Disk II e que a ROM do disco oferece o $Cn5C. O primeiro bloco do ProDOS pode ser aproveitado com poucos remendos (confirmar com DISKII-1.BIN).
- Você já tem o emulador tk2000-master (C++17 + SDL2, GPL, FBLabs 2024). Ele **não** emula disco e não vi nele a chave $C05A/$C05B; precisa ganhar as duas coisas (Disk II e a chave de ROM) e uma versão sem janela (headless) para eu rodar testes automáticos. O CPU 6502, o barramento, a RAM e a ROM estão em classes separadas, o que facilita.

## 5. As estratégias

### A. ProDOS 1.x (1.0 a 1.1.1), a versão antiga que você lembrou
Não recomendo. Os requisitos de memória são os mesmos (64K + language card), e o 1.x tem menos recursos (sem o 65C02, sem relógio melhorado, mais bugs de driver de disco). O 1.0.1 até removeu o código de boot em 48K, que seria o único ponto "diferente". Não há ganho de esforço: os pontos de atrito 1 a 6 são os mesmos. E o fonte do 1.x também não está disponível publicamente.

### B. ProDOS 2.4.3 por remendo binário (placa original do TK2000)
- **Como:** desmontar o PRODOS (carregador + kernel), localizar todas as sequências de language card, trocar por $C05A/$C05B, forçar a tabela de dispositivos, ajustar o teste de máquina, e fazer um BASIC.SYSTEM com os endereços do Applesoft do TK2000.
- **Vantagens:** funciona na placa que você já tem; só precisa de 64K.
- **Desvantagens:** o fonte do 2.4.3 não é público, então é engenharia reversa do binário (a mesma complexidade do remendo, só mais lenta); cada nova versão do ProDOS exigirá refazer os remendos.
- **Estimativa:** o ProDOS sem BASIC.SYSTEM (programas SYS e utilitários) é a parte mais curta. O BASIC.SYSTEM é a parte longa.

### C. Language card por hardware na placa nova (recomendado)
- **Como:** na sua placa TK2000 SRAM (EPM7128 + SRAM de 512K) implementar a lógica do language card da Apple (2 flip-flops: "ler RAM" e "pré-escrita", mais o flag de banco 1/2) nos endereços $C080–$C08B, e comutar $D000–$FFFF entre ROM e RAM da SRAM de 512K. Dá para fazer o **banco duplo de $D000 de verdade**, e a ROM em $C100–$CFFF permanece visível, como no Apple.
- **Vantagens:** o ProDOS 2.4.3 original roda sem remendar o kernel; sobram só os itens 3 a 6 (BASIC.SYSTEM, tabela de dispositivos, ID de máquina e teclado/vídeo). Sem engenharia reversa do kernel.
- **Atenção:** os endereços $C080–$C08F do slot 0 são os da expansão de 128K do TK2000 II. Na placa nova você controla o decodificador, então basta redefinir: o language card passa a ocupar $C080–$C08B, e a RAM extra (se for usada) ganha outro esquema, por exemplo um /RAM disk do ProDOS. Isto *não* é compatível com a expansão 128K original.
- **Estimativa:** a lógica cabe com folga em uma EPM7128. O trabalho está em verificar a temporização (o language card original tem regras de leitura dupla para habilitar escrita).

### D. Núcleo "p8fs" (alternativa leve)
O projeto p8fs (patricksurry) é um kernel de sistema de arquivos ProDOS portátil e relocável, adaptado do fonte do 2.0.3, com cerca de 8K de código que podem ficar em ROM e que usa só a página zero e a pilha. Serve como base se você quiser, por exemplo, que o seu Pico 2 / CFFA vire um volume ProDOS sem o ProDOS completo. Não substitui o ProDOS (não tem o BASIC.SYSTEM nem os utilitários).

### E. Uso dos 128K
Não é necessário para nenhuma das estratégias. Dá para usar depois como /RAM disk (no Apple IIe isso fica na memória auxiliar; no TK2000 seria um driver novo sobre as chaves de banco $C084–$C08F).

## 6. Roteiro sugerido

1. **Bancada de testes:** montar o emulador headless com Disk II e a chave $C05A/$C05B (ver a conversa de 10/12/2026); guardar o fonte numa pasta de ferramentas no PC.
2. **Confirmar (curto):** ler no techref o capítulo *Memory Use* (https://prodos8.com/docs/techref/memory-use/) para ver o que o ProDOS guarda no 2º banco de $D000; ler a ROM DISKII-1.BIN (como a interface responde ao $Cn5C e em qual endereço de ROM aparece); ler no manual técnico do TK2000 as páginas do mapa de memória.
2. **Baixar** o ProDOS 2.4.3 (https://releases.prodos8.com/ProDOS_2_4_3.po) e o ProDOS 2.0.3 comentado (github.com/markpmlim/ProDOS8), que serve de mapa para localizar as rotinas no binário do 2.4.3.
3. **Fase 1 (emulador):** fazer o ProDOS (sem BASIC.SYSTEM) subir no emulador do TK2000 pelo caminho B e rodar um programa SYS simples. O objetivo é provar a troca $C05A/$C05B e a tabela de dispositivos.
4. **Fase 2:** BASIC.SYSTEM com os endereços do Applesoft do TK2000 (aproveitando o disassembly da ROM).
5. **Fase 3 (placa nova):** se a placa TK2000 SRAM seguir adiante, passar para o caminho C e abandonar os remendos de kernel.
6. **Fase 4:** drivers de bloco para o seu cartucho com Pico 2 (TkMulti2000), para o ProDOS enxergar o pendrive como volumes.

## 7. Riscos e perguntas em aberto

- O mapa de memória (chave $C05A/$C05B) foi confirmado no manual técnico do TK2000 II. Falta ler no mesmo manual a parte da interface de disco e do conector de expansão, e confirmar na placa (ou no emulador, depois de acrescentarmos a chave) o comportamento de $C100–$CFFF.
- O fonte do 2.4.3 pode ter sido publicado depois das fontes que consultei; vale uma busca no GitHub do ProDOS-8 antes de decidir pelo remendo binário.
- Direitos: uso pessoal e experimentos são uma coisa; redistribuir um ProDOS remendado é outra (copyright da Apple e de John Brooks). Distribuir só o "patch" (diferenças) e pedir ao usuário que baixe o ProDOS original é o caminho mais seguro.

## 8. Fontes

- https://prodos8.com/releases/prodos-243/ e https://prodos8.com/about
- https://prodos8.com/docs/techref/ e https://prodos8.com/docs/technote/23
- https://en.wikipedia.org/wiki/Apple_ProDOS
- https://github.com/patricksurry/p8fs
- https://www.applefritter.com/comment/97775
- Árvore do conhecimento: Microdigital TK2000/Compactiboot (hw.def, Applesoft.def, Monitor.def), PAL/TK2000_PAL.pld (Victor Trucco), microdigital_tk2000_rom_0/TK2000-I-II.rom

## Primeiro teste no emulador (10/12/2026)

Imagem usada: `ProDOS_2_4_3.po` (oficial, prodos8.com), no drive 1 do emulador `tk2000emu` (Disk II no slot 1 com a ROM P5).

1. **O boot de disco funciona.** A ROM do TK2000 dispara o autostart do slot 1, a P5 carrega o bloco 0, o código de boot do ProDOS carrega o arquivo `PRODOS` em `$2000` e passa o controle a ele. Isso confirma a parte de hardware: leitura de disco, mapa de blocos da imagem `.po` e o carregador do ProDOS rodam sem alteração.
2. **O carregador do PRODOS tropeça nas rotinas do monitor.** A partir de `$20D8` ele faz `JSR $261B`, que chama `$FE84` (SETNORM), `$FB2F` (TEXT), `$FE93` (SETVID) e `$FE89` (SETKBD) da ROM do Apple II+. Na ROM do TK2000 essas posições não são as mesmas rotinas: `$FE84`, `$FE89` e `$FE93` têm código diferente do Apple II+ (por exemplo `$FE84` grava `$00` em `$32`), e `$FB2F` cai no meio de outra instrução e acaba executando `JSR $2484`, o que desvia para a rotina de mensagem de erro do ProDOS, que chama o MLI em `$BF00` antes de ele existir (RAM zerada: BRK, monitor mostra `BF01-  A=14`).
3. **Nada indica problema na ideia do porte**, só que o carregador precisa de remendos binários nas chamadas ao monitor. O próximo passo é mapear todas as chamadas a `$F800-$FFFF` feitas pelo PRODOS (carregador e kernel) e trocá-las pelos equivalentes da ROM do TK2000, ou por código próprio dentro do remendo.

### Ferramentas novas no emulador

`--trace` liga um anel dos últimos 64 PCs; ao encontrar um BRK o programa imprime o PC, os registradores e o anel. `--ring` imprime o anel na hora.

## Remendos aplicados (script `porte/patch_prodos_v1.03.py`)

O script lê o `PRODOS` da imagem original, confere os bytes esperados em cada ponto e grava uma cópia remendada (origem → destino; o original nunca é alterado).

| Problema | Remendo | Resultado |
|---|---|---|
| `JSR $FB2F` (INIT do Apple II+) não existe na ROM do TK2000 | trocado por `JSR $FB39` (SETTXT, que no TK2000 está em `$FB39`, segundo o `Monitor.def` do Compactiboot) | o carregador não cai mais na rotina de erro |
| `JSR $FC58` (HOME) em `$2631` apaga a página gráfica `$2000`, onde o próprio carregador está (o TK2000 desenha o texto em HGR) | `NOP NOP NOP` | o carregador sobrevive |
| Teste de "64K" (`$2587`) liga o language card (`LDA $C08B`) e testa `$D000` com `$AA`/`$55`; sem language card a mensagem é `REQUIRES 64K` | todos os acessos a `$C082` viram `$C05A` (ROM+I/O) e os a `$C083`/`$C08B` viram `$C05B` (RAM), no arquivo inteiro (39 pontos) | o teste passa, o kernel é relocado para `$D000-$FFFF` e começa a rodar |

Os pontos do monitor que não mudam de endereço entre o Apple II+ e o TK2000 (HOME `$FC58`, VTAB `$FC22`, WAIT `$FCA8`, RDKEY `$FD0C`, COUT `$FDED`, SETKBD `$FE89`, SETVID `$FE93`, BELL `$FF3A`) ficam como estão.

### Estado

O boot passa do carregador e do teste de memória, relocaliza o kernel e chega a executar a inicialização dele (`$D06B-$D114`), depois da qual chama `SETTXT`. Em seguida um `BRK` em `$FB9E` com `S=00` interrompe o boot: ainda não sei se é a ROM em modo errado (RAM em vez de ROM), ou se é a rotina do TK2000 em `$FB39-$FB9E` fazendo algo que o ProDOS não espera. A tela termina com ruído porque o PRODOS inteiro (`$2000-$62FF`) ocupa a página gráfica `$2000` onde o TK2000 desenha o texto; isso é de se esperar e não é um erro por si só.

### Dívidas conhecidas do kernel

- Ele usa os **dois bancos de `$D000`** (`$C083` e `$C08B`): com a RAM plana do TK2000 só há um banco, e o conteúdo do segundo precisa ir para outro lugar (a memória auxiliar de 128K é a saída, ou realocar para `$BF00`/`$0300`).
- Dois acessos a `$C081` (`$21C6` e `$2EDA`: leitura da ROM com escrita na RAM) não têm equivalente: a chave do TK2000 não separa leitura de escrita.
- O kernel entra em modo ROM sempre que chama o monitor; na chave do TK2000 isso derruba também o próprio kernel (que está em RAM), então cada chamada precisa de uma ponte em RAM baixa.
- A tabela de dispositivos e o ID de máquina (`$FBB3 = $98` no TK2000) ainda não foram tratados.

### Nome TKProdos (pedido do usuário)

O nome oficial do porte será **TKProdos**. Onde o texto do código ou das telas couber sem mudar o tamanho (a entrada de diretório `PRODOS` **não** pode mudar, o boot procura por esse nome), troco as mensagens. Falta levantar as mensagens do carregador e do `BASIC.SYSTEM`; a primeira é `REQUIRES 64K`/`UNABLE TO LOAD PRODOS`. O nome do volume e do arquivo continuam `PRODOS` por compatibilidade, e o nome TKProdos aparece nos documentos, na tela de abertura e no repositório.

### Ferramentas novas no emulador

`--trace`, `--ring`, `--ring-at ADDR` (dump dos últimos 64 PCs quando o endereço é alcançado), BRK automático com registradores.

### Próximos passos

1. Entender o `BRK` em `$FB9E` (ver o estado da chave ROM/RAM nesse instante).
2. Tratar o segundo banco de `$D000`, os `$C081` e as pontes de chamada ao monitor.
3. Remendar o `BASIC.SYSTEM` (endereços do Applesoft, `$E000` → `$C2D0`).
4. Aplicar o nome TKProdos às mensagens.

## Segundo teste: o kernel e os dois bancos de `$D000` (10/12/2026)

**Causa do tropeço da v1.04.** O `BRK` não era a ROM em modo errado: o kernel do ProDOS guarda código diferente nos **dois bancos de `$D000`** do language card (por exemplo a rotina de disco em `$D10C` num banco e o código de inicialização em `$D100` no outro). Com a RAM plana de 64K do TK2000 só existe um banco, então a segunda cópia sobrescreve a primeira e o kernel salta para o meio de código errado (`JSR $D10C` caindo na inicialização). Isso confirma o que estava na lista de dívidas: **a rota de 64K puro exige realocar o conteúdo do banco 2**, o que é trabalho de verdade no kernel.

**Rota pela expansão de 128K (nova, muito mais barata).** O manual do TK2000 II descreve os registradores `$C080-$C08B` como um language card com bancos A/B de 4K em `$D000` (mesma lógica de acessos do Apple, inclusive o duplo acesso para habilitar escrita). Com a expansão emulada (`--ram128`, ligada depois do reset), o ProDOS 2.4.3 passa a funcionar **só com os dois remendos pequenos** (`$FB2F` → `$FB39` e o `HOME` do carregador). Resultado no emulador: o kernel é relocado, o MLI é instalado (`$BF00` = `JMP $BFB7`) e o ProDOS procura e começa a carregar o primeiro arquivo `.SYSTEM` do volume (o caminho `QUIT.SYSTEM` aparece em `$0280`). Os acessos a `$C082/$C083/$C08B` ficam originais.

**Cuidado importante (descoberta).** A rotina da ROM do TK2000 em `$EC79` (chamada por SETTXT) executa `STX $C088` com `$FF`, e a detecção em `$EF33` escreve `$05` em `$C088`. Se escrever em `$C088` ligasse a RAM de leitura como no language card do Apple, a ROM sumiria debaixo da própria execução. Logo, **escritas em `$C080-$C08F` não trocam de modo** no hardware real (só os acessos de leitura valem). O emulador agora ignora escritas nessa faixa. Isso também significa que o `STA $C0xx` que o ProDOS usa em alguns pontos não teria efeito; só vale o que o ProDOS faz com `LDA`/`BIT`, que é o grosso.

**Limites do que foi provado.** A semântica exata dos modos da expansão foi lida de um manual com OCR ruim e de nomes do `hw.def`; o emulador implementa o modelo do Apple language card, que é coerente com tudo o que se viu, mas **não foi conferido em hardware real** (e não há TK2000 com expansão e interface de disco disponível). O boot só foi levado até o `QUIT.SYSTEM`; falta ainda ver o BASIC.SYSTEM e o teclado/tela.

### Decisão que fica para o usuário

- **TKProdos exigindo a expansão de 128K:** funciona com quase nenhuma alteração, mas só serve para TK2000 II com a expansão (ou com a Saturn 128).
- **TKProdos para o TK2000 de 64K:** exige realocar o banco 2 de `$D000`, tratar os `$C081`, criar pontes para chamar o monitor e remendar o BASIC.SYSTEM. É a solução "para todos", bem mais trabalhosa.

### Próximos passos

1. Acompanhar o boot até o BASIC.SYSTEM e a tela (a tela de texto do TK2000 está na página gráfica `$2000`, que o ProDOS ocupa; precisa mover o texto para `$A000`).
2. Remendar `BASIC.SYSTEM` (Applesoft em `$C2D0` em vez de `$E000`).
3. Escolher entre as duas rotas acima.
4. Aplicar o nome TKProdos às mensagens (onde couber).

## Terceiro teste: rota de 64K, imagem do QUIT realocada (10/12/2026)

**O banco 2 de `$D000` era a imagem do QUIT.** A comparação dos dois bancos mostrou que o banco 2 só guarda 768 bytes em `$D100-$D3FF` (mais 1 byte em `$D000`). Não é código que roda ali: é a **imagem do código de QUIT, linkada para rodar em `$1000`** (seus operandos apontam para `$1254`, `$1270`, `$12FF`...). A rotina de QUIT do kernel (arquivo `$4E9C`) liga o banco 2, copia 3 páginas de `$D100` para `$1000` e salta para `$1000`. O banco 1 usa o mesmo `$D100-$D3FF` para tabelas de decodificação do disco. Por isso o conflito de 64K se resume a mudar de lugar uma imagem de 768 bytes, sem refazer código.

**Remendos novos (script `porte/patch_prodos_v1.04.py`):** a imagem do QUIT passa a ser carregada em **`$C400-$C6FF`** (RAM livre com a chave em `$C05B`); mudam o destino nas duas tabelas de carga do carregador (`$2337` e `$2346`, `$D1` → `$C4`) e a origem no copiador do QUIT (`$4EAB`, `$D1` → `$C4`).

**Resultado no emulador, com 64K puros (sem `--ram128`):** o carregador passa, o kernel é relocado e o **MLI funciona**. O registro de chamadas (`--mli-log`) mostra a sequência correta: `ON_LINE ($C5)`, `SET_PREFIX ($C6)`, quatro `READ_BLOCK ($80)` do diretório, `GET_FILE_INFO ($C4)` (dá `FILE NOT FOUND` ($46) para um arquivo, como esperado), e depois `OPEN ($C8)`, `GET_EOF ($D1)`, `READ ($CA)` e `CLOSE ($CC)` com sucesso. Todas as chamadas devolvem `A=00` e carry limpo, exceto o `$46` citado.

**Onde está o boot agora:** depois do `QUIT.SYSTEM`, a rotina de `$248C` abre, lê e fecha repetidamente o mesmo arquivo (`GET_EOF` devolve `$0038`), sem passar adiante; o boot ainda não chega a uma tela de prompt. Falta entender o porquê (pode ser o sistema carregado esperando recursos do Apple II+ que o TK2000 não oferece, ou a leitura de teclado/tela que depende da ROM).

### Ferramentas novas no emulador
`--mli-log` (registra cada chamada do MLI, parâmetros e resultado), `--dump-exp` (despeja a RAM da expansão de 128K), `--ring-at ADDR`, `--trace`, `--ring`.

### Próximos passos
1. Descobrir por que a rotina de `$248C` repete a leitura (ver o que o arquivo carregado faz depois de lido).
2. Remendar o `BASIC.SYSTEM` (Applesoft em `$C2D0` em vez de `$E000`) e tratar os dois `$C081`.
3. Mover a tela de texto para a página `$A000`.
4. Aplicar o nome TKProdos às mensagens.
