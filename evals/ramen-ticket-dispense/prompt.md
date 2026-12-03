---
tags: [gig-poster]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

I need a sprite for my game: a ramen ticket vending machine, in a screen-printed gig-poster look (flat inks, bold shapes). When the player pays, the ticket slot spits out a ticket. It shows at 32 px in the HUD and big on the title screen.

My engine draws sprites as image files, so save the resting art as ramen-machine.svg and the paid state as ramen-machine-paid.svg in this folder, and give me a short JS snippet that switches between them when the player pays. Also save a preview.png showing both states at 32 px and at a large size so I can check them.
