---
name: barrage-cut
description: Make or plan a motion edit in which a swarm rushes toward a lone subject, reverses into a near miss, pauses for a reaction, then explodes into a beat-synced reveal. Use for Barrage Cut, a projectile or particle volley edit, a gameplay-to-portrait transition, a tile-flash match cut, or a product or character reveal with this two-part rhythm. Supports fresh footage, stills, an optional audio mix, an editable shot list and an original motion demo.
---

# Barrage Cut

Give the audience one question during the rush. Can the subject survive all that motion? Let them see the answer before changing worlds.

## Direct the edit

1. Choose the subject, the approaching mass, and a detail shared by both halves. Inspect supplied clips for usable in-points, travel direction, clearance and eye line. Keep the mark on the same screen coordinate through the first reveal. Follow the user's requested framing, runtime and audio.
2. Use [the timing guide](references/direction.md) and copy [the editable timeline](assets/example.json) into a working folder. The default is a 26.04 s square edit. Work in seconds, then export a frame-accurate plan. For new music align the contact, reversal, pause, reply and hero shot to audible events. Update starts and effect spans to do that.
3. Establish the target in a wide shot. Gather the mass, stretch it, cross the impact point, then reverse the direction of travel. Show the last few trails sliding past the target. Give it a clear beat alone.
4. Tease the new image in staggered tiles. Hold on a witness long enough for the reaction to register. On the reply, cut into the detail, turn through wedges and dive through a round opening. Alternate wide and tight shots. Repeat the witness and the split portrait before the strongest pose. End with a simple outline and an iris.
5. Use the user's media or create original material for the subject. Keep source characters, watermarks, dialogue and music out of unrelated edits. Use supplied or otherwise authorized audio. If a finished mix is missing, plan sound cues explicitly and say when a proof is silent.

## Execute

Run from this skill's directory or use an absolute script path. Write all projects and outputs outside the skill folder. Follow [render and input instructions](references/render.md) for footage, trims, framing, audio and diagnostics.

- For a plan, run `python scripts/cut.py --plan shots.csv`. Include a concise creative direction and flag any missing shots.
- For an immediate motion study, run `python scripts/cut.py --demo --size 540x540 --fps 30 --out study.mp4`. This renders an original geometric eclipse sequence. Label it as a study.
- For a finished edit, populate the project's `media` map, then run `python scripts/cut.py --config edit.json --out final.mp4 --plan final.csv`. Add `--audio mix.wav` for a finished mix. Omit `--demo` to catch empty shots. Use `--soft` when flashes or glitch strips are unwanted.
- For an editor or a different rendering engine, use the same frame list, blocking and transitions. The renderer assembles shots. Supply actual action footage or animate the swarm separately for a custom subject. Never silently replace missing real shots with the demonstration.

## Check and deliver

Inspect the rendered contact, last miss, tiles, first clean reaction frame, portal, hero and end. Check full-speed playback or sample adjacent frames. Confirm the strongest beat falls on the reveal, the action reads muted, and all text fits inside the intended crop. Verify dimensions, frame count, duration and expected audio stream with a media probe. Fix stray inserts, frozen clips and mismatched cuts. Return the requested artifact, disclose demo content or absent audio, and include the editable project or plan when useful.
