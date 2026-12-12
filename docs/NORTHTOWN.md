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

## Escala e densidade (decisão do Rodrigo)

- Mapa todo com cerca de 2 km por 2 km (a água entra na conta). Prédios, ruas e quarteirões ficam do tamanho de hoje: 1 unidade = 1 m, quarteirão de cerca de 62 m por 34 m, rua de cerca de 12 m.
- O desenho do conceito vale cerca de 1,42 m por quadradinho. A Ilha Central fica com cerca de 1,6 km por 1,3 km.
- Como os prédios não crescem, o mapa ganha mais quarteirões do que o desenho mostra: cada quarteirão do desenho vira uns 4 quarteirões de hoje.
- Os nomes das ilhas seguem o desenho. No chão real, a Ilha Oeste fica ao sul da Central e a Ilha Leste fica a leste.
- Cada prédio de comércio tem interior explorável. Os interiores são do BigBig.
- Atenção: as posições do `docs/northtown/ilha_central_disposicao.json` estão na escala antiga (0,75 m por quadradinho). Multiplique por 1,9 para o mapa de 2 km.

## Onde paramos e o que fazer agora (é exatamente isto)

**Pronto (fase 1, parte do mapa):**
- `tools/maps/northtown_coast.py` lê `assets/concepts/north-town.jpeg` e grava o contorno das 3 ilhas em `assets/data/northtown_coast.json`.
- `tools/maps/build_northtown.py` lê esse contorno e grava `assets/data/northtown_map.json` (ilhas, ruas, pontes, quarteirões, lotes) e a planta `docs/maps/northtown_jogo.png`.
- Resultado: mapa de 2 km, 309 quarteirões (293 na Ilha Central e 16 industriais na Leste), cerca de 3.000 lotes, 3 pontes (rodovia 196 m, Oeste 280 m, Leste 268 m), estádio e estacionamento reservados, Mini Mercado e Farmácia Central do BigBig já usados nos lotes do centro.
- Origem do jogo na Praça Central. `x` para leste, `z` para o sul.

**Falta, nesta ordem:**
1. Criar `scripts/worlds/northtown_world.gd` e `scenes/worlds/northtown.tscn`, copiando e adaptando o mundo antigo da branch `backup/cidade-x-experimentos` (`git show backup/cidade-x-experimentos:scripts/worlds/cidade_x_world.gd`). Trocar o chão plano por terra nos polígonos das ilhas e água em volta. Desenhar as 3 pontes. Colocar estádio e estacionamento provisórios.
2. Manter toda a guarda da estética acima. Conferir com Godot em modo headless (zero erro) e com capturas de janela com FX ligado, comparando uma rua noturna com a da Cidade X.
3. Deixar o mapa mais vivo e menos reto: avenidas largas, curvas, parques maiores. Hoje a grade é uniforme.
4. Ilha Leste: docas, contêineres, guindastes, navio, fábrica, trilho e local da queda (fase 2). Hoje só tem os quarteirões industriais.
5. Ilha Oeste com relevo (fase 4). Hoje está vazia.
6. Ligar as entradas dos interiores do BigBig nos prédios de comércio (padrão de `scripts/building_interiors.gd`).
7. Elenco e população (fase 6) depende do Rodrigo.

**Como regerar o mapa:** `python3 tools/maps/northtown_coast.py` e depois `python3 tools/maps/build_northtown.py`. O desenho só entra pelo contorno. Tudo o mais vem das regras do gerador.

**Escala para o BigBig:** as posições do `docs/northtown/ilha_central_disposicao.json` estão na escala antiga. Para o mapa de 2 km, multiplicar por 1,9. O que vale agora é o `northtown_map.json`.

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
