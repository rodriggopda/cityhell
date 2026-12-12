# NPCs humanos modulares (propostas de aparência)

Sistema para gerar variedade de civis sem modelar um personagem por vez. Dois corpos base (masculino e feminino) compartilham o rig de 65 ossos e as animações dos humanos do jogo. Cabelo, roupa e acessórios são peças separadas, ligadas ao mesmo esqueleto, e a cor de cada peça é aplicada na hora no Godot.

**Nada aqui é canônico.** Iris, Nolan, June, Celine e Marcus continuam nomes provisórios e não estão ligados a nenhuma aparência. As receitas abaixo são propostas de visual para NPCs de fundo. A criatura não foi modelada.

## Resultado

- 2 kits: `assets/models/npc/npc_kit_male.glb` (51 peças, ~2,7 MB) e `npc_kit_female.glb` (52 peças, ~3,2 MB). 1,87 m, pivô no chão, 1 unidade = 1 m.
- 1 atlas neutro 512x512 por kit a 64 px/m (cinza 0,70). A cor final = cinza x tintura, então todo albedo fica abaixo de 0,72.
- Animações dos humanos incluídas (idle, walk, run, sprint, attack, hit, death, jump, roll, crouch, climb, slide).
- Triângulos por NPC visível: mínimo 3312, média 4127, máximo 4846 (alvo do projeto: 3 a 5 mil).
- Catálogo de 60 looks distintos, cada par difere em pelo menos 6 dos campos de aparência:
  - `docs/previews/npc/npc_looks_60_front.png` (frente)
  - `docs/previews/npc/npc_looks_60_back.png` (costas)
  - `docs/previews/npc/npc_looks_60_iso.png` (ângulo isométrico do jogo)
  - `docs/previews/npc/npc_looks_60.txt` (receita de cada número)
- Catálogo de 20 crianças: `docs/previews/npc/npc_kids_20_front.png`, `_back.png`, `_iso.png` (`godot --path . --script scripts/npc_preview.gd -- 20 res://docs/previews/npc 5 kids`)

## Módulos

| Grupo | Peças | Observação |
|---|---|---|
| Corpo | pele (cabeça, braços, panturrilhas) | 6 tons de pele e 6 tipos de corpo (veja abaixo) |
| Camisa interna | shirt | 6 cores neutras, aparece no colarinho |
| Cima | tee, tee larga, long, tank, moletom, jaqueta, puffer, colete, jaleco, vestido (só feminino) | 10 cores. Jaleco sempre branco acinzentado. Vestido usa a mesma cor na saia |
| Baixo | slim, baggy, cargo (com bolsos), bermuda, cropped (até a canela), boca larga, saia (só feminino) | 6 cores. Saia e jaleco têm barra solta que acompanha as pernas |
| Sapatos | bota, tênis, sapato baixo | 4 cores |
| Cabelo | buzzed, parted, swept, bob, mid, long, puff, coque, cacheado, trança; barba (só masculino); careca | 7 cores. Masculino: buzzed, parted, swept, bob, puff, careca. Feminino: parted, swept, bob, mid, long, puff, buzzed |
| Cabeça | boné, gorro, chapéu de aba, capacete de obra, headset, óculos redondo, óculos quadrado | chapéus e capacete não combinam com cabelo volumoso (puff, cacheado) nem coque |
| Rosto | 4 sobrancelhas (fina, grossa, arqueada, brava) ou nenhuma; 3 narizes (pequeno, comprido, largo) ou o da pele base | sobrancelha usa a cor do cabelo, nariz usa a cor da pele |
| Costas e cintura | mochila pequena, mochila grande, bolsa transversal, pochete, cinto, cachecol | pochete só com jaqueta ou colete; sem mochila nem bolsa com puffer |

Peças escondidas ficam com `visible = false`, então o custo em triângulos é só o do que aparece.

## Tipos de corpo

Os tipos de corpo não usam malhas novas: o jogo muda a escala de alguns ossos na hora de montar o NPC (as animações não mexem em escala, então andar, correr, rolar e agachar continuam funcionando).

| Tipo | Como é |
|---|---|
| standard | proporção base |
| slim | tronco e membros mais finos |
| stocky | tronco largo e fundo, braços e coxas grossos, um pouco mais baixo |
| broad | ombros largos, porte atlético |
| tall | alto e esguio |
| teen | adolescente: mais baixo, cabeça um pouco maior em proporção |
| kid | criança (1,15 a 1,40 m): cabeça grande, pernas curtas. Não entra no sorteio normal, só quando pedida (`random_recipe(seed, true)`), pensada para abrigos e safe zones |

Cada NPC ainda sorteia o comprimento das pernas (0,95 a 1,06), a largura e a altura da cabeça, e a altura geral dentro da faixa do tipo. 

## Quantas combinações

Só com sexo (2), corpo (6), pele (6), cabelo (8 a 9 estilos x 7 cores), cima (9 x 10), baixo (6 x 6), sapato (3 x 4), sobrancelha (5) e nariz (4) já são centenas de milhões de combinações. Acessórios multiplicam isso. As regras de compatibilidade cortam combinações sem sentido (bermuda ou saia com puffer, mochila com puffer, chapéu com cabelo volumoso, cinto com vestido ou jaleco, coque com cabelo curto).

Para fugir de clones, `NpcAppearance.distance` conta em quantos campos duas receitas diferem e o catálogo exige pelo menos 6.

## Como usar

```gdscript
var recipe := NpcAppearance.random_recipe(seed)   # proposta aleatória e repetível
var npc := NpcAppearance.build(recipe)             # Node3D com rig, peças visíveis e idle tocando
add_child(npc)
```

Uma receita é um Dictionary simples (sexo, pele, cabelo, cores, cima, baixo, sapato, acessórios), fácil de salvar em JSON. O jogo pode trocar o material (por exemplo o toon hi-bit de `scripts/alley_demo.gd`) definindo `NpcAppearance.material_factory`.

## Como regenerar

```
blender -b --python tools/blender/build_npcs.py -- male female
godot --headless --path . --import
godot --path . --script scripts/npc_preview.gd -- 60
```

`build_npcs.py` reaproveita `tools/blender/build_characters_rigged.py` (rig, animações, atlas a 64 px/m). O preview escolhe looks distintos por varredura de sementes e grava as imagens e o `.txt` das receitas.

## Limites conhecidos

- Os olhos continuam dois traços escuros pintados no atlas da pele. A 64 px/m a região do olho tem cerca de 3 pixels e a câmera do jogo fica longe, então variar a pintura quase não aparece. O rosto varia por sobrancelha, nariz, proporção da cabeça, cabelo, barba, óculos e tom de pele.
- Jaqueta, colete e jaleco saem de frente fechada. A abertura de zíper ficou serrilhada e foi retirada.
- Saia, vestido e barra do jaleco acompanham as pernas, mas em passadas muito largas (corrida, rolamento) a perna pode atravessar um pouco a barra.
- O atlas de cada kit está cerca de 96% (masculino) e 91% (feminino) cheio. Novas peças grandes exigem reduzir outras ou subir para 1024.
- Alguns tecidos têm manchas das tiras vermelhas e douradas do atlas original (jaqueta e colete). Dá para limpar repintando.
- Criança só aparece quando pedida, com combinações restritas (sem barba, jaleco, capacete ou cinto, só mochila pequena, cabelo sem grisalho, rosto suave). Fica a decisão de design de onde usar (abrigos e safe zones). Ela é pensada como NPC sem combate.
- Idoso curvado exige tratar a animação, porque ela sobrescreve a rotação da coluna.

## Falta fazer

- Ligar o shader toon hi-bit do jogo via `material_factory` (hoje usa material padrão com filtro nearest e mipmaps).
- Spawner e comportamento dos NPCs, colisão, e teste dentro do jogo rodando.
