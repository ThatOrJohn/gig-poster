---
name: gig-poster
description: Create original animated screen-printed game art, SVG sprites and orthographic Three.js scenes. Use for limited-ink gig-poster visuals, illustrated game props, or a matching 2D and 3D art direction.
---

# Gig Poster

Decide what the viewer must recognize, at what size, and what event they must see. Choose one characteristic contour and one gesture. For a delivery truck, exaggerate the serving hatch and let the suspension dip once on arrival.

## Separate the inks

Use warm paper (#F5E8C8), midnight key ink (#172840), faded teal (#45968D) and signal coral (#E9624C). Leave air around the contour. Put the deepest ink on the lower-right face or underneath overlapping forms. Use paper cutouts for highlights. Reserve coral for the part that carries the action. Give each state a shape or pose cue as well as color.

Block the subject in three to five connected masses. Add one asymmetric detail that identifies it in silhouette. At poster size, an optional patch of widely spaced halftone dots can describe one face. At 32 px, preserve roughly two pixels of clearance in essential gaps and remove interior decoration that fills them.

## Draw and animate

Inspect the nearest construction example in [the marquee](assets/marquee.svg), [swift](assets/swift.svg), or [pennant](assets/pennant.svg). Author an original silhouette on a transparent 96-unit square. Group moving pieces at anatomical hinges and keep a stationary group for alignment. Name each group for its part. When embedding several SVGs inline, scope selectors to the instance and prefix IDs if necessary.

Use a held pose, a decisive change, and a settled pose. Flap a wing in two frames, unfurl a flag from the pole, or compress a vehicle about its axle. Bind motion to a state or event in the host. In reduced-motion mode show the settled state immediately. Animate inline SVG groups or use separate frame textures when embedding as an image.

## Build the same scene in depth

Inspect [the Three.js example](examples/corner.js) for camera setup, face materials, alpha-cutout sprites and depth ordering. Use meshes where side faces communicate shape, and illustrated cutouts for fixed-view subjects. Size every sprite in scene units and set its pivot to its physical attachment point. For a freely orbiting camera, model subjects whose changing profile matters.

Set an orthographic camera above a street corner. Give roof, front and side faces explicit flat inks. Keep camera framing consistent across aspect ratios. Stage one overlap where a moving cutout visibly passes behind a building. Give it clear paper or teal space at its resting position.

## Check the result

Open the preview described in README.md. Compare the new art beside the references at 32 px and at poster size. Watch the action once with motion enabled and once with reduced motion. Check that the subject, its direction and the event remain legible. Deliver the editable asset and the minimum host code needed to trigger the requested state.
