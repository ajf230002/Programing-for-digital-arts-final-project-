import os
from pbr_engine import (
    load_image,
    save_image,
    make_seamless,
    generate_height_map,
    generate_normal_map,
    generate_roughness_map,
    generate_ao_map,
    pack_orm_map,
)

os.makedirs("output", exist_ok=True)

albedo = load_image("samples/input_texture.png")
seamless_albedo = make_seamless(albedo, overlap_ratio=0.25)

height = generate_height_map(seamless_albedo, contrast=1.3, blur_radius=2)
normal = generate_normal_map(height, strength=3.0)
roughness = generate_roughness_map(height, invert=True)
ao = generate_ao_map(height, radius=20, strength=1.8)
orm = pack_orm_map(ao, roughness, metallic_val=0.0)

save_image(seamless_albedo, "output/albedo_seamless.png")
save_image(height, "output/height.png")
save_image(normal, "output/normal.png")
save_image(roughness, "output/roughness.png")
save_image(ao, "output/ao.png")
save_image(orm, "output/orm_packed.png")

print("All PBR maps generated in /output!")
