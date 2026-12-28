# Menú de consulta. No teletransporta.
tellraw @s {"text":"Esterri y cuevas  •  Pulsa el destino y luego Intro","color":"gold"}
tellraw @s {"text":"› Esterri d’Àneu  ·  15 -1318 -1","color":"aqua","underlined":true,"clickEvent":{"action":"suggest_command","value":"/function catalunya:esterri"}}
tellraw @s {"text":"› Cueva de Tarragona  ·  5355 -1810 82887","color":"aqua","underlined":true,"clickEvent":{"action":"suggest_command","value":"/function catalunya:cueva"}}
tellraw @s {"text":"› Cueva de Vilanova  ·  24632 -1828 77191","color":"aqua","underlined":true,"clickEvent":{"action":"suggest_command","value":"/function catalunya:cueva_vilanova"}}
tellraw @s {"text":"‹ Volver","color":"yellow","underlined":true,"clickEvent":{"action":"run_command","value":"/function catalunya:ayuda"}}
