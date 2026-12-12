# Northtown: plano de início

Documento de partida do mundo jogável de **Northtown**, a cidade do CITY HELL. Substitui o nome provisório "Cidade X". Todos os conceitos em `assets/concepts/` estão aprovados pelo Rodrigo.

## Decisões já tomadas

- O nome da cidade é **Northtown**. "Cidade X" deixa de ser usado em textos novos.
- Todos os conceitos novos valem: mapa em três ilhas, prédios, elenco nomeado e variações de cidadãos e facções.
- A estética que o jogo tem hoje **não pode ser perdida**. O mapa novo herda o mesmo visual do mundo experimental anterior (ver "Guarda da estética").
- A demo atual (`scenes/main.tscn`, `scripts/alley_demo.gd`) fica intacta como referência.
- Nomes de estabelecimentos sempre genéricos, sem marcas reais.

## Conceitos aprovados (`assets/concepts/`)

| Arquivo | Conteúdo |
| --- | --- |
| `north-town.jpeg` | Mapa conceitual das três ilhas |
| `build-models.jpeg` | Prédios urbanos, industriais, científicos e de sobrevivência |
| `chars-npcs.jpeg` | Moradores, trabalhadores e facções (8 tipos) |
| `persons.jpeg` | Elenco nomeado: Roderick, Loren, Marcus, Iris, Nolan, June, Celine |
| `citizen-variants-1.jpeg` | 8 variações de civis e trabalhadores |
| `citizen-variants-2.jpeg` | 8 variações de facções, Platform Crew e Scavengers |

## O mapa

```
        Rodovia interestadual (ponte longa)
   Ilha CENTRAL ===================== comunidade do estadio
   urbana + estadio                         |
      |                                  ponte
   ponte pendente                           |
      |                              Ilha LESTE
   Ilha OESTE                        industrial + docas + queda
   serra + torre de radio
```

| Ilha | Conteúdo | Observações |
| --- | --- | --- |
| **Central** | Bairros residenciais, centro comercial, estádio, comunidade do estádio, praça, abrigos, bloqueios, estações de rádio | Maior parte do jogo. Reaproveita a lógica de quarteirões e lotes do mundo anterior |
| **Oeste** (cerca de 15%) | Serra com torre de rádio, estrada sinuosa, casarões de área nobre, estação de pesquisa cercada | Precisa de relevo. Primeira versão com platô plano, relevo real na fase 4 |
| **Leste** | Polo industrial, fábrica com chaminés, docas com guindastes, contêineres e navio, Canal da Bincal, trilho, subestação, local da queda (fogo e destroços) | Usa os armazéns que já existem mais peças novas |
| **Ligações** | Ponte pendente Central e Oeste, ponte curta Central e Leste (docas), rodovia interestadual com ponte longa ao norte | Pontes são mundo aberto: o jogador atravessa |

Escala: 1 unidade = 1 m. Origem na Praça Central. Estimativa inicial: ilha Central cerca de 700 x 600 m, Oeste e Leste cerca de 450 x 450 m cada, rio entre 60 e 120 m.

## Estado do repositório (importante)

- O mundo experimental da Cidade X (cena, script do mundo, setores baked, depuração) foi **arquivado** no ramo `backup/cidade-x-experimentos`. O ramo ativo `etapa1-mundo-editavel` não tem esses arquivos.
- Ficaram no ramo ativo: `tools/maps/build_cidade_x.py`, `assets/data/cidade_x_map.json`, `shaders/cidade_x_sidewalk.gdshader`, os catálogos `catalog_commercial` e `catalog_residential` e o painel de debug.
- O código mais recente do mundo (câmera livre, painel de debug, chuva, faróis, luzes de lojas) está no ramo de backup em `scripts/worlds/cidade_x_world.gd`.
- Northtown nasce em arquivos **novos**, sem sobrescrever nada: `scripts/worlds/northtown_world.gd`, `scenes/worlds/northtown.tscn`, `tools/maps/build_northtown.py`, `assets/data/northtown_map.json`. O código do backup é copiado para lá e adaptado.
- `scenes/world/city_static.tscn` é do BigBig. Ninguém edita sem combinar com ele.

## Guarda da estética (não pode regredir)

O mundo novo precisa continuar com tudo isto, igual ao que o Rodrigo viu rodando:

1. Render em `1280x720` com pós-processo pixel (`pixel_post.gdshader`) e camada de atmosfera (`hd_atmosphere.gdshader`).
2. Noite chuvosa, névoa leve, poças com reflexo, ciclo dia e noite (`T` pula de fase), trovão e chuva com áudio.
3. Postes âmbar com halo, luzes quentes de lojas, faróis de carros, lanterna do jogador.
4. Asfalto contínuo, calçada com meio-fio alinhada ao quarteirão, grama chapada na paleta, árvores hi-bit.
5. Biblioteca fechada de materiais e paleta única (`assets/textures/materials/`), sem ruído aleatório, albedo branco no máximo cerca de 70% e rugosidade a partir de 0.78.
6. Câmera isométrica com zoom, painel de debug (`F1`) com Voar e Câmera Livre, carregamento por pedaços de 100 m acompanhando jogador ou câmera.
7. Toda captura de avaliação com FX ligado, vista pelo agente antes de reportar.

Teste de aceite visual de cada fase: capturar a mesma rua noturna do mundo anterior no mundo novo e comparar lado a lado.

## Fases

| Fase | Entrega | Dono |
| --- | --- | --- |
| 1 | Gerador do mapa de 3 ilhas, terra e água, pontes, vias, quarteirões e lotes da ilha Central, estádio e praça, jogável com a atmosfera atual | Claude |
| 2 | Ilha Leste: docas, contêineres, guindastes, navio, fábrica, trilho, local da queda | Claude |
| 3 | Prédios da prancha: mini mercado, farmácia e clínica, apartamentos, sobrado popular | BigBig |
| 4 | Ilha Oeste com relevo, estrada sinuosa, casarões, estação de pesquisa e torre de rádio | Claude |
| 5 | Prédios industriais e de sobrevivência: galpão, estação de pesquisa, estádio refúgio, refúgio móvel do jogador | Claude, com BigBig nos props |
| 6 | Elenco e população: 8 moradores, 8 facções, 16 variações, 7 nomeados no sistema modular de NPCs (`docs/NPC_MODULAR.md`) | A definir pelo Rodrigo |
| 7 | Posicionamento de NPCs, inimigos, itens e abrigos nas ilhas | Claude e BigBig |

## Divisão de trabalho

**Claude**: gerador do mapa, mundo jogável, ilhas, água, pontes, estádio, ilha Leste, ilha Oeste, atmosfera, carregamento por pedaços.

**BigBig**: prédios urbanos da prancha `build-models.jpeg` (mini mercado, farmácia e clínica, apartamentos, sobrado popular), em Blender, com LOD, colisão fora do GLB, pivô no chão, 4 lados acabados, na pasta `assets/models/northtown/`. Props urbanos de apoio (varal, escada de incêndio, caixa d'água, letreiros luminosos). Não edita o mundo, só entrega modelos.

**NPCs**: ainda sem responsável. O Rodrigo decide.

## Regras de entrega (valem para todos)

- `1 unidade = 1 m`, `64 px/m`, `filter_nearest_mipmap`, pivô no chão, `export_yup`.
- Só os 13 materiais da biblioteca e as cores da paleta. Sem textura de ruído.
- LOD obrigatório em prédios. Colisão em caixas, fora do GLB.
- Nomes genéricos de estabelecimentos (por exemplo Farmácia Central, Mini Mercado).
- Nunca usar travessão. Commits simples, sem parênteses e sem vírgulas.
- Depois de exportar GLB, rodar o Godot em modo headless para importar e conferir que não há erro.

## Pendências e riscos

- Relevo da ilha Oeste exige altura no terreno, colisão e posicionamento de lotes sobre encosta. Por isso fica para a fase 4.
- O estádio, os guindastes, o navio, os contêineres e as pontes não existem como modelos. Na primeira versão entram formas simples procedurais marcadas como provisórias, e depois viram modelos de Blender.
- Os prédios públicos antigos (hospital, delegacia, creche, biblioteca, fórum, correios, terminal) não aparecem nos conceitos. Ficam em segundo plano até o Rodrigo decidir se entram.
- O `AGENTS.md` pede "resolução cheia nativa", mas o jogo roda hoje em `1280x720` para ficar igual à demo. Manter assim até o Rodrigo decidir diferente.
