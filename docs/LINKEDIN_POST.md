# LinkedIn draft

Image: docs/proof/before_after_web.jpg

---

I build VR levels with AI agents, and one thing kept bothering me: they place objects slightly off, like a pedestal 18 cm off centre or one lamp 4 cm higher than its twin. In a headset you notice it right away.

So I wrote a skill for it. It gives the agent a placement order (focal axis first, then mirror pairs, rows, grid and rotation steps) and a Python audit that reads a scene export and reports every deviation in centimetres and degrees, with a corrected transform it can apply back.

The image is a demo hall built in Blender with seven deliberate errors, before and after the fix. The audit found all seven. After the fix it reports zero.

It runs end to end in Blender. The Unity adapter compiles but I haven't run it in the editor yet, and the Godot one is untested. It also can't judge taste: you still tag what should be symmetric.

Open source, MIT: https://github.com/Huzzzaif/level-composition-skill

If you design levels, I'd like to hear what rules you would add.

---

Optional line to add after the first paragraph, only if you want to share it:

"I have ADHD, and an off-centre layout is the first thing I see in a room."
