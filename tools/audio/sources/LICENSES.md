# Fontes de audio externas (todas CC0, dominio publico)

Usadas por `tools/audio/build_audio.py` para chuva, trovao, passos e respingos.

| Arquivo | Autor | Origem | Licenca |
| --- | --- | --- | --- |
| `rain_ylmir_3.mp3` | Ylmir | https://opengameart.org/content/rain-loopable | CC0 |
| `rain_thunder_wuxiascrub.ogg` | WuxiaScrub | https://opengameart.org/content/rain-long-thunder | CC0 |
| `Fantozzi-Stone*.ogg` | Fantozzi | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone | CC0 |
| `splash*_peludo.wav` | Peludo | https://opengameart.org/content/water-splash-and-sand-footsteps | CC0 |
| `swishes/swish-3.wav`, `swish-9.wav`, `swish-12.wav` | artisticdude | https://opengameart.org/content/swishes-sound-pack | CC0 |

Os demais sons (vento, zumbido, lanterna, menu) sao sintetizados pelo proprio script.

Pasta `rubberduck/` (impactos, portas e quebras): autor rubberduck, https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx, CC0 (confirmado na pagina).

Pasta `greenfox/` (`glass_breaking.wav`): pagina de origem nao localizada, licenca NAO confirmada. Confirmar ou trocar antes de publicar.

## Passos por superficie

| Arquivo | Autor | Origem | Licenca | Transformacao |
| --- | --- | --- | --- | --- |
| `kdd_steps/wood01.ogg`, `wood02.ogg`, `wood03.ogg` | TinyWorlds | https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud | CC0 | `step_wood_1..4.wav`: mono 44,1 kHz, tom 0,86 a 1,08, normalizado, fade |
| `kdd_steps/leaves01.ogg` | TinyWorlds | mesma pagina | CC0 | `hit_trash.wav` (0,3 s, com baque sintetizado) |
| `kdd_steps/` (stone, gravel, leaves02, mud) | TinyWorlds | mesma pagina | CC0 | baixados, ainda nao usados |
| `metal_steps/metal_steps.ogg` | Thimras | https://opengameart.org/content/metal-footsteps-on-concrete | CC0 | `step_metal_1..4.wav`: quatro passos recortados (0,35 s, 0,62 s, 0,95 s, 1,24 s), 0,32 s cada, normalizado, fade |

## Veiculos (baixados, ainda sem uso: nenhum veiculo anda no jogo)

| Arquivo | Autor | Origem | Licenca | Observacao |
| --- | --- | --- | --- | --- |
| `engine_loops/loop_0.wav`, `loop_1_0.wav` a `loop_5_0.wav` | domasx2 | https://opengameart.org/content/racing-car-engine-sound-loops | CC0 | recortes de gravacao de dominio publico (pdsounds.org), so o tom muda entre arquivos, loop "semi-suave" segundo o autor, vale conferir a emenda ao usar |

## Categorias sem fonte livre confirmada

- Ambiente de cidade noturna: so achei o "Scifi City - Ambient Loop" (TinyWorlds, CC0), que e ficcao cientifica e nao serve; as demais opcoes sao CC-BY, CC-BY-SA, pagas ou sem licenca visivel.
- Arremesso de objetos: nenhum pacote CC0 dedicado; os swishes de artisticdude ja cobrem o gesto e a quebra vem do rubberduck.
- Interface: resolvido, ver tabela abaixo.

## Interface

| Arquivo | Autor | Origem | Licenca | Uso |
| --- | --- | --- | --- | --- |
| `menu_sounds/menu_change.ogg` | fvcalderan | https://opengameart.org/content/menu-sounds | CC0 | `ui_move.wav` (mono 44,1 kHz, normalizado, fade) |
| `menu_sounds/menu_accept.ogg` | fvcalderan | mesma pagina | CC0 | `ui_confirm.wav` |
| `menu_sounds/menu_cancel.ogg` | fvcalderan | mesma pagina | CC0 | `ui_back.wav` |
