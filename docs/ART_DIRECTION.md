# Direção de Arte - CITY HELL (3D Hi-Bit Pixel Art)

## Visão Geral

**CITY HELL** é um jogo de sobrevivência urbana ambientado em uma cidade brasileira chuvosa, decadente e sombria (anos 90/2000), renderizado em **3D hi-bit pixel art em tempo real** no **Godot 4.7 (Forward Plus)**.

- **Referência principal de cena**: `docs/refs/scene_04_cidade.png`
- **Referências de personagens**: `docs/refs/roderick_front.png`, `roderick_back.png`, `roderick_action.png`, `loren_front.png`, `loren_back.png`, `loren_action.png`, `acid_suit.png`

## Pilares Visuais (não negociáveis)

1. **Pixel Art Hi-Bit em 3D Real**:
   - Renderização interna em `SubViewport` **640x360** (`stretch_shrink = 2` sobre `1280x720`) com filtro `TEXTURE_FILTER_NEAREST` em toda a cadeia.
   - Contorno 3D sutil e escuro de **1 px por profundidade** (`shaders/pixel_outline_3d.gdshader`), **sem linhas brancas** nas quinas.
   - Pós-processamento leve (`shaders/pixel_post.gdshader`): dithering Bayer 4x4 discreto, quantização suave (`32` níveis) e vinheta leve.

2. **Alternância Livre de Câmera (`C`)**:
   - **Isométrica 2:1 ortográfica** (padrão de abertura): leitura tática da rua, prédios, carros e cone da lanterna apontando para o mouse.
   - **3ª Pessoa Livre perspectiva**: imersão atrás do ombro com captura automática do mouse (`ESC` solta).
   - Sem câmeras fixas.

3. **Paleta e Atmosfera**:
   - **Base fria e chuvosa**: céu azul-ardósia profundo, luz direcional fria moderada, neblina leve (`fog_density = 0.014`) e **SSAO** para ancorar carros, postes e personagens no chão.
   - **Pontos quentes de contraste**: postes de luz de sódio âmbar/laranja refletindo nas poças orgânicas do asfalto molhado (`shaders/wet_asphalt.gdshader`), vitrine fria azul-ciano na Farmácia e luz quente acolhedora no Mini Mercado e na Oficina.
   - **Nada branco estourado**: limitar emissões (`<= 0.55` em letreiros) e evitar pinturas muito claras sem sujeira ou desgaste.

4. **Modelagem e Texturização**:
   - **Prédios brasileiros urbanos**: tijolo gasto, reboco manchado de chuva, telhado de zinco ondulado, marquise, portão de rolo, letreiros pixel art legíveis e fios aéreos entre postes.
   - **Veículos anos 90**: Chevrolet Corsa B e Fiat Uno Mille com silhueta curva/característica, caixas de roda recortadas, pintura gasta com sujeira subindo da base e ferrugem.
   - **Personagens humanos (regra obrigatória)**: usar sempre **base humana low-poly pronta com rig e animações** (Quaternius / Mixamo / CC0) e vestir/texturizar no Blender (nunca gerar humanos por script Python de esferas/cubos):
     - **Roderick**: cabelo castanho médio repartido ao meio até a nuca, jaqueta grafite aberta sobre camisa preta, **scanner azul-ciano brilhante no antebraço direito**, calça cargo com joelheiras, mochila cáqui arredondada com duas fivelas, pé-de-cabra na mão direita e lanterna na esquerda.
     - **Loren**: óculos de armação escura, cabelo castanho comprido ondulado, jaqueta verde-oliva aberta sobre camiseta preta, **dois frascos azul-ciano brilhantes no cinto**, calça cargo marrom-escura, botas e mochila marrom.
     - **Traje Ácido (`acid_suit.png`)**: capa amarela suja com capuz, máscara de gás com visor duplo, luvas e botas escuras.
   - **Densidade de rua**: calçadas com placas de concreto e meio-fio, bueiros, sacos de lixo, condensadoras de ar-condicionado na parede, placa torta e tufos de mato nas rachaduras.

## Regras Técnicas de Consistência

- Toda textura 3D deve usar `TEXTURE_FILTER_NEAREST` (sem borrão linear).
- Todos os `.glb` exportam com `export_yup=True`, pivô no chão (`y = 0`) e texturas embutidas preservadas pelo carregador da cena.
- Evitar modelos com cor chapada sem variação: sempre incluir granulação, desgaste, manchas de umidade ou ferrugem compatíveis com o clima de chuva.
