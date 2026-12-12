# Demo: Av. Paraná (Cianorte/PR)

A demo é um trecho real de **~180 m da Av. Paraná**, em Cianorte, modelado a partir do Google Maps e do Street View no estilo do jogo (`docs/ART_DIRECTION.md` e `docs/ASSET_PRODUCTION.md`), com o conteúdo do Ato I do roteiro (`docs/ROTEIRO.md`).

## Coleta de referências

- **Planta**: vista de satélite do Google Maps ou Google Earth para o traçado (meio-fio, canteiros, lotes, postes, árvores), usando "Medir distância" para largura da rua, calçadas e lotes.
- **Fachadas**: no Street View, capturar cada fachada de frente dos dois lados da rua, mais vistas na diagonal para profundidade (toldos, marquises).
- **Alturas**: andares contados a `~3 m` cada, usando portas (`~2,1 m`) e portas de enrolar como régua.
- **Fotos no local**: sempre que possível, para detalhes, texturas e topo das marquises.
- **Data das capturas**: escolher uma única "versão" da rua e manter consistência entre anos.

## Base no Blender

1. **OpenStreetMap (Blosm gratuito)**: importa ruas com largura, terreno e contornos/alturas de prédios em escala real (a versão Pro paga não é necessária porque as texturas são pintadas no estilo hi-bit).
2. **Satélite como plano**: imagem no chão escalada a partir de uma medida conhecida para ajuste fino do traçado.
3. **Blockout**: caixas com a altura de cada prédio, conferidas pela câmera do jogador até a escala da rua bater com o Street View.

## Cuidados legais

- **Google**: Street View e modelos 3D servem **apenas como referência visual**; nunca usar como textura ou malha dentro do jogo.
- **OpenStreetMap**: incluir crédito ODbL no jogo.
- **Marcas**: sem nomes ou logos de redes reais; usar os nomes genéricos do roteiro (**Farmácia Central**, **Mercadinho da Av. Paraná**, **Oficina da Esquina**).

## Kit modular e degradação progressiva

- **Kit modular**: listar peças que se repetem nas fachadas reais (platibanda, toldo, porta de enrolar, grade, letreiro, muro com portão), modelar uma vez e montar cada fachada combinando o kit.
- **3 prédios jogáveis**: Farmácia Central, Mercadinho da Av. Paraná e Oficina da Esquina são modelados sob medida, com interior plausível.
- **Texturas pintadas**: `64 px/m` em estilo hi-bit a partir das fotos (sem projetar foto).
- **Cidade preservada no início**: texturas base mostram a rua limpa e reconhecível, só empoeirada e com mato leve. A **corrosão da chuva ácida** entra por cima controlada por um **parâmetro global (`0.0` a `1.0`)**.

## Checklist de conteúdo da Demo

### Rua
- [ ] Escolher o trecho exato no Maps (esquina inicial e final)
- [ ] Coletar referências de planta, fachadas e alturas
- [ ] Importar o OSM e montar o blockout
- [x] Kit modular: platibanda, toldo, porta de enrolar, grade, letreiro, muro com portão (`assets/models/modular/`, 22 peças + 10 LOD1)
- [ ] Calçadas, canteiros, meio-fio, postes com fiação, árvores, sinalização
- [ ] Fachadas reais montadas com o kit

### Interiores
- [ ] Farmácia Central
- [ ] Mercadinho da Av. Paraná (primeiro Sombrio no escuro)
- [ ] Oficina da Esquina, com a sala dos fundos

### Veículos
- [x] Moto a recuperar (`VehicleSpawner`: `moto` em cena e na baia da Oficina)
- [x] Carros abandonados na rua (`VehicleSpawner`: 18 veículos Gol, Uno, Kombi e Moto com 4 estados e faróis emissivos)

### Personagens
- [ ] Roderick e Loren
- [ ] Marcos (encontro na oficina)
- [ ] Sombrio
- [ ] Luminescente (primeiro Fragmento Anômalo)

### Sistemas
- [x] Ciclo de dia e noite
- [x] Chuva ácida com degradação progressiva da rua (`acid_decay` global de `0.0` a `1.0` no shader hi-bit)
- [ ] Interiores escuros perigosos de dia
- [ ] Destruição básica

### Itens
- [x] Pé-de-cabra e porrete (`assets/models/items/item_crowbar.glb`, `item_bat.glb`)
- [x] Inibidor (`assets/models/items/item_inhibitor.glb` com ampola emissiva ciano)
- [x] Bolsa de transfusão (`assets/models/items/item_blood_bag.glb`)
- [x] Peças da moto (`assets/models/items/item_moto_parts.glb`: bateria 12V, coroa e vela)
