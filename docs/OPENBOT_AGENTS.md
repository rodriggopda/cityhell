# Configuração dos Agentes no OpenBot (CITY HELL)

Este arquivo documenta a divisão de agentes usada no OpenBot para você recriar o mesmo time no outro computador (nenhuma chave de API ou credencial é salva aqui).

## Time no OpenBot

| Agente | Perfil no OpenBot | Papel prático no projeto CITY HELL |
| :--- | :--- | :--- |
| **Gemini** | General-purpose assistant (coordenador) | Arquitetura da cena Godot (`alley_demo.gd`, `player_3d.gd`), shaders (`pixel_outline_3d`, `wet_asphalt`, `pixel_post`), integração dos `.glb`, modelagem de prédios/personagens e validação headless no Godot |
| **Claude** | General-purpose assistant | Engenharia pesada, modelagem Blender de veículos e infraestrutura urbana (`tools/blender/build_vehicles.py`), refatorações e scripts complexos |
| **Luna** | General-purpose assistant | Props urbanos, natureza e detalhes de cena no Blender (`build_nature_props.py`, `build_street_props.py`) e suporte de arte/sprites |
| **BigBig** | General-purpose assistant | Agente auxiliar geral no OpenBot (sem tarefa ativa no CITY HELL nesta etapa) |

## Como configurar no outro computador

1. Clone o repositório `https://github.com/rodriggopda/cityhell.git` em uma pasta local (por exemplo `~/Workstation/cityhell`).
2. No OpenBot do outro computador, crie os agentes **Gemini**, **Claude** e **Luna** (ou reutilize os existentes) e adicione a pasta clonada em **Settings > Folders** de cada agente.
3. No primeiro chat com o **Gemini**, diga apenas: `Leia README.md, AGENTS.md e docs/HANDOFF.md e continue o projeto CITY HELL`.
4. Garanta que o **Godot 4.7** e o **Blender** estejam instalados em `/Applications/` (ou informe o novo caminho no chat se estiver em Windows/Linux).
