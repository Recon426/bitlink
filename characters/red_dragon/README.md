# Marcus Diaz – The Red Dragon

Rigged, textured game character built from the reference sheet, in a stylised mid-poly look: chiselled planes, large readable folds, chunky hair and painted light instead of fine surface detail. 178 cm, metres, faces -Y in Blender (+Z forward in glTF).

## Files

| Path | Use |
|---|---|
| `blend/Marcus_RedDragon.blend` | Editable master (Blender 5.x). Textures are linked from `../textures`, so keep the folder layout. |
| `export/Marcus_RedDragon.glb` | Unmasked: beard on, no mask |
| `export/Marcus_RedDragon_Masked.glb` | Masked: `Mask` on, `Beard` mesh removed (it would poke through) |
| `export/Marcus_RedDragon.fbx` | Everything, mask **and** beard. Hide one of the two in engine. Textures are not embedded. |
| `export/FX_RedLoong_Dragon.glb` | Translucent dragon, own 50-joint skeleton, 48-frame coil loop |
| `export/FX_RedLoong_ChiAndTrails.glb` | Fist chi, tattoo glow shell, strike trails |
| `textures/` | `BaseColor`, `ORM` (R occlusion, G roughness, B metallic), `Normal` (OpenGL, +Y), `Emissive`. 2K or smaller; the dragon effect strip is 512 × 4096. |
| `blend/Marcus_MartialArts.blend` | Same character with the 67 martial arts clips as actions |
| `animations/Marcus_MartialArts.glb` | Unmasked character plus all 67 clips in one file |
| `animations/fbx/` | One FBX per clip, skeleton only, same skeleton as the character FBX |
| `animations/clips.json` | Length, loop flag, hit frames, travel, source clip and check results for every clip |
| `fight/` | Stairwell fight scene, see below |
| `renders/` | Turnaround, close-ups, combat pose, effects, pose sheet, comparison with the reference |
| `source/` | Scripts that generate all of the above |

## Meshes

61.9k triangles unmasked, 62.7k masked. Vest, Hood, Zipper, Pants, Belt, Sash, Gloves, Wraps, KneeGuards, Boots, Pockets, Body, Hair, Beard, Brows, Eyes, Mouth and Mask are separate objects. Skin hidden under the clothing has been removed. The trousers are sculpted at high density and then reduced, so they are triangulated; most other parts are quads.

## Rig (`RIG_Marcus`)

87 deform bones, at most 4 influences per vertex. Controls are custom properties on the armature object:

| Property | Effect |
|---|---|
| `ik_arm_l/r`, `ik_leg_l/r` | 0 = FK, 1 = IK (`CTRL_hand_ik_*`, `CTRL_foot_ik_*`, elbow and knee poles) |
| `foot_roll_l/r` | Negative = heel, 0–50 = ball, above 50 = toe (IK legs) |
| `eye_track` | Eyes follow `CTRL_eyes` |
| `mask_on` | Swaps masked / unmasked |
| `chi_power` | 0–5 brightness of all Red Loong effects |

Also: jaw bone, twist bones in all limbs, knee helper bones, a `root` bone for root motion, and four 5-bone sash chains (`sash_a`–`sash_d`) for engine physics.

**Shape keys (20):** 15 single controls plus `EXPR_Angry`, `EXPR_Focused`, `EXPR_Hurt`, `EXPR_Shout`. Set the same key on Body, Beard, Brows, Mouth and Mask.

**Actions:** `Pose_*` (12 test poses and the A-pose), `RigTest_AllPoses`, `Idle_CombatStance`, `Attack_StraightPunch_RootMotion`, `Attack_SpinningKick`. The last three are short demonstration clips, not finished animation.

## Martial arts clips

67 clips, 30 fps, 178 seconds in total. Every fight clip starts left foot forward, so `Lead` is his left side and `Rear` his right.

| Group | Clips |
|---|---|
| `MA_Idle_`, `MA_Move_` | Bounce, Advance, Retreat, QuickAdvance, QuickRetreat, DashAdvance, SideStep L/R, SwitchStance |
| `MA_Punch_` (11) | Jab, Cross, Hook, Uppercut, Backfist, BodyJab, BodyCross, BodyHook |
| `MA_Kick_` (13) | Front, Push, Side, Roundhouse, BodyRoundhouse, Double, Axe, Crescent, Back, SpinningBack, SpinCrescent, Capoeira |
| `MA_Block_` (8), `MA_Evade_` (4) | High, mid, low and two-handed blocks; Dodge and Duck L/R |
| `MA_Combo_` | Light (jab, cross, hook), Heavy (jab, cross, body roundhouse), BlockCounter (high block, uppercut, spinning back kick) |
| `MA_React_` | Hit_Head Front / FromL / FromR, Hit_Body, Stagger_Back, Knockdown |
| `MA_Ground_` | Lie (loop), GetUp, CrouchToLie, LieToCrouch, CrouchToReady |
| `MA_Stance_`, `MA_Emote_`, `MA_Form_` | StandToReady, ReadyToRelax, BowToReady, Taunt, Victory, three long forms |

- **Loops:** Idle_Bounce, Move_Advance, Move_Retreat, Move_QuickAdvance, Move_QuickRetreat, Ground_Lie.
- **Root motion** is on the `root` bone in every clip that travels.
- **Hit frames** are in `clips.json` and as `HIT` pose markers in the .blend. They are the frame of furthest reach (lowest point for low blocks), found automatically, so check them against your hit boxes. FBX and GLB do not carry them.
- **Hand-made parts:** the capture has no hit reactions. The impact in every `MA_React_` clip, the breathing in `Ground_Lie`, the finger poses and the sash movement were made for this project. The body underneath is captured motion.
- Facial expressions are not animated.

## Stairwell fight

Marcus against two faceless mannequins on a concrete landing, 27 shots, 1114 frames at 30 fps (37 s). It follows the shot order, timing and mood of a reference reel. No footage, music or watermark from the reel is included.

| Path | Use |
|---|---|
| `renders/Stairwell_Fight.mp4` | Finished video, 1280 x 720, with sound |
| `fight/StairwellFight.blend` | Whole scene: set, lights, three characters, 27 cameras bound to timeline markers. Textures are packed. |
| `fight/Stairwell_P6.glb` | Set only, no lights |
| `fight/StairwellFight_Characters.glb` | The three characters with the full fight as one animation |
| `fight/textures/` | Painted concrete and sign |
| `source/fight/` | Scripts. `shots.py` is the shot list: positions, clips, hit frames, holds, cameras |

- **Rivals:** `RIG_Rival_A` (bald) and `RIG_Rival_B` (dark cap) use Marcus's skeleton, so all 67 clips play on them.
- **Movement:** built from the `MA_` clips, re-timed so each blow lands on its frame. Arms and legs are then solved so the strike touches its target.
- **Hand-made:** the grabs, tackle, clinch, foot catch, floor sweep, the leap from the stairs, hit reactions and footwork between blows. Expect some foot sliding on the fastest steps.
- **Characters jump between shots.** Positions are set per shot for the camera, as in an edited film, so the fight is not one continuous take. In the GLB, characters who are out of a shot stay visible; the .blend hides them.
- Marcus's expressions change per shot in the .blend only.

## Red Loong effects

In the `FX_RedLoong` collection, hidden by default. Enable it in the viewport and render to see it. The trails are shaped for one strike each. The dragon loops around the character's origin; raise the influence of its `Follow Marcus` constraint to make it follow the root.

## Tattoo side

The sheet's caption says *right arm*, but its front, back and side drawings show the marking on the character's **left** arm. The model follows the drawings. For the other arm, assign the `Body_TattooRightArm` material (`T_BodyTattooRight_*`). The glow shell only fits the left arm.

## Sources and licence

- Body base, morph targets and starting skin weights: MakeHuman / MPFB2 assets, **CC0 1.0** (<https://github.com/makehumancommunity/mpfb2>, `LICENSE.ASSETS.md`). Reshaped, re-weighted and retextured. No MPFB program code is used.
- Face paint, chest and back dragons and tattoo are derived from the supplied reference sheet, so the rights to those designs stay with whoever holds the rights to the sheet.
- Martial arts clips: motion from the **Open Motion Project by ACCAD / The Ohio State University** (performer "Male 2"), licensed **CC BY 3.0** (<https://creativecommons.org/licenses/by/3.0/>, <https://accad.osu.edu/research/motion-lab/mocap-system-and-data>). Changes: retargeted, trimmed, mirrored, re-timed, blended, feet and hands corrected against the floor. **Commercial use is allowed, but the credit must appear in your game or its documentation**, for example: *"Motion capture: Open Motion Project by ACCAD / The Ohio State University, CC BY 3.0, modified."*
- Mannequins: same MakeHuman CC0 base.
- Stairwell textures and props (light fitting, fire extinguisher, fire alarm, fuse box): **Poly Haven**, **CC0 1.0** (<https://polyhaven.com/license>), repainted to match Marcus. Walls, stairs, rails and sign were modelled here.
- Fight sound effects are synthesised, no samples.
- Clothing, equipment, hair, rig, effects and remaining textures were made for this project.

## Rebuilding

`source/` needs Python with `bpy` 5.x, numpy, scipy, opencv, scikit-image and trimesh, and a clone of MPFB2. Copy the scripts to `work/src/`, put the reference sheet at `work/ref.png`, create `work/out` and `work/tex`, set `MPFB2_DIR` to the clone, then run from `work/`:

```
python src/make.py
python src/scene.py ao
python src/paint.py 2048 upper lower gear boots sash mask hairtex eyetex head body
python -c "import sys; sys.path.insert(0,'src'); import fx; fx.textures()"
cp tex/T_*.png <output>/textures/
python src/assemble.py <output>
python src/final.py <output> front rear side three_quarter face masked combat wire fx_punch fx_kick pose:Combat_Stance ...   # one pose:<name> per test pose
python src/sheets.py <output>   # needs all 12 pose renders
```

`folds.py` holds the cloth folds, `stylize.py` the plane chiselling, `rig.py` the skeleton and poses, `fx.py` the effects. The FX textures must be written after `body` and before the copy.

For the martial arts clips, download and unpack the "Male 2" BVH archive from the ACCAD page above, then:

```
python src/retarget.py <output> <bvh folder>
python src/ma_export.py <output> glb
python src/ma_export.py <output> fbx 0 1
python src/ma_check.py <output> glb
```

The fight is built from the same `work/` folder with the scripts in `source/fight/` also copied to `work/src/`. Set `FIGHT_ASSETS` to a folder, run `fetch_assets.py` inside it, then: `mannequin.py`, `setstyle.py <FIGHT_ASSETS>`, `clipcache.py`, `solve.py`, `build.py`, `render.py 0 1`, `post.py <file.mp4>`, `fight_export.py blend|set|chars`. Some scripts expect the character folder at `../`; adjust the paths at the top if yours is elsewhere.
