# Regras do Projeto CITY HELL (3D Hi-Bit Pixel Art)

## Direção de arte (não desviar)

- Estilo **3D hi-bit pixelado** no Godot 4.7 (`Forward Plus`), rodando em `SubViewport` `640x360` escalado com `TEXTURE_FILTER_NEAREST` para `1280x720`.
- Câmera com alternância livre (`C`) entre **Isométrica 2:1** e **3ª Pessoa Livre**.
- Paleta urbana chuvosa, fria e suja (asfalto molhado com reflexos de postes de sódio quentes, vitrines acesas, SSAO e contorno escuro sutil de 1 px).
- Referência visual principal em `docs/refs/scene_04_cidade.png` e referências de personagens em `docs/refs/` (`roderick_*`, `loren_*`, `acid_suit.png`).

## Padrão de modelos 3D (Blender -> Godot)

- Sempre exportar `.glb` com `export_yup=True` e pivô no chão (`y = 0` no Godot / `z = 0` no Blender).
- Preservar texturas embutidas nos `.glb`: `dress_glb_materials()` em `scripts/alley_demo.gd` só aplica textura fallback se `albedo_texture == null`, sempre forçando `TEXTURE_FILTER_NEAREST`.
- Personagens humanos (Roderick, Loren, NPCs e infectados) devem partir de uma **malha base humana low-poly pronta com rig** (Quaternius, Mixamo ou CC0) vestida e texturizada no Blender, nunca modelados do zero por script Python de esferas/cubos.
- Sempre manter os scripts geradores em `tools/blender/` atualizados e rodar `Godot --headless --import` após exportar novos `.glb`.

## Regras de escrita e código

- Nunca usar travessão em nenhum texto (código, docs, commits ou chat). Usar dois-pontos, vírgula, ponto ou parênteses.
- Código enxuto, direto e legível, sem camadas ou abstrações desnecessárias.
- Nunca fazer `git commit` ou `git push` sem revisão pelo editor e confirmação explícita do usuário.
- Mensagens de commit simples, sem parênteses explicativos e sem vírgulas.
