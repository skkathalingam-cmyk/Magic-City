import os
import math
import numpy as np
from PIL import Image

OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\Textures"
SIZE = 1024  # 1024x1024 crisp tileable PBR maps (4x4m / 8x8m texel density ~256-512 px/m)
os.makedirs(OUT_DIR, exist_ok=True)


def tile_noise(h, w, freq, seed=0):
    """Smooth tileable value noise via periodic bilinear interpolation."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    y = (np.arange(h, dtype=np.float32) / h) * freq
    x = (np.arange(w, dtype=np.float32) / w) * freq
    y0 = np.floor(y).astype(np.int32) % freq
    x0 = np.floor(x).astype(np.int32) % freq
    y1 = (y0 + 1) % freq
    x1 = (x0 + 1) % freq
    ty = (y - np.floor(y))[:, None]
    tx = (x - np.floor(x))[None, :]
    ty = ty * ty * (3.0 - 2.0 * ty)
    tx = tx * tx * (3.0 - 2.0 * tx)
    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]
    top = c00 * (1.0 - tx) + c10 * tx
    bot = c01 * (1.0 - tx) + c11 * tx
    return top * (1.0 - ty) + bot * ty


def fbm_tile(h, w, freqs=(4, 8, 16, 32, 64), seed=1):
    out = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for i, f in enumerate(freqs):
        out += tile_noise(h, w, f, seed + i * 17) * amp
        norm += amp
        amp *= 0.5
    return out / norm


def height_to_normal(height, strength=3.0):
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([
        (nx * inv_len) * 0.5 + 0.5,
        (ny * inv_len) * 0.5 + 0.5,
        (nz * inv_len) * 0.5 + 0.5,
    ], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(name, arr):
    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(OUT_DIR, name))


def save_u8_rgb(name, arr):
    Image.fromarray(arr, mode="RGB").save(os.path.join(OUT_DIR, name))


def save_gray(name, arr):
    Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="L").save(os.path.join(OUT_DIR, name))


def build_plaza_stone():
    """Varied-size warm beige/cream stone slabs (ashlar running bond) with grout, wear, normal, rough, AO."""
    S = SIZE
    rng = np.random.default_rng(101)
    # 8 rows of varied-height courses summing to S
    row_h = [128, 160, 96, 128, 160, 96, 128, 128]
    groove = 4
    height = np.ones((S, S), dtype=np.float32)
    tone = np.ones((S, S), dtype=np.float32)
    rough_var = np.zeros((S, S), dtype=np.float32)
    ao = np.ones((S, S), dtype=np.float32)

    y_cur = 0
    for ri, rh in enumerate(row_h):
        # 4 or 6 slabs per row, staggered offset
        n_cols = 4 if rh >= 128 else 6
        offset = (ri * 192) % S
        # generate widths summing to S
        base_w = S // n_cols
        widths = [base_w] * n_cols
        widths[-1] += S - sum(widths)
        x_cur = offset
        for w in widths:
            slab_tone = rng.uniform(0.92, 1.07)
            slab_rough = rng.uniform(-0.045, 0.045)
            for dy in range(rh):
                yy = (y_cur + dy) % S
                edge_y = min(dy, rh - 1 - dy)
                if edge_y < groove:
                    g = 0.0
                elif edge_y < groove + 4:
                    g = (edge_y - groove + 1) / 5.0
                else:
                    g = 1.0
                for dx in range(w):
                    xx = (x_cur + dx) % S
                    edge_x = min(dx, w - 1 - dx)
                    if edge_x < groove:
                        gx = 0.0
                    elif edge_x < groove + 4:
                        gx = (edge_x - groove + 1) / 5.0
                    else:
                        gx = 1.0
                    m = min(g, gx)
                    if m < 1.0:
                        height[yy, xx] = min(height[yy, xx], 0.15 + 0.85 * m)
                        ao[yy, xx] = min(ao[yy, xx], 0.58 + 0.42 * m)
                    else:
                        tone[yy, xx] = slab_tone
                        rough_var[yy, xx] = slab_rough
            x_cur = (x_cur + w) % S
        y_cur += rh

    grain = fbm_tile(S, S, (8, 16, 32, 64, 128), seed=202)
    macro = fbm_tile(S, S, (2, 4, 8), seed=303)
    # Stone grain subtle height
    height = height * 0.88 + grain * 0.12
    # Warm beige/cream base color (#D8CBB8 range)
    base_rgb = np.array([0.825, 0.772, 0.692], dtype=np.float32)
    grout_rgb = np.array([0.505, 0.468, 0.415], dtype=np.float32)
    grout_mask = np.clip((height - 0.30) / 0.45, 0.0, 1.0)[..., None]
    stone_col = base_rgb[None, None, :] * (tone[..., None]) * (0.91 + 0.18 * grain[..., None]) * (0.94 + 0.12 * macro[..., None])
    # Slight dirt darkening near joints
    edge_dirt = 0.88 + 0.12 * ao[..., None]
    albedo = grout_rgb[None, None, :] * (1.0 - grout_mask) + stone_col * edge_dirt * grout_mask
    rough = np.clip(0.79 + rough_var + (grain - 0.5) * 0.12 + (1.0 - grout_mask[..., 0]) * 0.12, 0.68, 0.94)
    ao_final = np.clip(ao * (0.92 + 0.08 * grain), 0.45, 1.0)

    save_rgb("T_ZA_Plaza_Albedo.png", albedo)
    save_u8_rgb("T_ZA_Plaza_Normal.png", height_to_normal(height, strength=3.6))
    save_gray("T_ZA_Plaza_Roughness.png", rough)
    save_gray("T_ZA_Plaza_AO.png", ao_final)


def build_podium_concrete():
    """Architectural precast concrete panels with seams, tie-holes, micro-grain, subtle weathering."""
    S = SIZE
    rng = np.random.default_rng(404)
    rows, cols = 4, 4
    ph, pw = S // rows, S // cols
    groove = 3
    height = np.ones((S, S), dtype=np.float32)
    tone = np.ones((S, S), dtype=np.float32)
    ao = np.ones((S, S), dtype=np.float32)

    for r in range(rows):
        for c in range(cols):
            pt = rng.uniform(0.955, 1.045)
            y0, x0 = r * ph, c * pw
            tone[y0:y0+ph, x0:x0+pw] = pt
            # seams
            height[y0:y0+groove, x0:x0+pw] = 0.25
            height[y0+ph-groove:y0+ph, x0:x0+pw] = 0.25
            height[y0:y0+ph, x0:x0+groove] = 0.25
            height[y0:y0+ph, x0+pw-groove:x0+pw] = 0.25
            ao[y0:y0+groove+4, x0:x0+pw] = np.minimum(ao[y0:y0+groove+4, x0:x0+pw], 0.72)
            ao[y0+ph-groove-4:y0+ph, x0:x0+pw] = np.minimum(ao[y0+ph-groove-4:y0+ph, x0:x0+pw], 0.72)
            ao[y0:y0+ph, x0:x0+groove+4] = np.minimum(ao[y0:y0+ph, x0:x0+groove+4], 0.72)
            ao[y0:y0+ph, x0+pw-groove-4:x0+pw] = np.minimum(ao[y0:y0+ph, x0+pw-groove-4:x0+pw], 0.72)
            # 4 subtle form-tie holes per panel
            for hy in (y0 + 28, y0 + ph - 28):
                for hx in (x0 + 28, x0 + pw - 28):
                    yy, xx = np.ogrid[hy-4:hy+5, hx-4:hx+5]
                    mask = (yy - hy) ** 2 + (xx - hx) ** 2 <= 12
                    height[hy-4:hy+5, hx-4:hx+5][mask] = 0.35
                    ao[hy-4:hy+5, hx-4:hx+5][mask] = 0.62

    grain = fbm_tile(S, S, (8, 16, 32, 64, 128), seed=505)
    macro = fbm_tile(S, S, (2, 4, 8), seed=606)
    height = height * 0.90 + grain * 0.10
    base_rgb = np.array([0.745, 0.738, 0.718], dtype=np.float32)
    albedo = base_rgb[None, None, :] * tone[..., None] * (0.93 + 0.14 * grain[..., None]) * (0.94 + 0.12 * macro[..., None]) * (0.86 + 0.14 * ao[..., None])
    rough = np.clip(0.84 + (grain - 0.5) * 0.12 + (macro - 0.5) * 0.08, 0.72, 0.95)

    save_rgb("T_ZA_Podium_Albedo.png", albedo)
    save_u8_rgb("T_ZA_Podium_Normal.png", height_to_normal(height, strength=3.0))
    save_gray("T_ZA_Podium_Roughness.png", rough)
    save_gray("T_ZA_Podium_AO.png", ao)


def build_asphalt():
    """Crisp dark architectural asphalt with fine aggregate grain and subtle tire-wear roughness."""
    S = SIZE
    fine = fbm_tile(S, S, (32, 64, 128, 256), seed=707)
    mid = fbm_tile(S, S, (8, 16), seed=808)
    macro = fbm_tile(S, S, (2, 4), seed=909)
    base_rgb = np.array([0.165, 0.168, 0.172], dtype=np.float32)
    albedo = base_rgb[None, None, :] * (0.76 + 0.44 * fine[..., None]) * (0.88 + 0.24 * macro[..., None])
    rough = np.clip(0.76 + (fine - 0.5) * 0.18 + (mid - 0.5) * 0.12, 0.62, 0.92)
    ao = np.clip(0.86 + 0.14 * fine, 0.70, 1.0)

    save_rgb("T_ZA_Asphalt_Albedo.png", albedo)
    save_u8_rgb("T_ZA_Asphalt_Normal.png", height_to_normal(fine * 0.7 + mid * 0.3, strength=4.2))
    save_gray("T_ZA_Asphalt_Roughness.png", rough)
    save_gray("T_ZA_Asphalt_AO.png", ao)


def build_water_normal():
    """Smooth tileable water ripple normal map."""
    S = SIZE
    r1 = fbm_tile(S, S, (4, 8, 16, 32), seed=111)
    r2 = fbm_tile(S, S, (6, 12, 24), seed=222)
    h = 0.6 * r1 + 0.4 * r2
    save_u8_rgb("T_ZA_Water_Normal.png", height_to_normal(h, strength=1.8))


def build_dark_metal():
    """Clean brushed charcoal architectural metal."""
    S = SIZE
    rng = np.random.default_rng(333)
    streak = tile_noise(S, S, 16, seed=334)
    brushed = rng.normal(0.0, 0.02, (S, 1)).astype(np.float32)
    brushed = np.repeat(brushed, S, axis=1)
    base_rgb = np.array([0.14, 0.145, 0.155], dtype=np.float32)
    albedo = np.clip(base_rgb[None, None, :] + brushed[..., None] + (streak[..., None] - 0.5) * 0.03, 0.06, 0.30)
    rough = np.clip(0.36 + (streak - 0.5) * 0.14 + brushed * 1.5, 0.22, 0.55)
    save_rgb("T_ZA_DarkMetal_Albedo.png", albedo)
    save_u8_rgb("T_ZA_DarkMetal_Normal.png", height_to_normal(streak * 0.4 + brushed * 2.0, strength=1.0))
    save_gray("T_ZA_DarkMetal_Roughness.png", rough)


def build_soil():
    """Dark muted soil texture for neutral stone curved planter beds (NO plants)."""
    S = SIZE
    n1 = fbm_tile(S, S, (8, 16, 32, 64, 128), seed=444)
    base_rgb = np.array([0.19, 0.155, 0.125], dtype=np.float32)
    albedo = base_rgb[None, None, :] * (0.72 + 0.52 * n1[..., None])
    rough = np.clip(0.92 + (n1 - 0.5) * 0.08, 0.82, 0.99)
    save_rgb("T_ZA_Soil_Albedo.png", albedo)
    save_u8_rgb("T_ZA_Soil_Normal.png", height_to_normal(n1, strength=3.5))
    save_gray("T_ZA_Soil_Roughness.png", rough)


def main():
    build_plaza_stone()
    build_podium_concrete()
    build_asphalt()
    build_water_normal()
    build_dark_metal()
    build_soil()
    print(f"Generated PBR textures in {OUT_DIR}:")
    for fn in sorted(os.listdir(OUT_DIR)):
        print(" ", fn)


if __name__ == "__main__":
    main()
