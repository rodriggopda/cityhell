# CITY HELL (3D Hi-Bit Pixel Art)

Jogo de sobrevivência urbana em **3D renderizado em pixel art hi-bit em tempo real** no **Godot 4.7 (Forward Plus)**, com alternância livre entre câmera **Isométrica 2:1** e **3ª Pessoa Livre**.

## Requisitos na outra máquina

- **Godot 4.7+** (renderer `Forward Plus`)
- **Blender 5.x** (opcional, apenas para rodar ou editar os scripts de modelagem em `tools/blender/`)
- **Python 3** (já incluso no macOS/Linux; os scripts de textura usam apenas biblioteca padrão)

## Como rodar

1. Clone o repositório e abra a pasta do projeto no Godot 4.7 (`project.godot`).
2. Aguarde a importação inicial dos `.glb` e texturas (`assets/models/` e `assets/textures/`).
3. Aperte **F5** para rodar `scenes/main.tscn`.

## Controles

- `WASD` / Setas: mover (segurar `Shift` corre)
- `C`: alternar entre **Isométrica 2:1** e **3ª Pessoa Livre** (captura o mouse automaticamente na 3ª pessoa; `ESC` solta)
- `Botão Direito + Mouse` ou `Q`/`E`: girar câmera
- `Scroll`: zoom
- `F`: ligar/desligar lanterna
- `1` / `2` / `3`: resolução pixel art (`320x180`, `426x240`, `640x360`)
- `P`: ligar/desligar o shader 3D de contorno e pós-processamento

## Estrutura do projeto

- `scenes/main.tscn`: cena principal
- `scripts/alley_demo.gd`: montagem da avenida, iluminação, chuva, fios aéreos, rampas de calçada e carregamento de `.glb`
- `scripts/player_3d.gd`: movimentação, câmeras isométrica/3ª pessoa, lanterna e animação dos membros do Roderick
- `shaders/pixel_outline_3d.gdshader`: contorno escuro 3D de 1 px por profundidade
- `shaders/wet_asphalt.gdshader`: asfalto molhado com poças orgânicas e pingos animados
- `shaders/pixel_post.gdshader`: dithering Bayer, quantização suave de cores e vinheta
- `assets/models/`: modelos `.glb` (prédios, veículos, personagem, árvores, postes e micro-props)
- `assets/textures/`: texturas pixel art (asfalto, calçada, tijolo, reboco, metal, folhagem e letreiros)
- `tools/blender/`: scripts Python reaproveitáveis para gerar/editar os `.glb` no Blender
- `docs/`: contexto completo de continuidade (`HANDOFF.md`), configuração dos agentes (`OPENBOT_AGENTS.md`) e referências visuais (`refs/`)
