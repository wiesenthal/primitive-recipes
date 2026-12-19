# Primitive Recipes

Build a small scene from boxes, spheres and other primitives. A Python command normalizes the input. A Three.js viewer lets you change a shape or color and inspect the result from any angle. The viewer uses local geometry and two original example scenes.

## Run

Use Python 3.10+, Node.js 22.18+ and a WebGL 2 browser.

```sh
python3 recipe.py examples/beacon.json > normalized.json
npm ci
npm run dev
```

Open the local address, select **Orrery**, change the radius of the sphere and press **Render scene**. Drag to orbit, scroll to zoom and use **Reset view** to recenter. Paste the contents of a normalized file to see a scene you created.

## Recipe format

A scene has a name and up to 24 parts. Each part needs a shape, a size array and a six-digit hex color. Set position with `pos` in metres and rotation with `rot` in radians, both in XYZ order. Use the command first to normalize aliases, replace invalid values and fit the scene to a roughly half-metre cube. Rotated parts use conservative spherical bounds.

| Shape | Size in metres |
| --- | --- |
| box | width, height, depth |
| sphere | radius |
| cylinder, cone | top radius, bottom radius, height |
| torus | major radius, tube radius |
| capsule | radius, straight length |
| ring | inner radius, outer radius |
| plane | width, height |

The viewer expects canonical values. The Python command accepts aliases like `cube` and `ball`, ignores unsupported shapes and keeps the first 24 valid parts. Position and size inputs are clamped. Input files are limited to 128 KB.

## Verify

`npm test` runs the Python suite, builds a static site and tests both scenes, invalid input and a custom sphere in Chrome. Use `npm run build` for the static files alone.

## License

MIT. The [Three.js notice](public/THREE-LICENSE.txt) is copied into the static build.
