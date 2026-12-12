# Configuração dos Agentes no OpenBot (CITY HELL)

Este arquivo documenta a divisão de agentes usada no OpenBot para você recriar o mesmo time no outro computador (nenhuma chave de API ou credencial é salva aqui).

## Time no OpenBot

| Agente | Perfil no OpenBot | Papel prático no projeto CITY HELL |
| :--- | :--- | :--- |
| **Gemini** | General-purpose assistant (coordenador) | Arquitetura da cena Godot (`alley_demo.gd`, `player_3d.gd`), shaders (`pixel_outline_3d`, `wet_asphalt`, `pixel_post`), integração dos `.glb`, modelagem de prédios/personagens e validação headless no Godot |
| **Claude** | General-purpose assistant | Engenharia pesada, modelagem Blender de veículos e infraestrutura urbana (`tools/blender/build_vehicles.py`), refatorações e scripts complexos |
| **Luna** | General-purpose assistant | Props urbanos, natureza e detalhes de cena no Blender (`build_nature_props.py`, `build_street_props.py`) e suporte de arte/sprites |
| **BigBig** | General-purpose assistant | Agente auxiliar geral no OpenBot (sem tarefa ativa no CITY HELL nesta etapa) |

## Time nesta máquina (Linux, Arch)

Projeto clonado em `/home/rodrigo/Workstation/cityhell`. Cada agente do OpenBot conversa com um harness local diferente:

| Agente sugerido | Provedor no OpenBot | Harness e caminho | Login |
| :--- | :--- | :--- | :--- |
| **Claude** | `claude` | `~/.local/bin/claude` | ok |
| **BigBig** | `opencode` | `~/.opencode/bin/opencode` (modelo `opencode/big-pickle`) | ok |
| **Antigravity** | `antigravity` | `~/.local/bin/agy` (usa `GEMINI_HOME`) | ok |
| **Codex** | `codex` | `~/.local/bin/codex` | ok (ChatGPT) |
| **Gemini** | sem provedor próprio | `~/.local/bin/gemini` (CLI Google) | pendente (`gemini` e login) |

- O OpenBot não tem provedor `gemini`: o caminho Google dele é o `antigravity`. O CLI `gemini` instalado serve para rodar o Google fora do OpenBot.
- `node`, `npm`, `npx`, `gemini` e `codex` ficam em `~/.local/bin` como wrappers do Node do nvm (`~/.nvm/versions/node/v22.23.2`), para abrir pelo menu sem carregar o nvm.
- Ferramentas do projeto nesta máquina: Godot `~/Apps/Godot_v4.8-stable_linux.x86_64`, Blender `~/Apps/blender-5.3.1-linux-x64/blender`.

## Como apontar os agentes para o projeto

1. Como todos os agentes estão com acesso `full`, eles já leem e escrevem em `/home/rodrigo/Workstation/cityhell` sem adicionar pasta.
2. Cada pasta de agente em `~/OpenBot/Agents/<id>` tem um `AGENTS.md` que aponta para o projeto, mais `CLAUDE.md` e `GEMINI.md` (atalhos para o mesmo arquivo) e o link `cityhell`.
3. No primeiro chat, basta mandar a mensagem da seção abaixo.

## Mensagens para começar (uma por agente)

**Claude** (base humana rigged, prioridade 1 do `docs/HANDOFF.md`):

```
Leia AGENTS.md, docs/HANDOFF.md e docs/ART_DIRECTION.md. Prioridade: baixar base humana low-poly rigged CC0 (Quaternius/Mixamo), vestir e texturizar o Roderick v4 e a Loren no Blender com scripts novos em tools/blender/, exportar glb com export_yup e pivô no chão. Depois polir o vidro e a pintura em tools/blender/build_vehicles.py.
```

**Luna** (criatura e props de praça):

```
Leia AGENTS.md e docs/HANDOFF.md. Sua tarefa: enemy_crawler.glb partindo de malha base rigged (infectado da entrada do Mini Mercado, referência docs/refs/scene_04_cidade.png) e os props de praça (chafariz, lixeira de praça, moto). Scripts em tools/blender/, glb com export_yup e pivô no chão.
```

**Gemini** (cena e integração no Godot):

```
Leia AGENTS.md, docs/HANDOFF.md e scripts/alley_demo.gd. Sua tarefa: colocar na cena os modelos novos que o Claude e a Luna exportarem, ajustar iluminação e as duas câmeras, rodar Godot --headless --import e validar a cena sem quebrar o pixel_outline_3d e o wet_asphalt.
```

**BigBig** (QA e doc):

```
Leia AGENTS.md e docs/HANDOFF.md. Sua tarefa: rodar ~/Apps/Godot_v4.8-stable_linux.x86_64 --headless --import no projeto, conferir o que quebrou, atualizar docs/HANDOFF.md com o estado real e avisar o que falta para o próximo passo.
```

## Como configurar no outro computador

1. Clone o repositório `https://github.com/rodriggopda/cityhell.git` em uma pasta local (por exemplo `~/Workstation/cityhell`).
2. No OpenBot do outro computador, crie os agentes **Gemini**, **Claude** e **Luna** (ou reutilize os existentes) e adicione a pasta clonada em **Settings > Folders** de cada agente.
3. No primeiro chat com o **Gemini**, diga apenas: `Leia README.md, AGENTS.md e docs/HANDOFF.md e continue o projeto CITY HELL`.
4. Garanta que o **Godot 4.7** e o **Blender** estejam instalados em `/Applications/` (ou informe o novo caminho no chat se estiver em Windows/Linux).
