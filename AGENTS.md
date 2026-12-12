# Regras do Projeto CITY HELL (3D Hi-Bit Pixel Art)

## Direção de arte (não desviar)

- Estilo **Valheim + Concept da Rua do Mercadinho** no Godot 4.8 (`Forward Plus`), seguindo `docs/ART_DIRECTION.md` e `docs/refs/scene_04_cidade.png`: **render em resolução cheia nativa** (sem render baixa `640x360`, sem snap de câmera e sem travar em 4 ângulos fixos), modelos 3D low-poly com silhuetas limpas, texturas pintadas no estilo hi-bit a **`64 px/m`** com **`filter_nearest_mipmap`** (`mipmaps/generate=true`), iluminação moderna (**névoa volumétrica leve, SSAO, SSR nas poças, glow moderado, tonemap ACES**), contorno sutil de borda (`shaders/pixel_outline_3d.gdshader`) e color grading azul/teal nas sombras e âmbar nas luzes (`shaders/pixel_post.gdshader`).
- Câmera **isométrica próxima** como padrão com **rotação livre** em torno do personagem (inclinação vertical fixa em `-30°`) e oclusão de paredes/copas estilo Project Zomboid, com alternância (`C`) para **3ª Pessoa Livre**.
- Animações **sempre fluidas** (estilo Valheim), sem modo 12 FPS. Jogador e NPCs compartilham o mesmo rig/proporções, `AnimationTree` com `BlendSpace1D` + `Blend2` (máscara de ossos para lanterna/tronco) e `SpotLight3D` presa na mão esquerda.
- Paleta noturna azul escura (nunca preta) com luz de lua legível em todas as áreas, névoa leve, pontos quentes (postes âmbar, lojas, lanterna), interiores no escuro (iluminados pela lanterna e pela rua) e carros/paredes claras controlados (~70% albedo, rugosidade alta).
- Biblioteca fechada de materiais e paleta única (`docs/DIAGNOSTICO_TEXTURAS_MAPA_DEMO.md` e `assets/textures/materials/`): todo asset usa apenas os 13 materiais base a `64 px/m` (`filter_nearest_mipmap`), cores da paleta única (`40` cores em `assets/textures/materials/palette.json`), variação só por cor/desgaste lógico e zero ruído aleatório.
- Toda captura ou gravação de avaliação do jogo deve ser feita com **FX ligado**.
- Nomes de estabelecimentos sempre genéricos do roteiro (**Farmácia Central**, **Mercadinho da Av. Paraná**, **Oficina da Esquina**), sem marcas reais.
- Referências em `docs/refs/`: `scene_04_cidade.png`, `roderick_*`, `loren_*`, `crawler_3d_apose.jpg`, `corsa_3d_ref.jpg`, `uno_3d_ref.jpg`, `moto_3d_ref.jpg`, `acid_suit.png`.
- Roteiro oficial e regras de mundo/campanha (Cianorte/PR, Av. Paraná, Delegacia, Marcos, Sombrios, Chuva Ácida, facções): `docs/ROTEIRO.md`.

## Padrão de modelos 3D (Blender -> Godot)

- Seguir o documento oficial de produção de assets em `docs/ASSET_PRODUCTION.md`: escala `1 unidade = 1 metro`, densidade `64 px/m` conferida com textura xadrez, brancos com albedo ~70% e rugosidade alta, colisões simples (caixas/cápsulas, nunca malha visual), LOD obrigatório nos prédios e acabamento completo dos 4 lados.
- Sempre exportar `.glb` com `export_yup=True`, acabamento dos 4 lados e pivô no chão (`y = 0` no Godot / `z = 0` no Blender).
- Preservar texturas embutidas nos `.glb`: `dress_glb_materials()` em `scripts/alley_demo.gd` só aplica textura fallback se `albedo_texture == null`, sempre com `filter_nearest_mipmap` e mipmaps ligados.
- Personagens humanos e criaturas usam a mesma hierarquia humanoide (`BoneMap` + `SkeletonProfileHumanoid`) com contagem de **3 a 5 mil triângulos** (brutamontes até **6 mil**), texturas a `64 px/m` com pintura hi-bit e `filter_nearest_mipmap`.
- Cenário construído por **kit modular** em grade de `1 m` ou `2 m` de largura por `3 m` de pé-direito; veículos (Gol, Uno, Kombi, moto) low-poly com rodas separadas e faróis/lanternas emissivos.
- Sempre manter os scripts geradores em `tools/blender/` atualizados e rodar `Godot --headless --import` após exportar novos `.glb`.

## Revisão e papel do Rodrigo

- O Rodrigo não revisa código do jogo; toda revisão técnica de código, scripts e shaders fica com os agentes.
- Com o Rodrigo, tratar apenas do jogo rodando, direção de arte, entregas visuais/jogáveis e controle de qualidade do produto (omitir detalhes de código, nomes de funções e arquivos internos).

## Regras de escrita e código

- Nunca usar travessão em nenhum texto (código, docs, commits ou chat). Usar dois-pontos, vírgula, ponto ou parênteses.
- Código enxuto, direto e legível, sem camadas ou abstrações desnecessárias.
- Nunca fazer `git commit` ou `git push` sem revisão pelo editor e confirmação explícita do usuário.
- Mensagens de commit simples, sem parênteses explicativos e sem vírgulas.
