# Diagnóstico e briefing: texturas e mapa da demo

Dec 11, 2026 · @Rodrigo Andrade

A atmosfera da cena está resolvida; o que separa a build do ideal são os assets. As texturas não têm regra comum e o mapa ainda é o protótipo antigo, não o trecho da Av. Paraná. Este doc registra o diagnóstico e as regras para corrigir os dois.

## Diagnóstico da build atual

Na gravação das 10:43, a avenida vista de cima (carro de farol aceso, névoa quente dos postes, chuva, poças, fiação) já está perto do concept, e as interações avançaram (coletar bolsa de sangue, fechar a farmácia, porrete). O que falta está nos assets:

| Problema | Onde aparece | Correção |
| --- | --- | --- |
| Texturas são ruído, não material | Interior da farmácia (quadrados aleatórios ciano de 15 a 20 cm), manchas dos carros | Biblioteca de materiais a 64 px/m, cada textura representando um material real |
| Texturas sem consistência entre si | Cena toda | Paleta única e lista fechada de materiais |
| Geometria ainda é caixa | Prédios lisos, horizonte da praça chapado, farmácia vazia | Kit modular e mobiliário |
| Interior iluminado contradiz o roteiro | Farmácia com luz ciano chapada | Interior no breu, luz só da lanterna e da rua |
| Áreas pretas e névoa densa | Rua da Oficina, lateral da van, praça | Luz de lua em todas as áreas, névoa mais leve |
| Mapa é o protótipo antigo | Toda a build | Recriar a partir do trecho real da Av. Paraná |

O HUD mostra "FX OFF" em todos os quadros: a próxima avaliação deve ser gravada com os efeitos ligados.

## Biblioteca de materiais

Todo asset usa uma lista fechada de materiais base, todos a 64 px/m e tirando as cores de uma paleta única de 32 a 48 cores. Um material novo só entra na lista por decisão explícita.

| Material | Onde usa | O que a textura mostra |
| --- | --- | --- |
| Asfalto | ruas | grão fino, remendos, faixas gastas |
| Calçada | passeios | placas ou petit-pavê, juntas, mato nas frestas |
| Meio-fio | bordas da rua | concreto com quinas gastas |
| Reboco pintado | fachadas, muros | pintura com manchas de umidade e descascado |
| Tijolo | muros, fundos | tijolo baiano ou à vista, rejunte |
| Azulejo | interiores (farmácia, banheiros) | peças de ~15 cm (~10 px) com rejunte de 1 px |
| Piso cerâmico | interiores | peças de 30 a 45 cm com rejunte |
| Metal pintado | portas de enrolar, grades, prateleiras | chapa ondulada ou lisa, pintura gasta |
| Metal enferrujado | sucata, carros abandonados | ferrugem em manchas que seguem bordas e cantos |
| Vidro | vitrines, janelas | reflexo e sujeira; versão quebrada |
| Madeira | portas, tábuas, móveis | veios e pregos |
| Vegetação | grama, folhas, mato | cartões com alpha recortado |
| Lataria | veículos | pintura com sujeira e amassados |

### Regras

- **Variação só por cor e desgaste:** o reboco amarelo da farmácia e o verde do mercadinho são o mesmo material com outra cor.
- **Pixelado não é pixel aleatório:** cada pixel faz parte de algo que se reconhece (rejunte, mancha, veio, junta).
- **Desgaste com lógica:** sujeira escorre de cima para baixo, ferrugem nasce em bordas e cantos, mato nasce em frestas.
- **Cidade preservada no início:** a base é limpa e reconhecível; a corrosão da chuva ácida entra como camada controlada por um parâmetro global (de 0 a 1).

## Farmácia como peça de referência

Em vez de ajustar a cena toda, uma única peça vai ao nível final: a Farmácia Central, por fora e por dentro. Ela vira o padrão de qualidade para o resto da rua.

- [ ] Texturas da biblioteca aplicadas: reboco, azulejo, piso, metal, vidro
- [ ] Fachada montada com o kit: platibanda, letreiro, toldo, porta de enrolar
- [ ] Interior mobiliado: prateleiras com produtos, balcão, caixa, cartazes
- [ ] Luz interna apagada, iluminação só da lanterna e da rua pela porta
- [ ] Gravação com FX ligado e comparação com o concept

## Recriar o mapa para a demo

O mapa atual é o protótipo antigo e não foi recriado para a demo. O novo mapa sai do trecho real da Av. Paraná, seguindo o doc Demo: Av. Paraná.

1. Definir o trecho exato: de qual esquina até qual (~180 m). **Pendente.**
2. Coletar as referências no Maps e no Street View (planta, fachadas, alturas).
3. Importar o OSM com o Blosm e montar o blockout em escala real.
4. Montar as fachadas reais com o kit modular e a biblioteca de materiais.
5. Encaixar os três interiores jogáveis (farmácia, mercadinho, oficina) nos lotes reais.

As áreas antigas (Praça da Matriz, Rua da Oficina, Av. Central) saem da demo, a menos que estejam dentro do trecho escolhido.

## Briefing para quem implementa

Regras fechadas que valem para toda entrega de asset ou de cena, por pessoa ou agente:

1. **Engine:** Godot 4. Exportação do Blender em `.glb`, escala 1 unidade = 1 metro.
2. **Estilo:** mescla Valheim + hi-bit. Render em resolução cheia; o pixelado mora só nas texturas.
3. **Texturas:** 64 px/m, filtro Nearest Mipmap, cores da paleta única, só materiais da biblioteca. Nada de ruído aleatório.
4. **Geometria:** low-poly, montada com o kit modular; todo asset pronto dos 4 lados.
5. **Luz:** noite azul legível com luz de lua em todas as áreas; luzes quentes de poste e loja; interiores no escuro, iluminados pela lanterna e pela rua.
6. **Mapa:** trecho real da Av. Paraná, a partir do OSM e do Street View; o Street View é só referência, nunca textura.
7. **Nomes:** genéricos do roteiro (Farmácia Central, Mercadinho da Av. Paraná, Oficina da Esquina); sem marcas reais.
8. **Avaliação:** toda gravação de revisão é feita com FX ligado.
