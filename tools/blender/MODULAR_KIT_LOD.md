# Padrao LOD do kit modular

Cada modulo de parede ou silhueta distante tem um arquivo LOD0 e, quando aplicavel, uma variante LOD1:

- LOD0: nome-base, por exemplo `wall_storefront_2x3.glb`.
- LOD1: mesmo nome com sufixo `_lod1`, por exemplo `wall_storefront_2x3_lod1.glb`.
- Os dois usam o mesmo tamanho, origem no centro da base, orientacao e materiais. LOD1 remove grades, caixilhos, frisos e pecas pequenas que nao leem a distancia.
- O jogo pode trocar para LOD1 quando o modulo ocupa poucos pixels na tela. Para elementos que nao tenham variante, use o unico arquivo como LOD0.
- Colisao fica fora dos GLBs e deve ser feita com formas simples no Godot.

O script `build_modular_kit.py` recria os pares. A contagem exata de triangulos e impressa por execucao com a etiqueta `MODULE`.
