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

## Red Loong effects

In the `FX_RedLoong` collection, hidden by default. Enable it in the viewport and render to see it. The trails are shaped for one strike each. The dragon loops around the character's origin; raise the influence of its `Follow Marcus` constraint to make it follow the root.

## Tattoo side

The sheet's caption says *right arm*, but its front, back and side drawings show the marking on the character's **left** arm. The model follows the drawings. For the other arm, assign the `Body_TattooRightArm` material (`T_BodyTattooRight_*`). The glow shell only fits the left arm.

## Sources and licence

- Body base, morph targets and starting skin weights: MakeHuman / MPFB2 assets, **CC0 1.0** (<https://github.com/makehumancommunity/mpfb2>, `LICENSE.ASSETS.md`). Reshaped, re-weighted and retextured. No MPFB program code is used.
- Face paint, chest and back dragons and tattoo are derived from the supplied reference sheet, so the rights to those designs stay with whoever holds the rights to the sheet.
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
