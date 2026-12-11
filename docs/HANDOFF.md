# Handoff de Continuidade - CITY HELL

## O que já está pronto e validado no Godot 4.7

- **Pipeline visual 3D hi-bit**: `SubViewport` `640x360`, `pixel_outline_3d.gdshader` (contorno escuro 1 px por profundidade, sem linhas brancas), `pixel_post.gdshader` (dither + quantização), `wet_asphalt.gdshader` (poças orgânicas e pingos esparsos) e SSAO.
- **Câmeras e controles**: Isométrica 2:1 + 3ª Pessoa Livre (`C`), zoom no scroll, rotação com mouse/Q/E, lanterna (`F`) mirando no mouse na isométrica, rampas invisíveis nos dois meios-fios para subir e descer da calçada livremente.
- **Prédios**: `building_farmacia.glb`, `building_mercado.glb`, `building_oficina.glb` (portão de rolo meio aberto, telhado de zinco, pneus) + letreiros iluminados `FARMACIA 24H`, `MINI MERCADO` e `OFICINA MARCOS`.
- **Veículos e iluminação urbana**: `car_corsa.glb` e `car_uno.glb` (carroceria curva por seções, pintura gasta/ferrugem, virados para a esquerda), `street_lamp.glb` com luminária voltada para o asfalto e fios aéreos em catenária ligando os postes.
- **Personagem principal**: `roderick_3d.glb` v3 orgânico (cabelo repartido até a nuca, rosto pixel art pintado, jaqueta grafite aberta, scanner azul-ciano no antebraço direito, mochila cáqui arredondada, pé-de-cabra, lanterna e membros articulados).
- **Props de rua e natureza**: `tree_sibipiruna.glb`, `dumpster.glb`, `park_bench.glb`, `trash_bags.glb`, `ac_unit.glb`, `street_sign_bent.glb`, `weed_tuft.glb`.

## Pendências conhecidas e próximos passos

1. **Substituir o Roderick e criar a Loren com base humana pronta (prioridade máxima)**: baixar uma base humana low-poly CC0/Quaternius/Mixamo com esqueleto e animações (idle, walk, run), vestir e texturizar no Blender seguindo `docs/refs/roderick_*` e `docs/refs/loren_*` (aposentando o `roderick_3d.glb` de script).
2. **Polimento fino dos carros**: o Claude sinalizou leve irregularidade no recorte do vidro perto do pilar A e pintura um pouco granulada em `tools/blender/build_vehicles.py`.
3. **Criatura/infectado (`enemy_crawler.glb`)**: também partindo de base humana/criatura rigged para colocar na entrada do Mini Mercado (como na referência `scene_04_cidade.png`) e testar combate com o pé-de-cabra.
5. **Expansão do bairro e Praça Central**: 2 casas residenciais (`house_a.glb`, `house_b.glb`), chafariz 3D, lixeira de praça, moto e van/carro batido.
6. **Interiores**: prateleiras, balcão, freezer e bancada de oficina quando abrir a entrada nas lojas.
