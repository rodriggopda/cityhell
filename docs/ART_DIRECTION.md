# Direção de Arte - CITY HELL (Técnica Valheim + Concept Hi-Bit)

## Visão Geral

**CITY HELL** usa a **técnica de render do Valheim** combinada com a **direção de arte do concept da rua do mercadinho** (`docs/refs/scene_04_cidade.png`): assets 3D low-poly com texturas pixeladas pintadas no estilo hi-bit, iluminação moderna em resolução cheia e noite urbana brasileira chuvosa no **Godot 4.8 (Forward Plus)**.

- **Referência principal de cena e atmosfera**: `docs/refs/scene_04_cidade.png`
- **Referências de personagens**: `docs/refs/roderick_front.png`, `roderick_back.png`, `roderick_action.png`, `roderick_3d_apose.jpg`, `loren_front.png`, `loren_back.png`, `loren_action.png`, `loren_3d_apose.jpg`, `crawler_3d_apose.jpg`, `acid_suit.png`
- **Referências 3D de veículos**: `docs/refs/corsa_3d_ref.jpg`, `uno_3d_ref.jpg`, `moto_3d_ref.jpg`

## Pilares Visuais (não negociáveis)

1. **Render em Resolução Cheia (Técnica Valheim)**:
   - O "pixelado" mora **apenas nas texturas**, nunca em downscale de tela. Ficam de fora: render em `640x360`, snap de câmera e rotação travada em 4 ângulos fixos.
   - **Densidade de texel uniforme**: **`64 px por metro`** em tudo (cenário, props e personagens; ex.: texturas `128x128` com `uv_scale = 0.5`).
   - **Filtro `Nearest Mipmap` obrigatório**: todos os materiais 3D usam `filter_nearest_mipmap` e todas as texturas importam com `mipmaps/generate=true` para manter os pixels nítidos de perto sem cintilação à distância.
   - **Pintura hi-bit**: gradientes suaves dentro das formas, luz e sombra levemente pintadas na própria textura, paleta limitada e levemente dessaturada (a cor final vem do color grading), quase sem dithering. Desgaste em tudo: sujeira, musgo, manchas, rachaduras e pichação.
   - **Materiais claros com controle**: carros brancos e paredes claras com albedo em torno de **70%** e rugosidade alta (`>= 0.76`) para não estourarem sob os postes.
   - **Vegetação em cartões**: grama e folhas como planos com textura recortada (alpha pixelado), nunca geometria densa.
   - **Contorno sutil**: pós-processamento por profundidade e normal (`shaders/pixel_outline_3d.gdshader`) escurecendo levemente as silhuetas em resolução cheia.

2. **Iluminação Moderna e Noite Urbana Brasileira (`WorldEnvironment`)**:
   - **Lua**: `DirectionalLight3D` fraca azul-acinzentada com sombra; ambiente **azul escuro** (nunca preto), mantendo personagem e silhuetas sempre legíveis.
   - **Luzes quentes**: `OmniLight3D` âmbar nos postes e dentro das lojas, `SpotLight3D` com sombra presa na mão da lanterna e letreiros emissivos controlados.
   - **Atmosfera Valheim**: **névoa volumétrica leve** pegando a luz dos postes sem achatar profundidade, **SSAO** para assentar objetos no chão, **SSR** para reflexos nas poças e asfalto molhado (`shaders/wet_asphalt.gdshader`), **glow (bloom)** moderado e **tonemap ACES** com exposição controlada.
   - **Color grading**: sombras puxadas para azul/teal e luzes para âmbar (`shaders/pixel_post.gdshader`).
   - **Chuva**: partículas finas em leve diagonal, alpha baixo e respingos no chão (`shaders/hd_atmosphere.gdshader` + `wet_asphalt.gdshader`).

3. **Câmera Livre (Isométrica Próxima + 3ª Pessoa)**:
   - **Isométrica próxima (`camera.size ~ 8.4`)**: o personagem é o protagonista do quadro, sem câmera alta estilo maquete.
   - **Rotação livre em torno do personagem** (mouse direito/meio, `Q`/`R`, `RS` no controle), mantendo a **inclinação vertical fixa (`-30°`)** na isométrica.
   - **3ª Pessoa (`C`)**: segunda opção de exploração, fluida e sem tremido.
   - **Oclusão estilo Project Zomboid**: paredes e copas de árvore que tapam o personagem ganham recorte automático perto dele (`hibit_toon.gdshader` e `hibit_toon_cutout.gdshader`) sem furar sombras.
   - **Produção 360°**: todo asset precisa estar completo dos 4 lados (fundos de prédio, traseira de carro, outro lado do poste) e letreiros entram no level design sabendo que podem ser vistos por trás.

4. **Personagens, Esqueleto Compartilhado e Animações**:
   - **Rig único**: jogador e NPCs compartilham o **mesmo esqueleto e as mesmas proporções** (requisito número um para animações pareadas). Corpo base modular low-poly (**~2 a 5 mil triângulos**, texturas a `64 px/m` com `Nearest Mipmap` e pintura hi-bit) com cabeças, cabelos, roupas e acessórios trocáveis.
   - **Animação sempre fluida** (como no Valheim), sem trava ou opção de 12 FPS.
   - **Camadas no Godot (`AnimationTree`)**:
     - `BlendSpace1D` para locomoção (`idle` -> `walk` -> `run` -> `sprint`) dentro de `AnimationNodeStateMachine` (normal, agachado, no ar, ataque, carregando).
     - Nós `Blend2` com filtro de máscara de ossos só no tronco ou no braço (atirar, carregar, lanterna sobre qualquer locomoção).
   - **Lanterna estável na corrida**: pose assada no Blender (`tools/blender/build_characters_rigged.py`) via IK no braço esquerdo (Empty filho da raiz acompanhando o corpo sem torção do tronco) + Track To no pulso + Bake Action com Visual Keying (`lantern_idle`, `lantern_walk`, `lantern_run`, `lantern_sprint`, com leve balanço extra na corrida explosiva). No Godot, entra no `Blend2` filtrado nos ossos do braço esquerdo com `SpotLight3D` presa direto em `hand_l`.
   - **Sistema de itens por categoria e IK**: `peso (kg)`, `categoria` (`pequeno` 1 mão, `grande` 2 mãos na frente, `acima da cabeça` abaixo de peso limite), `arremessavel`/`carregavel` e dois `Marker3D` de pega (mão esquerda e direita) conduzidos por IK de dois ossos.
   - **Animações pareadas com NPCs** (carregar no ombro e apoiar/andar juntos): duas animações feitas juntas no Blender com mesmo número de quadros, ponto de sincronização e alinhamento exato do NPC no início.
   - **Origem**: Mixamo (retarget via `BoneMap` + `SkeletonProfileHumanoid`) e bibliotecas CC0 como base; animações específicas (ombro, apoiar colega, acima da cabeça, braço da lanterna) ajustadas/assadas no Blender.

## Regras Técnicas de Consistência

- Toda textura 3D deve usar `filter_nearest_mipmap` com `mipmaps/generate=true` e densidade de **`64 px/m`**.
- **Proibido estilo voxel/Minecraft**: nada de grades `16x16` ou blocos `4x4` aleatórios. Texturas pintadas no estilo hi-bit com gradientes suaves, sujeira orgânica, musgo, rachaduras e desgaste real.
- Todos os `.glb` exportam com `export_yup=True`, pivô no chão (`y = 0`), acabamento completo dos 4 lados e texturas embutidas preservadas.
