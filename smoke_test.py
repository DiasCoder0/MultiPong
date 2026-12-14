"""Headless smoke test – validates all game classes and map/difficulty configs."""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
# Suppress PyOpenGL in headless env by monkey-patching before import
import types

# ── stub out OpenGL so we can import main without a real GL context ────────────
gl_stub = types.ModuleType("OpenGL")
gl_mod  = types.ModuleType("OpenGL.GL")
glu_mod = types.ModuleType("OpenGL.GLU")

for name in [
    "glClearColor","glClear","glColor4f","glBegin","glEnd","glVertex2f",
    "glTexCoord2f","glLineWidth","glViewport","glMatrixMode","glLoadIdentity",
    "glEnable","glDisable","glBlendFunc","glGenTextures","glBindTexture",
    "glTexParameteri","glTexImage2D","glDeleteTextures",
    "GL_COLOR_BUFFER_BIT","GL_PROJECTION","GL_MODELVIEW","GL_BLEND",
    "GL_SRC_ALPHA","GL_ONE_MINUS_SRC_ALPHA","GL_DEPTH_TEST","GL_LIGHTING",
    "GL_TEXTURE_2D","GL_TEXTURE_MIN_FILTER","GL_TEXTURE_MAG_FILTER",
    "GL_LINEAR","GL_RGBA","GL_UNSIGNED_BYTE","GL_QUADS","GL_LINES",
    "GL_TRIANGLE_FAN",
]:
    setattr(gl_mod, name, (lambda *a, **k: None))

setattr(glu_mod, "gluOrtho2D", lambda *a, **k: None)

sys.modules["OpenGL"]     = gl_stub
sys.modules["OpenGL.GL"]  = gl_mod
sys.modules["OpenGL.GLU"] = glu_mod

import pygame
pygame.init()
pygame.mixer.init()
pygame.display.set_mode((100, 100))

# ── Now import the game module ─────────────────────────────────────────────────
import importlib.util
spec = importlib.util.spec_from_file_location("neonpong", "main.py")
mod  = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# ── Tests ──────────────────────────────────────────────────────────────────────
# 1. All 3 maps defined
assert len(mod.MAPS) == 3, "Expected 3 maps"
for m in mod.MAPS:
    for key in ("name","bg","grid","player","ai","ball_colors","divider","bgm_style"):
        assert key in m, f"Map missing key: {key}"
print("  [OK] Maps defined correctly")

# 2. Difficulties
assert set(mod.DIFFICULTIES.keys()) == {"EASY","MEDIUM","HARD"}
for dk, cfg in mod.DIFFICULTIES.items():
    assert cfg["predict"] >= 0
    assert cfg["max_mul"] > 0
    # HARD should be harder than EASY
assert mod.DIFFICULTIES["HARD"]["max_mul"] > mod.DIFFICULTIES["EASY"]["max_mul"]
assert mod.DIFFICULTIES["HARD"]["react"]   > mod.DIFFICULTIES["EASY"]["react"]
assert mod.DIFFICULTIES["HARD"]["noise"]   < mod.DIFFICULTIES["EASY"]["noise"]
print("  [OK] Difficulty scaling verified")

# 3. Ball and Paddle instantiate and change with map
for i, m in enumerate(mod.MAPS):
    b = mod.Ball(m)
    assert b.color in m["ball_colors"]
    b.update([])
    p = mod.Paddle(30,            m, is_ai=False)
    a = mod.Paddle(mod.WIDTH-44,  m, is_ai=True)
    assert p.color == m["player"]
    assert a.color == m["ai"]
    # test set_map
    next_m = mod.MAPS[(i+1) % 3]
    p.set_map(next_m); a.set_map(next_m); b.set_map(next_m)
    assert p.color == next_m["player"]
    assert a.color == next_m["ai"]
print("  [OK] Ball and Paddle themed per map, set_map works")

# 4. Particle system
particles = []
b = mod.Ball(mod.MAPS[0])
b.spawn_particles(particles, 25)
assert len(particles) == 25
for _ in range(60):
    for p in particles: p.update()
    particles = [p for p in particles if p.life > 0]
assert len(particles) < 25, "Particles should decay"
print("  [OK] Particle spawn and decay")

# 5. AI prediction (HARD) vs dumb tracking (EASY)
import math, random
b   = mod.Ball(mod.MAPS[0])
ai  = mod.Paddle(mod.WIDTH - 44, mod.MAPS[0], is_ai=True)
for _ in range(30):
    b.vx = 5; b.vy = 2
    ai.move_ai(b, mod.DIFFICULTIES["HARD"])
    ai.move_ai(b, mod.DIFFICULTIES["EASY"])
    b.x += b.vx; b.y += b.vy
print("  [OK] AI moves without error on all difficulties")

# 6. BGM patterns present for all maps and contexts
bgm = mod.BGM()
for m in mod.MAPS:
    style = m["bgm_style"]
    for context in ("lobby", "game"):
        key = f"{context}_{style}"
        assert key in mod.BGM._PATTERNS, f"Missing BGM pattern: {key}"
        bgm.play(key)
        bgm.update(500)
print("  [OK] BGM patterns exist for all maps (lobby + game)")

print("\nAll smoke tests PASSED.")
pygame.quit()
