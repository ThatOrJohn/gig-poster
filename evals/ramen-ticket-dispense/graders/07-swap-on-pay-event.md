---
type: llm
---
PASS if the final response gives JavaScript that switches the sprite from ramen-machine.svg to ramen-machine-paid.svg in response to the player paying (a function or event handler the game calls), and the swap is not driven by a timer or an endless loop.
FAIL if there is no such snippet, it swaps on a timer or loop, or it refers to files other than these two.
