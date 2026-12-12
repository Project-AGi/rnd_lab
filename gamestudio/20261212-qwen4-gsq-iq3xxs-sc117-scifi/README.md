# SLAGFALL :: Ashglass Foundry (vertical slice)

A late-90s-flavoured industrial sci-fi JRPG slice for Unity 6000.0.65f1. Original IP only: every name, place, corporation, material, UI frame and sound cue is invented here. No Asset Store, no downloads, no external packages. The whole scene, all meshes, materials, textures, fonts and audio are generated procedurally at runtime.

## Build
1. Unity 6000.0.65f1, empty project (3D or URP template both work - the renderer is detected at runtime).
2. Drop `Assets/Scripts/` and `Assets/Editor/` into your project.
3. In the Unity menu run **Slagfall > Build Vertical Slice Scene** (which calls `Slagfall.Editor.SceneBuilder.Build()`). It builds the whole scene from primitives, lights, fog, materials and components. No hand-authored .unity YAML is required.
4. Press Play. (You can also just press Play on an empty scene - `Game` bootstraps the world itself if it is missing.)

## Controls
| Action | Key |
|---|---|
| Move | W A S D (camera relative) |
| Run | Left Shift |
| Talk / Interact / Enter / Pick up | E or Space |
| Menu (party status, gear, orbs, items, quest, save) | Esc or I |
| Orbit camera | Right mouse drag, or , and . |
| Zoom camera | Mouse wheel |
| Battle: move cursor | Arrow keys or mouse |
| Battle: confirm | Enter / Space / E, or click |
| Battle: cancel a submenu | Backspace or right click |

## The slice
One open area with three zones: the **Kettle Ward** (industrial district: Rustline Exchange shop, Halcyon Rest Pod hotel with save, district NPCs), the **Slagmarch Slums** (shanties, steam, random encounters, orbit camera), and the **Vharn Reactor** (factory machinery, miniboss, boss).

Quest chain: **"Cold Iron"** - accept from Overseer Dask in the ward, collect 3 Ignition Cores from slum scavengers, install them in the reactor console, then defeat **Foreman-Kell Grisk** (miniboss) and the **Ashglass Sentinel** in the reactor core. Reward: credits, a level and the Sentinel Core orb.

Systems: ATB turn order battles in a separate arena with Attack / Signal / Item / Guard / Flee, enemy AI, damage numbers, XP + credits + level ups, defeat respawn at the hotel, socketable **Signal Orbs** that change what a hero can do, shop buying and selling, inventory pickups, equipment with live stat changes, party status menu, HUD with quest objective, save/load (persisted to `Application.persistentDataPath/slagfall_save.json`).

Save file location: `%APPDATA../Slagfall/slagfall_save.json` (or the Unity persistent data path for the current build).

## Code map
- `Assets/Scripts/Slagfall.cs` - types, data tables, material/texture/font/audio generation, save state.
- `Assets/Scripts/Game.cs` - bootstrap, game state, save/load orchestration.
- `Assets/Scripts/PlayerController.cs` - movement, interaction, pickups.
- `Assets/Scripts/CameraController.cs` - follow/orbit camera.
- `Assets/Scripts/NpcDialogue.cs` - NPC dialogue with speaker names, quest hooks.
- `Assets/Scripts/Quest.cs` - quest chain logic, reactor console, complete state.
- `Assets/Scripts/Battle.cs` - battle scene, ATB, commands, enemy AI, rewards, boss.
- `Assets/Scripts/Party.cs` - party state, equipment, shop UI.
- `Assets/Scripts/Inventory.cs` - inventory, pickups, credits.
- `Assets/Scripts/Hud.cs` - HUD, menus, GUI helpers.
- `Assets/Scripts/Inn.cs` - hotel/rest pod with save.
- `Assets/Editor/SceneBuilder.cs` - menu entry point, procedural scene builder.
