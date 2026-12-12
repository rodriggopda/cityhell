# CITY HELL - Lista de Armas (Brancas e de Fogo)

Catalogo oficial de armas para modelagem ou adaptacao no Blender 5.3 seguindo a direcao de arte realista 2.5D Aranhaverso (`docs/ART_DIRECTION.md`): proporcoes reais, silhueta legivel em camera isometrica 2:1 e 3a pessoa, zero cartoonesco, texturas pixeladas `TEXTURE_FILTER_NEAREST` prontas para `shaders/hibit_toon.gdshader`.

## Armas Brancas (Corpo a Corpo)

| Arma | Onde encontrar | Perfil de combate | Observacao de modelagem |
| :--- | :--- | :--- | :--- |
| **Pe-de-cabra** | Inicial (Roderick) / Oficina | Equilibrado, arromba caixas/portas | Barra de aco azul-escuro com ponta curva gasta |
| **Chave de grifo pesada** | Oficina Marcos | Lenta, dano alto e muito impacto | Cabo vermelho desgastado, mordente metalico grande |
| **Facao de mato (Tramontina)** | Mini Mercado / Quintais | Medio, cortes rapidos | Lamina longa escurecida, cabo preto rebitado |
| **Cano de ferro** | Becas / Oficina / Construcao | Alcance bom, facil de achar | Cano galvanizado com rosca e ferrugem nas pontas |
| **Taco de beisebol (madeira/aluminio)** | Casas / Carros / Praca | Medio, empurrao forte | Madeira envernizada gasta ou aluminio amassado |
| **Martelo de carpinteiro** | Oficina / Caixa de ferramentas | Curto e rapido, quebra vidros | Cabo de madeira crua, cabeca de aco escura |
| **Faca de cozinha / Canivete** | Mini Mercado / Farmacia | Muito rapida, alcance curto | Silhueta limpa para ataques velozes ou emergencia |
| **Machado de bombeiro** | Delegacia / Caminhao / Corredor | Duas maos, lento, dano altissimo | Cabeca vermelha riscada, cabo longo de madeira |
| **Cassetete policial (Tonfa)** | Delegacia (1o DP) | Rapido, atordoamento/empurrao | Polimero preto fosco com alca lateral |

## Armas de Fogo (Brasil Anos 90 / Delegacia)

| Arma | Calibre | Onde encontrar | Perfil de combate | Observacao de modelagem |
| :--- | :--- | :--- | :--- | :--- |
| **Revolver Taurus .38** | .38 SPL (6 tiros) | Delegacia (balcao/gavetas) / Carros | Preciso, recarga lenta, confiavel | Tambor aparente, cabo de madeira marrom, aco oxidado |
| **Pistola Imbel / Taurus PT-92** | 9mm (15 tiros) | Delegacia (Arsenal) / Policiais | Rapida, boa cadencia e recarga | Ferrolho quadrado classico anos 90, corpo preto fosco |
| **Espingarda Pump Boito / CBC 12** | Cal. 12 (6+1 cartuchos) | Delegacia (Rack do Arsenal) | Devastadora de perto, muito recuo | Coronha de madeira escura, telha pump, cano longo |
| **Carabina Puma .38 / .357** | .38 / .357 (8 tiros) | Delegacia / Fazenda / Interior | Medio alcance, cadencia por alavanca | Coronha de madeira, caixa da culatra em aco escovado |
| **Submetralhadora MT-12 / Uru** | 9mm (30 tiros) | Delegacia (Cofre / Capitulos avancados) | Rajada curta, controle de horda | Visual industrial brasileiro anos 90, carregador reto |
| **Rifle FAL / Para-FAL 7.62** | 7.62mm (20 tiros) | Bloqueios militares / Fim de ato | Dano pesado, municao rara | Coronha dobravel ou longa, guarda-mao escuro |

## Padrao tecnico para importar/editar no Blender
- Origem `(0, 0, 0)` exatamente na **empunhadura da mao direita** (`hand_r`), cano/ponta apontando para `+Z` ou `-Z` padronizado no `player_3d.gd`.
- Escala real em metros (ex.: revolver `~0.24 m`, pe-de-cabra `~0.65 m`, espingarda `~0.98 m`).
- Malha limpa low-mid poly realista (300 a 1.500 tris por arma), texturas `128x128` ou `256x256` em `NEAREST` sem brilho plastico.
- Destino dos arquivos: `assets/models/weapons/<nome>.glb` (fontes baixadas para edicao em `assets/raw/weapons/`).
