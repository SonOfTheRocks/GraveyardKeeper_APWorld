# Graveyard Keeper

Graveyard Keeper turns technology research and quest rewards into Archipelago checks.
Research follows its normal point costs and prerequisites, while the preview shows the
randomized items awarded by each check. Receive recipes, blueprints, gathering abilities
and upgrades from your multiworld to unlock them in your own game.

This integration is under development. Use matching APWorld and GraveyardKeepelago
client versions, and install every DLC enabled in your seed. The client currently
supports Graveyard Keeper on Windows with BepInEx 5.x x64.

Ordinary self-researched technologies deliberately award three checks together.
Using a recipe book awards its single check. Some technologies grant checks when the
quest researches them, such as Jelly from Krezvold's slime quest. First Slice, Grave
Plate, and Iron use their existing quest reward checks.

Research that costs points requires a repeatable source of each listed color.
The logic counts sawing flitch for red, making berry juice or preparing flour
after unlocking Bread for green, and cutting quarried stone for both colors.
For blue points, it counts crafting stone grave fences, conical flasks or
hemp rope with a renewable supply of materials. Where gathering wears out
tools, the logic requires access to replacement whetstones. Each item can
only be studied once, so points from studying are outside the logic.

The advanced healer technologies require Soul Gratitude. The basic healer
can heal Greed-only souls with flesh. Releasing those healed souls through
the Soul Portal provides a repeatable source before any healer upgrades.

After the First Slice check, wait until you receive **Extract: Flesh** from the
multiworld. Extract flesh from the tutorial corpse on the preparation table to
continue Gerry's burial tutorial and meet the Bishop.

The goal is either restoring the portal on Witch Hill or reaching the graveyard rating
chosen in the seed. Optional traps spawn bats or green slimes near the player.

See the [setup guide](setup/en) to install the client and connect.
