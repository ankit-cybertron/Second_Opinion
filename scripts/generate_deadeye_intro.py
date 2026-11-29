import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FPS = 30
DURATION = 11.5
TOTAL_FRAMES = int(DURATION * FPS) # 345 frames

OUTPUT_VIDEO = "docs/second_opinion_deadeye_intro.mp4"
AUDIO_PATH = "/tmp/deadeye_audio.wav"

# --- 1. Load Resources ---
font_title = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 54)
font_sub = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20)
font_card_head = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 22)
font_mono = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 20)
font_trap_title = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 22)
font_badge = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 24)
font_x = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 58)
font_tag = ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 16)

# Load logos if available
wmd_logo = None
if os.path.exists('/tmp/wmd_badge.png'):
    wmd_logo = Image.open('/tmp/wmd_badge.png').convert('RGBA')

flagsmith_logo = None
if os.path.exists('/tmp/flagsmith_badge.png'):
    flagsmith_logo = Image.open('/tmp/flagsmith_badge.png').convert('RGBA')

# Precompute 50 floating dust motes / embers
np.random.seed(42)
particles = []
for _ in range(50):
    particles.append({
        'x': np.random.uniform(100, W - 100),
        'y': np.random.uniform(100, H - 100),
        'vx': np.random.uniform(-0.6, 0.6),
        'vy': np.random.uniform(-1.2, -0.4), # float upwards
        'size': np.random.uniform(2.5, 6.0),
        'alpha': np.random.uniform(0.3, 0.8),
        'freq': np.random.uniform(1.0, 3.0),
        'phase': np.random.uniform(0, 2 * math.pi)
    })

# Precompute heavy vignette mask
y_coords, x_coords = np.ogrid[:H, :W]
cx, cy = W / 2.0, H / 2.0
dist_from_center = np.sqrt(((x_coords - cx) / (W * 0.55)) ** 2 + ((y_coords - cy) / (H * 0.55)) ** 2)
# Vignette strength: 0 at center, rises steeply to 1 at corners
vignette_mask = np.clip((dist_from_center - 0.45) / 0.75, 0.0, 1.0)
vignette_mask = vignette_mask ** 1.8 # smooth S-curve

# Precompute blurred background dashboard elements
bg_base = Image.new('RGB', (W, H), (8, 12, 22))
draw_bg = ImageDraw.Draw(bg_base)
# Draw faint blurred code / charts in background
for i in range(12):
    draw_bg.rectangle([100 + i*140, 200, 220 + i*140, 750], outline=(20, 32, 54), width=1)
    draw_bg.line([(100 + i*140, 350), (220 + i*140, 350)], fill=(30, 48, 80), width=1)
# Add some blurred chart curves
chart_pts = [(150 + i * 80, 500 + int(70 * math.sin(i * 0.8))) for i in range(20)]
draw_bg.line(chart_pts, fill=(35, 65, 110), width=3)
bg_base = bg_base.filter(ImageFilter.GaussianBlur(18))

print("Assets and precomputations ready. Starting frame render pipe...")

# Start ffmpeg child process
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
    '-crf', '19',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-pix_fmt', 'yuv420p',
    '-shortest',
    OUTPUT_VIDEO
]

proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

# Card coordinates
card_x1, card_y1, card_x2, card_y2 = 250, 250, W - 250, H - 180

traps = [
    ("TRAP 01: Simpson's Paradox", "Mobile conversion dropped -16.2% despite positive overall lift", 78),
    ("TRAP 02: Guardrail Breach", "Refund requests spiked +81.8% during treatment period", 117),
    ("TRAP 03: Peeking Bias Trap", "20% false alarm probability from continuous daily looks", 156)
]

# Typewriter text definitions
full_status_text = "STATUS: Flagsmith Experiment 'checkout_button' -> WINNING (+13.3% Lift, 99.7% Win)"
full_subhead_text = "DEAD EYE TARGETING: SCANNING EVENT STREAM FOR SILENT PRODUCTION TRAPS..."

for f in range(TOTAL_FRAMES):
    time_sec = f / FPS
    
    # --- Determine State ---
    # Stage 1: Activation Snap (Frames 0 to 15)
    # Stage 2: Active Dead Eye (Frames 16 to 285)
    # Stage 3: Exit Flash & Snap Back (Frames 286 to 345)
    is_snap = (f <= 15)
    is_active = (16 <= f <= 285)
    is_exit = (f > 285)
    
    # 1. Base frame copy
    frame = bg_base.copy()
    draw = ImageDraw.Draw(frame)
    
    # 2. Logos & Top Bar
    # WeMakeDevs logo at top-left corner
    if wmd_logo:
        # Scale to clean height ~50px
        w_wmd = int(wmd_logo.width * (50.0 / wmd_logo.height))
        wmd_scaled = wmd_logo.resize((w_wmd, 50), Image.Resampling.LANCZOS)
        frame.paste(wmd_scaled, (70, 45), wmd_scaled)
    draw.text((70, 105), "TOGGLE WARS • TRACK 03", font=font_tag, fill=(100, 116, 139))
    
    # Flagsmith logo at top center above Second Opinion
    if flagsmith_logo:
        w_fs = int(flagsmith_logo.width * (55.0 / flagsmith_logo.height))
        fs_scaled = flagsmith_logo.resize((w_fs, 55), Image.Resampling.LANCZOS)
        frame.paste(fs_scaled, (W//2 - w_fs//2, 45), fs_scaled)
        
    # Main Hero Title
    title_col = (245, 158, 11) if is_active or is_snap else (56, 189, 248)
    sub_col = (217, 119, 6) if is_active or is_snap else (148, 163, 184)
    draw.text((W//2, 135), "🛡️ SECOND OPINION", font=font_title, fill=title_col, anchor='mm')
    draw.text((W//2, 185), "A READ-ONLY TRUST LAYER & CI DEPLOY GATE FOR FLAGSMITH", font=font_sub, fill=sub_col, anchor='mm')
    
    # 3. Central Card Glass Panel
    panel_border = (180, 83, 9) if is_active or is_snap else (56, 189, 248)
    draw.rectangle([card_x1, card_y1, card_x2, card_y2], fill=(12, 18, 32), outline=panel_border, width=2)
    # Header bar inside panel
    draw.rectangle([card_x1, card_y1, card_x2, card_y1 + 40], fill=(20, 30, 48))
    draw.text((card_x1 + 25, card_y1 + 20), "● ● ●  FLAGSMITH EXPERIMENTATION INTEGRITY CHECK", font=font_tag, fill=(148, 163, 184), anchor='lm')
    
    # 4. Typewriter text for status
    type_prog1 = max(0.0, min(1.0, (f - 18) / 30.0))
    chars_to_show1 = int(len(full_status_text) * type_prog1)
    if chars_to_show1 > 0:
        draw.text((card_x1 + 35, card_y1 + 65), "> " + full_status_text[:chars_to_show1], font=font_card_head, fill=(56, 189, 248))
        
    type_prog2 = max(0.0, min(1.0, (f - 40) / 25.0))
    chars_to_show2 = int(len(full_subhead_text) * type_prog2)
    if chars_to_show2 > 0:
        draw.text((card_x1 + 35, card_y1 + 105), "> " + full_subhead_text[:chars_to_show2], font=font_card_head, fill=(251, 191, 36))
        
    # 5. Trap Cards & Red "X" Targets
    for i, (t_title, t_desc, mark_frame) in enumerate(traps):
        ty = card_y1 + 145 + i * 115
        is_marked = (f >= mark_frame)
        
        # Box background & outline
        if is_marked:
            box_fill = (45, 18, 20)
            box_border = (239, 68, 68)
            head_col = (248, 113, 113)
        else:
            box_fill = (22, 30, 46)
            box_border = (51, 65, 85)
            head_col = (148, 163, 184)
            
        draw.rectangle([card_x1 + 30, ty, card_x2 - 30, ty + 90], fill=box_fill, outline=box_border, width=2)
        draw.text((card_x1 + 50, ty + 22), t_title, font=font_trap_title, fill=head_col)
        draw.text((card_x1 + 50, ty + 55), t_desc, font=font_mono, fill=(226, 232, 240))
        
        # Red X Mark with scale-down bounce on trigger
        if is_marked:
            age = f - mark_frame
            # Bounce scale: starts at 2.4, drops to 1.0 with overshoot
            if age <= 6:
                scale = 1.0 + 1.4 * math.exp(-0.6 * age) * math.cos(age * 0.8)
            else:
                scale = 1.0
                
            x_cx = card_x2 - 100
            x_cy = ty + 45
            
            # Target Reticle Ring
            reticle_r = int(28 * scale)
            draw.ellipse([x_cx - reticle_r, x_cy - reticle_r, x_cx + reticle_r, x_cy + reticle_r], outline=(239, 68, 68), width=2)
            
            # Draw bold ✕
            arm = int(20 * scale)
            draw.line([(x_cx - arm, x_cy - arm), (x_cx + arm, x_cy + arm)], fill=(239, 68, 68), width=4)
            draw.line([(x_cx + arm, x_cy - arm), (x_cx - arm, x_cy + arm)], fill=(239, 68, 68), width=4)

    # 6. Bottom Verdict Banner
    if f >= 180:
        if not is_exit:
            draw.rectangle([card_x1 + 30, card_y2 - 65, card_x2 - 30, card_y2 - 15], fill=(127, 29, 29), outline=(239, 68, 68), width=2)
            draw.text((W//2, card_y2 - 40), "🚨 CI VERDICT ENFORCED: DON'T SHIP (EXIT CODE 20 VETO)", font=font_badge, fill=(254, 202, 202), anchor='mm')
        else:
            # Snapped to clean safe winner state
            draw.rectangle([card_x1 + 30, card_y2 - 65, card_x2 - 30, card_y2 - 15], fill=(20, 83, 45), outline=(34, 197, 94), width=2)
            draw.text((W//2, card_y2 - 40), "🟢 SECOND OPINION VERDICT: SHIP WINNER SAFELY (EXIT 0)", font=font_badge, fill=(187, 247, 208), anchor='mm')

    # Convert to NumPy for pixel shaders & effects
    np_frame = np.array(frame, dtype=np.float32)
    
    # 7. Particle System (Floating Dust & Glowing Embers)
    if is_active or is_snap:
        for p in particles:
            # Update position
            px = int((p['x'] + p['vx'] * f + math.sin(f * 0.05 + p['phase']) * 15) % W)
            py = int((p['y'] + p['vy'] * f) % H)
            rad = int(p['size'])
            # Render ember
            y1_p = max(0, py - rad)
            y2_p = min(H, py + rad + 1)
            x1_p = max(0, px - rad)
            x2_p = min(W, px + rad + 1)
            # Add warm glow
            ember_color = np.array([255, 175, 45], dtype=np.float32) * p['alpha']
            np_frame[y1_p:y2_p, x1_p:x2_p] = np.clip(np_frame[y1_p:y2_p, x1_p:x2_p] + ember_color, 0, 255)

    # 8. Dead Eye Color Grade & Vignette (Active State)
    if is_active:
        # Amber-sepia & burnt-orange tint:
        # Boost Red, preserve warm Green, suppress cool Blue
        np_frame[:, :, 0] = np.clip(np_frame[:, :, 0] * 1.25 + 15, 0, 255)
        np_frame[:, :, 1] = np.clip(np_frame[:, :, 1] * 0.95 + 5, 0, 255)
        np_frame[:, :, 2] = np.clip(np_frame[:, :, 2] * 0.42, 0, 255)
        
        # Heavy Vignette
        for c in range(3):
            np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - vignette_mask * 0.88)
            
    # 9. Stage 1: Activation Snap (FOV Punch-In, Shake, Chromatic Aberration)
    if is_snap:
        # Shake offset
        decay_snap = math.exp(-0.25 * f)
        dx = int(14.0 * decay_snap * math.sin(f * 3.5))
        dy = int(10.0 * decay_snap * math.cos(f * 2.8))
        np_frame = np.roll(np_frame, (dy, dx), axis=(0, 1))
        
        # Chromatic Aberration (R shifted -8px, B shifted +8px)
        chroma_offset = int(8.0 * decay_snap)
        if chroma_offset > 0:
            np_frame[:, :, 0] = np.roll(np_frame[:, :, 0], -chroma_offset, axis=1) # R left
            np_frame[:, :, 2] = np.roll(np_frame[:, :, 2], chroma_offset, axis=1)  # B right
            
        # Amber fade-in
        amber_weight = min(1.0, f / 10.0)
        np_frame[:, :, 0] = np_frame[:, :, 0] * (1.0 + 0.25 * amber_weight)
        np_frame[:, :, 2] = np_frame[:, :, 2] * (1.0 - 0.58 * amber_weight)
        
        # Vignette fade-in
        for c in range(3):
            np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - vignette_mask * (0.88 * amber_weight))
            
    # 10. Stage 3: Execution Flash (White-Orange Flash & Speed Ramp Back)
    if is_exit:
        flash_age = f - 285
        if flash_age <= 5:
            # Intense white-orange overexposure flash
            flash_intensity = math.exp(-0.35 * flash_age)
            flash_color = np.array([255, 240, 215], dtype=np.float32)
            for c in range(3):
                np_frame[:, :, c] = np_frame[:, :, c] * (1.0 - flash_intensity * 0.85) + flash_color[c] * (flash_intensity * 0.85)
        else:
            # Clean cool return
            pass

    # Ensure valid uint8
    final_frame = np.clip(np_frame, 0, 255).astype(np.uint8)
    
    # Write raw bytes to ffmpeg stdin pipe
    proc.stdin.write(final_frame.tobytes())
    
    if f % 30 == 0:
        print(f"Rendered {f}/{TOTAL_FRAMES} frames ({time_sec:.1f}s)...")

proc.stdin.close()
proc.wait()

print(f"Video rendering complete! Return code: {proc.returncode}")
