# Produção de Assets: Doc Técnico (CITY HELL)

A atmosfera da cena está aprovada. Este documento define as regras técnicas e a ordem de produção dos assets definitivos (cenário, veículos e personagens) a partir das artes do time, seguindo `docs/ART_DIRECTION.md`.

## Regras comuns

| Item | Regra |
| :--- | :--- |
| **Escala** | `1 unidade = 1 metro` em tudo |
| **Densidade de texel** | `64 px por metro`, conferida com textura xadrez |
| **Filtro de textura** | Nearest com mipmaps (`Sampling -> Filter = Nearest Mipmap` no Godot, `mipmaps/generate=true`) |
| **Pintura** | Hi-bit: cores chapadas, gradientes suaves e desgaste pintado |
| **Brancos** | Albedo em torno de `70%` e rugosidade alta |
| **Exportação** | glTF binário (`.glb`) do Blender para o Godot (`export_yup=True`, pivô no chão `y = 0`) |
| **Colisão** | Formas simples (caixas, cápsulas), nunca a malha visual |
| **LOD** | Obrigatório nos prédios |
| **Lados** | Todo asset pronto dos 4 lados, porque a câmera gira livremente |

## Cenário: kit modular

Casas, comércios e prédios são montados com peças que encaixam numa grade, não modelados um a um. Umas 20 a 30 peças montam a rua inteira.

- **Grade**: módulos de `1 m` ou `2 m` de largura, pé-direito de `3 m`.
- **Peças**: paredes com e sem janela, portas de enrolar, toldos, marquises, platibandas, muros, grades, calçada, meio-fio, postes com fiação.
- **Variedade pela textura**: cor de pintura, desgaste, pichação e letreiros trocáveis.
- **Fachadas com fundo pronto**: todos os 4 lados acabados, porque a câmera gira.
- **Silhuetas ao fundo**: prédios distantes podem ser simples, mas precisam de forma de prédio, não caixas cinzas.
- **Chão**: faixas de pedestre com branco sujo (`~70%`) e desgaste, nunca limpas.

## Veículos

Cada veículo é um modelo low-poly com rodas separadas, e as variações ficam na textura.

- **Modelos**: Gol, Uno, Kombi e moto como base.
- **Variações de textura**: cor e estado (inteiro, batido, enferrujado, abandonado).
- **Rodas separadas**: objetos independentes para girar ou ficarem tortas e murchas nos abandonados.
- **Faróis e lanternas**: material emissivo onde o carro estiver ligado.

## Elenco

As folhas de personagem são fotorrealistas e servem para forma, silhueta, cores e figurino, não para detalhe fino. A `64 px/m`, um personagem de `1,75 m` tem cerca de `112 pixels` de altura de textura, e o rosto fica com `12 a 16 pixels`. Cada personagem é reduzido aos 2 ou 3 traços que o identificam, exagerados.

| Personagem | Traços que precisam ler de longe | Base |
| :--- | :--- | :--- |
| **Roderick** | Aparelho de pulso com pixel emissivo, mochila grande, jaqueta escura | Masculina |
| **Loren** | Óculos (2 a 3 pixels escuros marcados), cabelo com ombré claro nas pontas, bolsa lateral | Feminina |
| **Traje ácido** | Painéis amarelos contra o preto, máscara de gás, capuz | Masculina (roupa e capacete) |
| **Zumbi magro** | Costelas e magreza na silhueta, short rasgado | Zumbi |
| **Zumbi elétrico** | Veias com textura emissiva ciano | Zumbi |
| **Brutamontes** | Silhueta: ombros e braços enormes | Própria |

Com a câmera isométrica vendo de cima, **cabeça, ombros e mochila** são o que mais aparece e recebem mais cuidado.

### Folhas oficiais e consistência entre vistas

Folhas oficiais em `docs/refs/`:
- `char_sheet_roderick.jpg` (frente, lado esquerdo e costas): **vista oficial fixada**. Jaqueta escura com mangas arregaçadas até o antebraço sobre camisa polo escura, **aparelho de pulso no antebraço esquerdo** (com pixel emissivo na tela), **mochila tática escura grande** nas costas (alça com fivela no peito esquerdo), **bolsa presa na coxa direita**, calça cargo escura e botas marrons gastas.
- `char_sheet_loren.jpg` (frente, lado esquerdo e costas): **vista oficial fixada**. Óculos escuros redondos (2 a 3 pixels marcados), cabelo castanho longo ondulado com ombré claro nas pontas, jaqueta e calça cargo verde-oliva sobre camiseta cinza escura, **bolsa lateral marrom no quadril esquerdo**, bolsinho com 2 frascos verdes no quadril direito e mochila escura compacta nas costas.
- `char_sheet_traje_acido.jpg` (frente, lado direito e costas): **vista oficial fixada**. Capuz escuro, máscara de gás de dois filtros + óculos de proteção, jaqueta impermeável com **painéis amarelo-ocre contra ombros, peito superior, bolsos e carcela pretos**, luvas longas de borracha preta, calça impermeável cinza escura com tiras nos joelhos/tornozelos e mochila preta roll-top.
- `char_sheet_criaturas_apose.jpg` (frente A-pose): zumbi magro, brutamontes e zumbi elétrico (veias emissivas ciano/amarelo-branco no peito e braços).

### Pendências nas folhas

- [ ] Gerar vistas de lado e de costas das três criaturas, principalmente do brutamontes.
- [x] Conferir a consistência entre vistas (bolsos, alças, aparelho de pulso) e fixar a vista oficial quando divergirem (fechado para Roderick, Loren e Traje Ácido com as folhas acima).

As vistas não são ortográficas perfeitas: no Blender, o alinhamento é feito pela altura total e pelas linhas de ombro, cintura e joelho, sem copiar contorno a contorno.

## Esqueletos e malhas base

Todos os personagens usam a mesma hierarquia de ossos humanoide, para as animações do Mixamo funcionarem em todos via retarget no Godot (`BoneMap` + `SkeletonProfileHumanoid`).

- **Base masculina**: Roderick e traje ácido (o traje pode ser roupa e capacete sobre a base).
- **Base feminina**: Loren.
- **Base zumbi**: zumbi magro e zumbi elétrico, mudando só a textura.
- **Brutamontes**: mesma hierarquia, proporções próprias e animações próprias (andar pesado, golpes). Fica de fora das interações de carregar no ombro.
- **Animações pareadas** (ombro, apoiar colega): precisam de ajuste por combinação de corpos, já que masculina e feminina têm proporções diferentes.
- **Contagem de triângulos**: **3 a 5 mil triângulos** por personagem; o brutamontes pode chegar a uns **6 mil**.

## Fluxo de modelagem de personagem

1. Colocar frente e lado da folha como *image planes* nas vistas ortográficas do Blender.
2. Fazer o **blockout** a partir da malha base, ajustando proporções à folha.
3. Fazer a **low-poly final** dentro da contagem de triângulos (3 a 5 mil; brutamontes até 6 mil).
4. Abrir **UV com densidade de `64 px/m`**, conferida com textura xadrez.
5. **Pintar a textura** no estilo hi-bit (Blender Texture Paint ou layout de UV no Aseprite), com a paleta puxada da folha.
6. Fazer o **rig** no esqueleto comum (Rigify ou Mixamo).
7. Exportar em `.glb` e testar no Godot, na câmera isométrica e na 3ª pessoa, sob a iluminação noturna.

Ferramentas de imagem para 3D podem dar um rascunho rápido a partir das folhas, mas a retopologia low-poly e a textura pixelada são manuais.

## Ordem de produção

Roderick vem primeiro: ele substitui o personagem atual e valida o fluxo inteiro antes do resto.

- [x] **1. Roderick** (base masculina: `assets/models/roderick_v4.glb`, 4.809 tris, `64 px/m` conferido com xadrez, testado em isométrica e 3ª pessoa sob iluminação noturna)
- [x] **2. Kit modular do quarteirão do mercadinho**: 22 peças-base + 10 variantes `LOD1` em `assets/models/modular/`, 4 texturas `128×192` (`64 px/m`, `Nearest Mipmap`) em `assets/textures/modular/` e guia `tools/blender/MODULAR_KIT_LOD.md` (entregue por **Luna**)
- [x] **3. Veículos definitivos**: `assets/models/vehicles/{car_gol,car_uno,car_kombi,moto}.glb` (1.512 a 1.692 tris, rodas separadas `wheel_*`, faróis/lanternas emissivos), 64 texturas `512×256` em 4 cores × 4 estados e `scripts/vehicle_spawner.gd` (entregue por **Claude**)
- [x] **4. Loren** (base feminina: `assets/models/loren.glb`, 4.700 tris, `64 px/m`, óculos marcados, cabelo ombré, bolsa lateral e frascos)
- [x] **5. Traje ácido** (sobre a base masculina: `assets/models/acid_suit.glb`, 3.664 tris, `64 px/m`, painéis amarelos, capuz e máscara de gás)
- [x] **6. Criaturas**: `zombie_thin.glb` (3.759 tris), `zombie_electric.glb` (3.759 tris, mesma malha base com veias emissivas ciano) e `brute.glb` (5.258 tris, 2,15 m, proporções e animações próprias)
- [x] **7. Integração na cena principal**: veículos definitivos (`VehicleSpawner`), itens coletáveis (`ItemSpawner`), criaturas e traje ácido com emissivo preservado, kit modular com `LOD0`/`LOD1` no horizonte/pátio e parâmetro global `acid_decay` (`0.0` a `1.0`) integrados e validados no Godot 4.8
