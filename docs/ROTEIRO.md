# ROTEIRO OFICIAL: CITY HELL

> [!IMPORTANT]
> Documento vivo de narrativa e direcao de jogo para **CITY HELL** (Unreal Engine 5.8, realismo cinematografico com Lumen e Nanite). Comeca em **Cianorte/PR** (Vertical Slice na Av. Parana) e expande para o Noroeste do Parana conforme o jogador progride com veiculos.

---

## 1. Premissa e Sinopse

Cianorte sempre foi uma cidade tranquila cercada pelo verde do Parque Cinturao Verde. Em uma noite sem nuvens, um **objeto desconhecido rasga o ceu e cai** em uma zona de mata nos arredores da cidade, proximo a rodovia PR-323.

Antes que o exercito ou a policia consigam isolar a cratera, **Roderick e Loren, um casal de pesquisadores** que trabalha junto com **Tecnologia, Quimica e Fisica**, chegam primeiro ao local. Entre os destrocos metalicos frios, eles extraem elementos que nao existem na tabela periodica e recolhem um **Nucleo que emite uma Luz branca-azulada viva**.

Eles levam as amostras ao laboratorio onde trabalham para estudar o fenomeno. Durante o teste de contencao, o nucleo entra em ressonancia e **explode em uma onda silenciosa de luz** que atravessa paredes e cobre toda a cidade.

A explosao nao mata ninguem na hora. Em vez disso, ela reescreve a biologia de quem foi atingido:
- **Em Roderick e Loren** (expostos diretamente no laboratorio no ponto zero da contencao), a energia age como um **super soro**: forca fisica incomum, velocidade, salto ampliado, resistencia elevada e sentidos agucados.
- **Na populacao da cidade**, o efeito e instavel e brutal: parte permanece humana, outra parte se transforma em **Sombrios** (fotossensiveis e predadores noturnos, estilo *Eu Sou a Lenda*), e outros sofrem **mutacoes variadas** que transformam Cianorte em um inferno urbano: **City Hell**.

---

## 2. Os Dois Protagonistas (Escolha no Inicio)

No inicio da campanha, o jogador escolhe se joga com **Roderick** ou com **Loren**. Ambos atuam como **lobos solitarios de passagem**: nao se filiam a gangues nem a Safe Areas.

No caos das primeiras 48 horas apos a explosao, o casal acaba separado. Quem voce **nao escolheu** e forcado a recuar para fora de Cianorte levando parte das anotacoes do nucleo e deixando transmissões curtas de radio e pistas de campo pelas cidades vizinhas. Esse e o motor emocional da jornada: sobreviver, montar um veiculo, descobrir a verdade sobre o objeto celeste e reencontrar seu parceiro(a) enquanto decide se ajuda a reconstruir a sociedade pelo caminho.

| Atributo | Protagonista A: **Roderick** | Protagonista B: **Loren** |
| :--- | :--- | :--- |
| **Area de atuacao** | Tecnologia, Fisica e Engenharia | Quimica, Biofisica e Sintese |
| **Efeito da Luz** | Reflexos extremos, agilidade, super salto maior | Forca bruta elevada, alta resistencia fisica, recuperacao mais eficiente |
| **Habilidade Unica** | **Pulso de Fisica (Scanner):** detecta assinaturas de calor/energia no escuro e desestabiliza criaturas proximas | **Composto UV / Quimico:** libera reacao luminosa e quimica capaz de queimar Sombrios e quebrar armaduras de mutantes |
| **Vantagem de Campo** | Conserta veiculos, geradores e eletronicos com menos recursos; baterias duram mais | Fabrica antídotos, estimulantes e sinalizadores quimicos mais potentes |

---

## 3. Regras do Mundo (O Coracao do Gameplay)

1. **Cidade Preservada no Inicio (6 Meses) e Degradacao por Chuvas Acidas:** o jogo comeca 6 meses apos o incidente. Cianorte ainda esta de pe, limpa na estrutura e reconhecivel (sem ruinas exageradas), apenas silenciosa, empoeirada e com mato leve crescendo nas frestas. Ao decorrer da campanha, **Chuvas Acidas** causadas pela dispersao da Luz Anomala na atmosfera corroem aos poucos fachadas, placas, carros e asfalto (controlado na UE 5.8 via `MPC_WorldDecay` sem duplicar cenarios). Durante uma chuva acida, o jogador enfrenta o dilema de se abrigar dentro de predios escuros onde criaturas se escondem.
2. **Dia Tranquilo, Escuro Mortal:** sob o sol forte, as ruas abertas de Cianorte sao desertas e silenciosas. Porem, qualquer interior fechado sem energia (mercados, farmacias, hospitais, galpoes, estacionamentos e trechos fechados do Cinturao Verde) esconde criaturas mesmo ao meio-dia.
3. **A Noite e o Inferno:** quando o sol cai, a cidade fecha na escuridao. Criaturas saem dos esconderijos e patrulham avenidas e bairros. Barulho e luz mal usada atraem cacadores.
4. **Nunca Ficar no Mesmo Local:** abrigos comuns nao sao permanentes. Ficar na mesma quadra ou dormir duas noites no mesmo lugar deixa rastro e atrai a horda. Voce e um nomade em movimento constante.
5. **Sobrevivencia + Acao Sobre-Humana:** fome, sede, energia, bateria e furtividade caminham junto com **forca descomunal**, **super salto**, **combate corpo a corpo de impacto** e **pesquisa com Fragmentos da Luz**.
6. **Veiculos como Chave de Expansao:** sair de Cianorte a pe e impossivel (rodovias abertas de dezenas de quilometros sem abrigo). Apenas encontrando, consertando e abastecendo uma **moto** ou **carro** voce consegue atravessar a PR-323 ou PR-082 para novas regioes.

---

## 4. Sociedade Partida: Lobo Solitario, Faccoes e Encontros

### Safe Areas (Sobreviventes Bons)
- Comunidades organizadas (ex: **Refugio UEM** e **Comunidade Estadio Albino Turbay**) protegidas por cercas e holofotes que afastam criaturas a noite.
- Voce **nunca se filia** a elas, mas pode entrar de passagem, aceitar **missoes de reconstrucao** (restaurar energia, trazer remedios da Santa Casa, reforcar holofotes) e descansar brevemente se tiver boa reputacao.

### Areas de Gangues e Guerra entre Faccoes
- Grupos hostis (ex: **Gangue da Plataforma** na Rodoviaria e **Saqueadores da 323** nos Galpoes Atacadistas) dominam zonas ricas em pecas, armas improvisadas e combustivel.
- **Guerras dinamicas** acontecem nas fronteiras (avenidas centrais): confrontos armados entre gangues e batedores das Safe Areas. Como lobo solitario, voce decide se evita o fogo cruzado, apoia os sobreviventes bons ou aproveita o caos para saquear.

### Encontros Isolados (Sempre 1 ou 2 Pessoas, Nunca Mais)
- Espalhados em garagens, fundos de lojas e bordas da mata, voce encontra **uma pessoa sozinha ou uma dupla** (no maximo 2 pessoas, jamais grupos grandes).
- Cada encontro apresenta uma escolha real:
  - **Ajudar:** entrega recurso ou abre caminho seguro -> aumenta **Reputacao**, avanca a **Reconstrucao da Sociedade** e rende informacoes ou pecas raras.
  - **Saquear:** toma os suprimentos imediatamente -> derruba **Reputacao** e faz Safe Areas desconfiarem de voce.

---

## 5. Bestiario (Variedade de Criaturas da Explosao)

A onda da Luz reagiu de formas diferentes conforme o organismo e o ambiente da vitima:

1. **Sombrios (Base *Eu Sou a Lenda*):** os mais comuns. Magros, velozes, pele queimada pela exposicao solar. Dormem em grupos pequenos dentro de predios escuros de dia e cacam nas ruas a noite.
2. **Brutamontes (Mutacao de Massa):** absorveram a mesma energia de forca que os protagonistas, mas perderam a consciencia. Enormes, quebram portas e barricadas, exigem esquiva, combate estrategico ou fraquezas quimicas/tecnologicas.
3. **Espreitadores (Mutacao Sensorial):** silenciosos, cegos a luz mas com audicao extrema. Escondem-se em tetos, becos e corredores escuros; obrigam o uso de modo furtivo agachado.
4. **Luminescentes (Sobrecarga do Nucleo):** corpos marcados por veias brilhantes da mesma luz do objeto celeste. Emitem pulsos de energia perigosos de perto, mas sao a principal fonte de **Fragmentos Anomalos** para evoluir habilidades e equipamentos no laboratorio/bancada.
5. **Anomalos de Rodovia (Fases Futuras):** variantes raras que surgem nas estradas e cidades vizinhas conforme a contaminacao evolui.

---

## 6. Estrutura da Campanha em Atos

```mermaid
flowchart LR
    P["Prologo: A Queda\n(Cratera + Laboratorio)"] --> A1["Ato I: Av. Parana\n(Vertical Slice UE5)"]
    A1 --> A2["Ato II: Cianorte Partida\n(Safe Areas, Gangues, Veiculo)"]
    A2 --> A3["Ato III: Rodovias do Inferno\n(PR-323 / PR-082 e Novas Cidades)"]
```

### Prologo: A Queda (Curto e Cinematografico)
- **Cena 1 (Mata / Cratera):** noite em Cianorte. Roderick e Loren encontram o objeto caido, coletam as amostras e o Nucleo Luminoso.
- **Cena 2 (Laboratorio):** bancada com equipamentos de fisica e quimica. O nucleo sobrecarrega e explode em um clarão silencioso que apaga tudo.

### Ato I: Silencio na Avenida Parana (6 Meses Depois - Vertical Slice UE 5.8)
- Seis meses apos o acidente no laboratorio, Cianorte ainda esta estruturalmente inteira e reconhecivel, mas completamente deserta, empoeirada e com vegetacao avancando pelas calcadas e canteiros.
- **Escopo focado em 1 avenida realista (~180m):**
  - Explorar **Farmacia Central**, **Mercadinho da Av. Parana** (primeiro contato tenso com um Sombrio no escuro) e **Oficina da Esquina**.
  - Primeiro encontro humano isolado (**Marcos**, 1 pessoa na sala dos fundos da oficina: ajudar ou saquear).
  - Vivenciar a primeira **Chuva Acida** (obrigando a buscar abrigo interno e iniciando a degradacao visual progressiva da rua).
  - Descobrir e comecar a recuperar a primeira **Moto** para conseguir sair desse quarteirao bloqueado.
  - Sobreviver a primeira noite realista com Lumen + neblina volumetrica e coletar o primeiro **Fragmento Anomalo** de um Luminescente.

### Ato II: Cianorte Partida (Expansao da Cidade)
- Abertura gradual dos bairros reais de Cianorte (Zona 01, Santa Casa/Fundhospar, UEM, Rodoviaria, Galpoes Atacadistas, Estadio Albino Turbay, Parque Cinturao Verde).
- Ativacao completa da guerra entre Safe Areas e Gangues, missoes de reconstrucao, gerenciamento de rastro/abrigos e restauracao da Moto ou Picape 4x4.
- Descoberta de pistas e sinais de radio no laboratorio destruido apontando para qual rodovia Roderick ou Loren seguiu apos a separacao.

### Ato III: Rodovias do Inferno (Expansao Regional)
- A bordo da Moto ou Picape abastecida, o jogador atravessa os bloqueios da **PR-323** (rumo a Jussara/Maringa ou Tapejara/Umuarama) ou **PR-082** (rumo a Terra Boa ou Sao Tome).
- Novas cidades, criaturas mais evoluidas e escolha final de legado baseada nas suas acoes: **Reconstrutor da Sociedade**, **Explorador Solitario** ou **Sobrevivente Impiedoso**.

---

## 7. Decisoes Fechadas de Gameplay e Producao (UE 5.8)

1. **Protagonistas definidos:** **Roderick** (Tecnologia e Fisica) e **Loren** (Quimica e Biofisica), casal de pesquisadores.
2. **Camera:** exclusivamente **3a pessoa** sobre o ombro, com **mira central dinamica** (guia de camera, interacao, foco com Botao Direito e indicador furtivo).
3. **Combate e Armas:** foco em **corpo a corpo e sobrevivencia**, nunca shooter arcade:
   - **Maos Nuas (Super Forca):** sempre disponiveis para impacto e empurrao.
   - **Armas Brancas Improvisadas:** **Porretes**, **Vergalhoes**, **Pes de Cabra** espalhados pela cidade (oficinas, obras, calcadas).
   - **Armas de Fogo (Rarissimas):** encontradas apenas em locais especificos de alto risco, como a **Delegacia Abandonada** ou **Territorios Controlados por Gangues**, com municao escassa e barulho extremo (atrai criaturas de longe).
4. **Stealth (Furtividade):** agachar (`Ctrl`), apagar lanterna (`F`) e monitorar o indicador **OCULTO / CUIDADO / DETECTADO** permite cruzar interiores escuros e executar **Abate Furtivo Silencioso** em criaturas desatentas.
5. **Poderes Latentes, Inibidores e Transfusao de Sangue:** no inicio do jogo Roderick e Loren se movem e pulam como humanos normais, pois ainda nao controlam a energia absorvida no laboratorio. Forcar o poder anomalo (`R`) sem estabilizacao causa **sobrecarga e perda de sangue/saude**. Para ativar capacidades ampliadas (como Super Salto e poderes seguros) e necessario usar um **Inibidor / Potencializador** encontrado em farmacias/laboratorios, e **Bolsas de Transfusao de Sangue** (Farmacia Central, ambulancias, Santa Casa/Fundhospar) sao essenciais para repor o sangue perdido.
6. **Traje Anti-Chuva Acida:** durante tempestades de **Chuva Acida**, sair a ceu aberto sem protecao queima a saude continuamente, obrigando o jogador a se abrigar sob tetos/predios ate encontrar ou fabricar um **Traje de Protecao Quimica** resistente ao acido.