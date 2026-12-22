## How to read this

- The report is one full run of the final build, with one group run again. In the full run the story check "Ten sections each draw a different picture" counted nine. Run again on its own it counted ten. The cause was not traced; the full run draws several pages at once, so timing is likely.
- Speed depends on what else the computer is doing. In an earlier run another program was rendering on this Mac and the car dropped as low as 18 frames a second.
- During the speed run Chrome held every page to about 30 frames a second, an empty page included. The first speed check covers that case. The others were made with the limit lifted, so they count the frames the browser could prepare. No screen shows 200 or more a second. Read them as headroom, not as what you see.
- In an earlier run on the same day, without that limit, the car turned at a steady 60 frames a second on this 60 Hz test browser, whole and taken apart. The model gained about 1% more triangles after that.

- The public address was tested separately on 23 December 2026. All nine phone checks passed there, in Chrome's phone emulation. On a simulated slow mobile connection (about 2 megabits a second in effect) the car appeared after 8 seconds and everything had loaded after 28. Without that limit both took about a second.

## Not tested

- A real phone or tablet. Try one before you rely on it.
- Safari, Firefox and Edge. All checks ran in Chrome.
- Windows, including `scripts/render.bat`, and OptiX on an NVIDIA card.
- The 3D car on the private Claude page. In the Claude app on the test Mac 3D was switched off, so only the replacement picture was seen there. The same files draw the car in a local frame with matching restrictions.

## Faults found and fixed while testing

| Fault | Fix |
|---|---|
| The highlight on a chosen panel showed blocky patches | It is now drawn slightly in front of the panel |
| The camera ignored the "reduce motion" setting | It now cuts instead of flying |
| A battery saver's 30-frame limit was taken for a slow device, so detail dropped for nothing | The site now times the screen itself first |
| The page stayed empty where the browser refuses saved data | It now starts without it |
| "Back to the story" always returned to the first section | It returns to the section you left |
| Light showed through beside the rear door glass | A solid seal sits behind the pillar |
| A short message covered part of the open panel | It now sits in the space beside the panel |
| With 3D switched off, the page showed its loading screen for ever, on top of the explanation | It now shows a picture of the car, the reason and what to do |
| The car seated four | It has a fifth seat and a folding armrest |
