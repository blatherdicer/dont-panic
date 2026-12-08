Regenerates the device artwork (assets/device.jpg) from the original image.
Run from a scratch folder containing source.jpg as src.jpg:
  python3 build_layout.py        # synthesises the paint and places the widgets -> bg.npy, comp.npy, wm.npy, boxes.npy
  python3 weather_and_light.py   # weathering, shadows, bevel, grade -> Dont_Panic_full.png (1290 x 2796)
Widget positions in src.html (const G) must be updated if the layout changes.
  python3 add_labels.py Dont_Panic_full.png Dont_Panic_labeled.png   # SCAN label, thumbs-up and teacup icons
  python3 make_assets.py ../assets Dont_Panic_labeled.png   # device.jpg + PUSH cap images
