import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FPS = 30
DURATION = 18.0
TOTAL_FRAMES = int(DURATION * FPS) # 540 frames

OUTPUT_VIDEO = "docs/second_opinion_deadeye_intro.mp4"
AUDIO_PATH = "/tmp/deadeye_smooth_audio.wav"

# --- 1. Load Fonts & Logos ---
font_sub = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
font_card_head = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 22)
font_mono = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 20)
font_trap_title = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 22)
font_badge = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26)
font_tag = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 16)
font_final_head = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 32)
font_final_sub = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 18)

# Load logos
wmd_logo = Image.open('/tmp/wmd_badge.png').convert('RGBA') if os.path.exists('/tmp/wmd_badge.png') else None
flagsmith_logo = Image.open('/tmp/flagsmith_badge.png').convert('RGBA') if os.path.exists('/tmp/flagsmith_badge.png') else None

wordmark_clean = Image.open('docs/second_opinion_wordmark.png').convert('RGBA')
wordmark_amber = Image.open('docs/second_opinion_wordmark_amber.png').convert('RGBA')

# Precompute floating dust motes
np.random.seed(42)
particles = []
for _ in range(55):
    particles.append({
        'x': np.random.uniform(80, W - 80),
        'y': np.random.uniform(80, H - 80),
        'vx': np.random.uniform(-0.4, 0.4),
        'vy': np.random.uniform(-0.9, -0.3), # gentle float up
        'size': np.random.uniform(2.5, 5.5),
        'alpha': np.random.uniform(0.35, 0.75),
        'phase': np.random.uniform(0, 2 * math.pi)
    })

# Precompute vignette mask
y_coords, x_coords = np.ogrid[:H, :W]
cx, cy = W / 2.0, H / 2.0
dist_from_center = np.sqrt(((x_coords - cx) / (W * 0.58)) ** 2 + ((y_coords - cy) / (H * 0.58)) ** 2)
vignette_mask = np.clip((dist_from_center - 0.42) / 0.78, 0.0, 1.0) ** 1.8

# Blurred background
bg_base = Image.new('RGB', (W, H), (8, 12, 22))
draw_bg = ImageDraw.Draw(bg_base)
for i in range(14):
    draw_bg.rectangle([80 + i*135, 180, 200 + i*135, 780], outline=(18, 28, 48), width=1)
    draw_bg.line([(80 + i*135, 330), (200 + i*135, 330)], fill=(24, 40, 68), width=1)
chart_pts = [(120 + i * 75, 520 + int(60 * math.sin(i * 0.75))) for i in range(24)]
draw_bg.line(chart_pts, fill=(28, 52, 90), width=3)
bg_base = bg_base.filter(ImageFilter.GaussianBlur(18))

print("Assets ready. Starting ffmpeg render pipe for 540 frames...")

cmd = [
    'ffmpeg', '-y',
    '-f', 'rawvideo',
    '-pix_fmt', 'rgb24',
    '-s', f'{W}x{H}',
    '-r', str(FPS),
    '-i', '-',
    '-i', AUDIO_PATH,
    '-c:v', 'libx264',
    '-preset', 'fast',
    '-crf', '18',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-pix_fmt', 'yuv420p',
    '-shortest',
    OUTPUT_VIDEO
]

proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

card_x1, card_y1, card_x2, card_y2 = 240, 240, W - 240, H - 170

traps = [
    ("TRAP 01: Simpson's Paradox", "Mobile conversion dropped -16.2% despite positive aggregate lift", 240), # 8.0s
    ("TRAP 02: Guardrail Breach", "Refund requests surged +81.8% during treatment exposure", 294),           # 9.8s
    ("TRAP 03: Peeking Bias Trap", "20% false alarm risk from continuous daily dashboard looks", 348)        # 11.6s
]

full_status_text = "STATUS: Flagsmith Experiment 'checkout_button' -> WINNING (+13.3% Lift, 99.7% Win)"
full_subhead_text = "DEAD EYE SCAN: UNCOVERING SILENT PRODUCTION TRAPS IN EVENT STREAM..."

for f in range(TOTAL_FRAMES):
    time_sec = f / FPS
    
    is_snap = (f <= 18)        # 0.0s - 0.6s
    is_active = (19 <= f <= 434) # 0.6s - 14.5s
    is_exit = (f >= 435)       # 14.5s - 18.0s
    
    frame = bg_base.copy()
    draw = ImageDraw.Draw(frame)
    
    # 1. Top Bar: WeMakeDevs at side corner
    if wmd_logo:
        w_wmd = int(wmd_logo.width * (48.0 / wmd_logo.height))
        wmd_scaled = wmd_logo.resize((w_wmd, 48), Image.Resampling.LANCZOS)
        frame.paste(wmd_scaled, (70, 42), wmd_scaled)
    draw.text((70, 100), "WE-MAKE-DEVS • TRACK 03", font=font_tag, fill=(100, 116, 139))
    
    # Flagsmith Experiment logo at center top
    if flagsmith_logo:
        w_fs = int(flagsmith_logo.width * (50.0 / flagsmith_logo.height))
        fs_scaled = flagsmith_logo.resize((w_fs, 50), Image.Resampling.LANCZOS)
        frame.paste(fs_scaled, (W//2 - w_fs//2, 40), fs_scaled)
        
    # Main Hero: Second Opinion Wordmark Logo
    # During Dead Eye slow-mo, use the amber version; on exit use clean modern cyan/white version
    wm_to_use = wordmark_clean if is_exit else wordmark_amber
    wm_w = 460
    wm_h = int(wm_to_use.height * (wm_w / wm_to_use.width))
    wm_scaled = wm_to_use.resize((wm_w, wm_h), Image.Resampling.LANCZOS)
    frame.paste(wm_scaled, (W//2 - wm_w//2, 105), wm_scaled)
    
    # 2. Central Panel
    if not is_exit:
        panel_border = (180, 83, 9) if is_active or is_snap else (56, 189, 248)
        draw.rectangle([card_x1, card_y1, card_x2, card_y2], fill=(12, 18, 32), outline=panel_border, width=2)
        draw.rectangle([card_x1, card_y1, card_x2, card_y1 + 38], fill=(20, 30, 48))
        draw.text((card_x1 + 25, card_y1 + 19), "● ● ●  FLAGSMITH EXPERIMENT INTEGRITY GATEWAY", font=font_tag, fill=(148, 163, 184), anchor='lm')
        
        # Typewriter text lines
        type_prog1 = max(0.0, min(1.0, (f - 30) / 45.0))
        chars1 = int(len(full_status_text) * type_prog1)
        if chars1 > 0:
            draw.text((card_x1 + 35, card_y1 + 65), "> " + full_status_text[:chars1], font=font_card_head, fill=(56, 189, 248))
            
        type_prog2 = max(0.0, min(1.0, (f - 90) / 45.0))
        chars2 = int(len(full_subhead_text) * type_prog2)
        if chars2 > 0:
            draw.text((card_x1 + 35, card_y1 + 105), "> " + full_subhead_text[:chars2], font=font_card_head, fill=(251, 191, 36))
            
        # Traps
        for i, (t_title, t_desc, mark_frame) in enumerate(traps):
            ty = card_y1 + 145 + i * 115
            is_marked = (f >= mark_frame)
            
            box_fill = (45, 18, 20) if is_marked else (22, 30, 46)
            box_border = (239, 68, 68) if is_marked else (51, 65, 85)
            head_col = (248, 113, 113) if is_marked else (148, 163, 184)
            
            draw.rectangle([card_x1 + 30, ty, card_x2 - 30, ty + 90], fill=box_fill, outline=box_border, width=2)
            draw.text((card_x1 + 50, ty + 22), t_title, font=font_trap_title, fill=head_col)
            draw.text((card_x1 + 50, ty + 55), t_desc, font=font_mono, fill=(226, 232, 240))
            
            # Red X Mark with scale-down bounce
            if is_marked:
                age = f - mark_frame
                scale = 1.0 + 1.4 * math.exp(-0.45 * age) * math.cos(age * 0.7) if age <= 8 else 1.0
                
                x_cx = card_x2 - 100
                x_cy = ty + 45
                reticle_r = int(28 * scale)
                draw.ellipse([x_cx - reticle_r, x_cy - reticle_r, x_cx + reticle_r, x_cy + reticle_r], outline=(239, 68, 68), width=2)
                arm = int(20 * scale)
                draw.line([(x_cx - arm, x_cy - arm), (x_cx + arm, x_cy + arm)], fill=(239, 68, 68), width=4)
                draw.line([(x_cx + arm, x_cy - arm), (x_cx - arm, x_cy + arm)], fill=(239, 68, 68), width=4)
                
        # Veto Banner
        if f >= 384: # 12.8s
            draw.rectangle([card_x1 + 30, card_y2 - 65, card_x2 - 30, card_y2 - 15], fill=(127, 29, 29), outline=(239, 68, 68), width=2)
            draw.text((W//2, card_y2 - 40), "🚨 CI VERDICT ENFORCED: DON'T SHIP (EXIT CODE 20 VETO)", font=font_badge, fill=(254, 202, 202), anchor='mm')
            
    else:
        # Exit stage: Clean resolution card
        draw.rectangle([card_x1, card_y1 + 40, card_x2, card_y2 - 40], fill=(15, 23, 42), outline=(34, 197, 94), width=2)
        
        # Wordmark inside card
        wm_hero_w = 580
        wm_hero_h = int(wordmark_clean.height * (wm_hero_w / wordmark_clean.width))
        wm_hero = wordmark_clean.resize((wm_hero_w, wm_hero_h), Image.Resampling.LANCZOS)
        frame.paste(wm_hero, (W//2 - wm_hero_w//2, card_y1 + 90), wm_hero)
        
        draw.rectangle([card_x1 + 60, card_y1 + 240, card_x2 - 60, card_y1 + 310], fill=(20, 83, 45), outline=(34, 197, 94), width=2)
        draw.text((W//2, card_y1 + 275), "🟢 CI VERDICT EXECUTED: PRODUCTION PROTECTED (EXIT 0 SHIP)", font=font_final_head, fill=(187, 247, 208), anchor='mm')
        draw.text((W//2, card_y1 + 350), "READ-ONLY TRUST LAYER • WE-MAKE-DEVS × FLAGSMITH HACKATHON", font=font_final_sub, fill=(148, 163, 184), anchor='mm')

    # Convert to NumPy for pixel shaders & filters
    np_frame = np.array(frame, dtype=np.float32)
    
    # 3. Particle System (Embers)
    if is_active or is_snap:
        for p in particles:
            px = int((p['x'] + p['vx'] * f + math.sin(f * 0.04 + p['phase']) * 12) % W)
            py = int((p['y'] + p['vy'] * f) % H)
            rad = int(p['size'])
            y1_p = max(0, py - rad)
            y2_p = min(H, py + rad + 1)
            x1_p = max(0, px - rad)
            x2_p = min(W, px + rad + 1)
            ember_col = np.array([255, 175, 45], dtype=np.float32) * p['alpha']
            np_frame[y1_p:y2_p, x1_p:x2_p] = np.clip(np_frame[y1_p:y2_p, x1_p:x2_p] + ember_col, 0, 255)

    # 4. Color Grading & Vignette (Active State)
    if is_active:
        np_frame[:, :, 0] = np.clip(np_frame[:, :, 0] * 1.25 + 15, 0, 255)
        np_frame[:, :, 1] = np.clip(np_frame[:, :, 1] * 0.95 + 5, 0, 255)
        np_frame[:, :, 2] = np.clip(np_frame[:, :, 2] * 0.42, 0, 255)
        for c in range(3):
            np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - vignette_mask * 0.88)
            
    # 5. Activation Snap (Frames 0 to 18)
    if is_snap:
        decay_snap = math.exp(-0.2 * f)
        dx = int(14.0 * decay_snap * math.sin(f * 3.5))
        dy = int(10.0 * decay_snap * math.cos(f * 2.8))
        np_frame = np.roll(np_frame, (dy, dx), axis=(0, 1))
        
        chroma_offset = int(8.0 * decay_snap)
        if chroma_offset > 0:
            np_frame[:, :, 0] = np.roll(np_frame[:, :, 0], -chroma_offset, axis=1)
            np_frame[:, :, 2] = np.roll(np_frame[:, :, 2], chroma_offset, axis=1)
            
        amber_w = min(1.0, f / 12.0)
        np_frame[:, :, 0] = np_frame[:, :, 0] * (1.0 + 0.25 * amber_w)
        np_frame[:, :, 2] = np_frame[:, :, 2] * (1.0 - 0.58 * amber_w)
        for c in range(3):
            np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - vignette_mask * (0.88 * amber_w))
            
    # 6. Execution Flash (Frames 435+)
    if is_exit:
        flash_age = f - 435
        if flash_age <= 6:
            flash_intensity = math.exp(-0.3 * flash_age)
            flash_col = np.array([255, 240, 215], dtype=np.float32)
            for c in range(3):
                np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - flash_intensity * 0.85) + flash_col[c] * (flash_intensity * 0.85)

    final_frame = np.clip(np_frame, 0, 255).astype(np.uint8)
    proc.stdin.write(final_frame.tobytes())
    
    if f % 60 == 0:
        print(f"Rendered {f}/{TOTAL_FRAMES} frames ({time_sec:.1f}s)...")

proc.stdin.close()
proc.wait()

print(f"Video rendering complete! Return code: {proc.returncode}")
