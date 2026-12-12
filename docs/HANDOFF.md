# Handoff de Continuidade - CITY HELL

## O que já está pronto e validado no Godot 4.7

- **Pipeline visual 2.5D Hi-Bit / Aranhaverso**: `SubViewport` (`N2 426x240` até `N5 1280x720`, padrão `N3 640x360`), `shaders/hibit_toon.gdshader` (iluminação toon com halftone e hachura), `shaders/pixel_outline_3d.gdshader` (contorno de tinta escura por profundidade e vincos por normal), `shaders/pixel_post.gdshader` (deslocamento RGB, quantização e dithering Bayer 4x4), `shaders/wet_asphalt.gdshader` (asfalto molhado com poças, textura de água e pingos) e SSAO.
- **Animação e ciclo de tempo**: animação de personagens travada em 12 FPS ("on twos") com câmera/física em 60 FPS; ciclo dia/noite de 8 fases em `scripts/day_night_cycle.gd` (Noite, Madrugada, Amanhecer, Dia, Tarde, Entardecer, Crepúsculo, Anoitecer), avançado com `T`.
- **Câmeras e controles**: Isométrica 2:1 + 3ª Pessoa Livre (`C`), zoom no scroll, rotação com Botão Direito (personagem + câmera + lanterna) ou `Ctrl` + arrastar (só câmera), lanterna (`F`) acoplada ao personagem, rampas invisíveis nos dois meios-fios para subir e descer da calçada.
- **Interação e combate**: ataque com pé-de-cabra (quebra caixotes, caixas, cones, galões, sacos de lixo e lixeiras) e arremesso de item segurado (`Clique Esquerdo` / `RT` ou `B`), pegar/soltar itens móveis (`E` ou `G` / `A`) e empurrar props móveis ao andar/correr contra eles, em `scripts/player_3d.gd` e `scripts/alley_demo.gd`.
- **Prédios**: `building_farmacia.glb`, `building_mercado.glb`, `building_oficina.glb` (portão de rolo meio aberto, telhado de zinco, pneus) + letreiros iluminados `FARMACIA 24H`, `MINI MERCADO` e `OFICINA MARCOS`.
- **Veículos e iluminação urbana**: `car_corsa.glb` (Corsa 1995 realista), `car_uno.glb`, `street_lamp.glb` com luminária voltada para o asfalto e fios aéreos em catenária ligando os postes.
- **Personagem principal atual**: `roderick_3d.glb` v3 orgânico (cabelo repartido até a nuca, rosto pixel art pintado, jaqueta grafite aberta, scanner azul-ciano no antebraço direito, mochila cáqui arredondada, pé-de-cabra, lanterna e membros articulados).
- **Props de rua e natureza**: `tree_sibipiruna.glb`, `dumpster.glb`, `park_bench.glb`, `trash_bags.glb`, `ac_unit.glb`, `street_sign_bent.glb`, `weed_tuft.glb`.
- **Referências e documentação**: 6 referências 3D realistas em `docs/refs/`, direção visual em `docs/ART_DIRECTION.md` e roteiro oficial em `docs/ROTEIRO.md`.

## Em andamento / pendentes

1. **Sistema de áudio** (Claude): ambientação, SFX e integração no jogo.
2. **Modelagem da Delegacia** (Luna): novo prédio/área conforme roteiro.
3. **Geração dos 5 `.glb` realistas restantes** (`uno`, `moto`, `roderick`, `loren`, `crawler`) a partir de `docs/refs/*_3d_*.jpg`: bloqueado no limite anônimo do Hugging Face ZeroGPU.
4. **Substituir o Roderick e criar a Loren com base humana pronta (prioridade máxima)**: base humana low-poly CC0/Quaternius/Mixamo com esqueleto e animações (idle, walk, run), vestida e texturizada no Blender seguindo `docs/refs/roderick_*` e `docs/refs/loren_*` (aposentar o `roderick_3d.glb` de script).
5. **Criatura/infectado (`enemy_crawler.glb`)**: partir de base humana/criatura rigged para colocar na entrada do Mini Mercado (como na referência `scene_04_cidade.png`) e testar combate com o pé-de-cabra.
6. **Demais NPCs humanos previstos no roteiro**: modelar com a mesma regra de base humana realista com rig.
7. **Polimento fino dos carros**: leve irregularidade no recorte do vidro perto do pilar A e pintura um pouco granulada em `tools/blender/build_vehicles.py`.
8. **Expansão do bairro e Praça Central**: 2 casas residenciais (`house_a.glb`, `house_b.glb`), chafariz 3D, lixeira de praça, moto e van/carro batido.
9. **Interiores**: prateleiras, balcão, freezer e bancada de oficina quando abrir a entrada nas lojas.
