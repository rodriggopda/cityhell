# CITY HELL (3D Hi-Bit Pixel Art)

Jogo de sobrevivência urbana em **3D renderizado em pixel art hi-bit em tempo real** no **Godot 4.7 (Forward Plus)**, com alternância livre entre câmera **Isométrica 2:1** e **3ª Pessoa Livre**.

Direção visual 2.5D Hi-Bit / Aranhaverso: `docs/ART_DIRECTION.md`. Roteiro oficial: `docs/ROTEIRO.md`.

## Requisitos na outra máquina

- **Godot 4.7+** (renderer `Forward Plus`)
- **Blender 5.x** (opcional, apenas para rodar ou editar os scripts de modelagem em `tools/blender/`)
- **Python 3** (já incluso no macOS/Linux; os scripts de textura usam apenas biblioteca padrão)

## Como rodar

1. Clone o repositório e abra a pasta do projeto no Godot 4.7 (`project.godot`).
2. Aguarde a importação inicial dos `.glb` e texturas (`assets/models/` e `assets/textures/`).
3. Aperte **F5** para rodar `scenes/main.tscn`.

## Controles

| Ação | Teclado / Mouse | Controle de Xbox |
| :--- | :--- | :--- |
| Mover | `WASD` | `LS` (Analógico Esquerdo) |
| Correr | `Shift` (segurar) | `A` (segurar) ou `L3` |
| Pular | `Espaço` | `Y` |
| Agachar (correndo + agachar = deslizar) | `C` | `LB` |
| Girar câmera + direção do personagem e lanterna | `Botão Direito` (arrastar) | `RS` (Analógico Direito) |
| Girar somente a câmera | `Ctrl` + Clique (arrastar) | `RS` (Analógico Direito) |
| Atacar com pé-de-cabra (quebra caixotes, caixas, cones, galões, sacos de lixo e lixeiras) ou arremessar item segurado | Clique Esquerdo | `RT` ou `B` |
| Pegar ou soltar itens móveis do cenário | `E` ou `G` | `X` |
| Empurrar props móveis (lixeiras, sacos de lixo, banco, caçamba, moto, caixotes, galões, cones) | Andar/correr contra o prop | Andar/correr contra o prop |
| Alternar câmera Isométrica 2:1 / 3ª Pessoa | `C` | `Y` ou `R3` |
| Ligar/desligar lanterna | `F` | `RB` ou `X` |
| Avançar fase do ciclo dia/noite (Noite, Madrugada, Amanhecer, Dia, Tarde, Entardecer, Crepúsculo, Anoitecer, em loop) | `T` | (sem atalho no controle) |
| Zoom | `Scroll` | `D-Pad Cima / Baixo` |
| Resolução hi-bit (`426x240` até `1280x720`) | `2` a `5` | `D-Pad Esquerda / Direita` |
| Ligar/desligar shaders 2.5D | `P` | `View (Back)` |
| Menu de pausa e opções | `ESC` | `Start` (no menu: `D-Pad`/`LS` navega e ajusta, `A` confirma, `B` volta) |

## Estrutura do projeto

- `scenes/main.tscn`: cena principal
- `scripts/alley_demo.gd`: montagem da avenida, iluminação, chuva, fios aéreos, rampas de calçada e carregamento de `.glb`
- `scripts/game_menu.gd`: menu principal, menu de pausa, tela de opções com salvamento (`user://settings.cfg`) e tela de controles
- `scripts/player_3d.gd`: movimentação, câmeras isométrica/3ª pessoa, lanterna acoplada ao personagem e suporte a controle de Xbox
- `shaders/pixel_outline_3d.gdshader`: contorno escuro 3D de 1 px por profundidade
- `shaders/wet_asphalt.gdshader`: asfalto molhado com poças orgânicas e pingos animados
- `shaders/pixel_post.gdshader`: dithering Bayer, quantização suave de cores e vinheta
- `assets/models/`: modelos `.glb` (prédios, veículos, personagem, árvores, postes e micro-props)
- `assets/textures/`: texturas pixel art (asfalto, calçada, tijolo, reboco, metal, folhagem e letreiros)
- `tools/blender/`: scripts Python reaproveitáveis para gerar/editar os `.glb` no Blender
- `docs/`: contexto completo de continuidade (`HANDOFF.md`), configuração dos agentes (`OPENBOT_AGENTS.md`) e referências visuais (`refs/`)
