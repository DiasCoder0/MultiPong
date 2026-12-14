"""
╔══════════════════════════════════════════════════╗
║          N E O N   P O N G   D E L U X E         ║
║   pygame + PyOpenGL  –  Enhanced Edition         ║
╚══════════════════════════════════════════════════╝

Controls
  W / S        – move your paddle
  LEFT / RIGHT – cycle map selection (menu)
  1 / 2 / 3    – select difficulty (menu)
  ENTER        – confirm / start
  ESC          – back to menu / quit
"""

import sys, math, random, struct, ctypes
import pygame
from pygame.locals import *

# ── PyOpenGL ──────────────────────────────────────────────────────────────────
from OpenGL.GL   import *
from OpenGL.GLU  import *

# ═════════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ═════════════════════════════════════════════════════════════════════════════
WIDTH, HEIGHT   = 1000, 650
FPS             = 60
PADDLE_W        = 14
PADDLE_H        = 90
BALL_RADIUS     = 10
WINNING_SCORE   = 7

# ═════════════════════════════════════════════════════════════════════════════
#  MAP DEFINITIONS
#  Each map carries: bg color, grid color, accent, player-color, ai-color,
#  ball-colors, divider-color, bgm-style, particle-palette, name
# ═════════════════════════════════════════════════════════════════════════════
MAPS = [
    {   # ── 0: NEON CITY (default) ────────────────────────────────────────
        "name"        : "NEON CITY",
        "bg"          : (0.031, 0.031, 0.078, 1.0),
        "grid"        : (0.12,  0.12,  0.24,  0.6),
        "player"      : (0.0,   1.0,   1.0),          # cyan
        "ai"          : (1.0,   0.0,   1.0),          # magenta
        "ball_colors" : [
            (1.0,  1.0,  0.0),  (0.22, 1.0,  0.08),
            (1.0,  0.55, 0.0),  (1.0,  0.08, 0.58),
            (0.0,  0.47, 1.0),  (0.63, 0.13, 0.94),
            (0.0,  1.0,  1.0),  (1.0,  0.0,  1.0),
        ],
        "divider"     : (0.24,  0.24,  0.39),
        "bgm_style"   : "synth",
    },
    {   # ── 1: LAVA CAVE ──────────────────────────────────────────────────
        "name"        : "LAVA CAVE",
        "bg"          : (0.08, 0.02, 0.02, 1.0),
        "grid"        : (0.35, 0.10, 0.02, 0.5),
        "player"      : (1.0,  0.35, 0.0),            # orange
        "ai"          : (0.9,  0.9,  0.1),            # yellow
        "ball_colors" : [
            (1.0,  0.2,  0.0),  (1.0,  0.5,  0.0),
            (1.0,  0.9,  0.0),  (0.8,  0.1,  0.0),
            (1.0,  0.3,  0.3),  (0.9,  0.6,  0.1),
            (1.0,  0.1,  0.1),  (0.7,  0.0,  0.0),
        ],
        "divider"     : (0.5,  0.15, 0.0),
        "bgm_style"   : "heavy",
    },
    {   # ── 2: ARCTIC VOID ────────────────────────────────────────────────
        "name"        : "ARCTIC VOID",
        "bg"          : (0.03, 0.05, 0.12, 1.0),
        "grid"        : (0.2,  0.4,  0.6,  0.4),
        "player"      : (0.4,  0.9,  1.0),            # ice blue
        "ai"          : (0.6,  0.6,  1.0),            # lavender
        "ball_colors" : [
            (0.6,  0.9,  1.0),  (0.4,  0.6,  1.0),
            (0.8,  0.8,  1.0),  (0.2,  0.8,  0.9),
            (1.0,  1.0,  1.0),  (0.5,  0.7,  0.9),
            (0.3,  0.5,  1.0),  (0.7,  0.9,  1.0),
        ],
        "divider"     : (0.3,  0.6,  0.8),
        "bgm_style"   : "ambient",
    },
]

# ═════════════════════════════════════════════════════════════════════════════
#  DIFFICULTY SETTINGS
#  ball_speed  – kecepatan awal bola (makin tinggi level makin cepat)
#  ball_max    – batas maksimum kecepatan bola saat rally
#  react/max_mul/predict/noise – parameter AI (diabaikan di mode 2P)
# ═════════════════════════════════════════════════════════════════════════════
DIFFICULTIES = {
    "EASY"  : {"ball_speed": 5.0,  "ball_max": 10.0, "react": 0.45, "max_mul": 0.80, "predict": 0.00, "noise": 22},
    "MEDIUM": {"ball_speed": 6.5,  "ball_max": 13.0, "react": 0.75, "max_mul": 1.10, "predict": 0.30, "noise": 10},
    "HARD"  : {"ball_speed": 9.0,  "ball_max": 16.0, "react": 1.00, "max_mul": 1.55, "predict": 0.80, "noise":  2},
}

# ═════════════════════════════════════════════════════════════════════════════
#  AUDIO  –  all sounds synthesised, no external files
# ═════════════════════════════════════════════════════════════════════════════
SAMPLE_RATE = 44100

def _pcm(freq, dur_ms, vol=0.35, wave="sine", decay=0.0):
    n = int(SAMPLE_RATE * dur_ms / 1000)
    buf = bytearray(n * 2)
    for i in range(n):
        t  = i / SAMPLE_RATE
        env = (1 - decay * t) if decay else 1.0
        env = max(0.0, env)
        if wave == "sine":
            v = math.sin(2 * math.pi * freq * t)
        elif wave == "square":
            v = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        elif wave == "saw":
            v = 2 * ((freq * t) % 1) - 1
        else:
            v = math.sin(2 * math.pi * freq * t)
        raw = int(32767 * vol * env * v)
        raw = max(-32768, min(32767, raw))
        struct.pack_into("<h", buf, i * 2, raw)
    return pygame.mixer.Sound(buffer=bytes(buf))

def _build_sfx():
    return {
        "hit"  : _pcm(440, 55,  0.30, "sine"),
        "wall" : _pcm(290, 45,  0.18, "sine"),
        "score": _pcm(200, 380, 0.45, "sine", decay=2.5),
    }

# ── BGM ───────────────────────────────────────────────────────────────────────
class BGM:
    """Tiny procedural BGM engine – plays looping chord + bass patterns."""

    _NOTES = {
        "C3":130.81,"D3":146.83,"E3":164.81,"F3":174.61,
        "G3":196.00,"A3":220.00,"B3":246.94,
        "C4":261.63,"D4":293.66,"E4":329.63,"F4":349.23,
        "G4":392.00,"A4":440.00,"B4":493.88,
        "C5":523.25,"D5":587.33,"E5":659.25,"G5":783.99,
    }

    _PATTERNS = {
        # (note_name, vol, wave, dur_ms, decay)
        "lobby_synth": [
            ("C4",0.12,"sine",400,3.0),("E4",0.10,"sine",400,3.0),
            ("G4",0.10,"sine",400,3.0),("C5",0.08,"sine",600,3.0),
            ("G4",0.10,"sine",400,3.0),("E4",0.10,"sine",400,3.0),
        ],
        "lobby_heavy": [
            ("C3",0.14,"square",350,2.0),("G3",0.12,"square",350,2.0),
            ("A3",0.12,"square",350,2.0),("F3",0.12,"square",350,2.0),
            ("G3",0.13,"square",700,2.0),
        ],
        "lobby_ambient": [
            ("C4",0.08,"sine",700,1.5),("G4",0.07,"sine",700,1.5),
            ("E4",0.07,"sine",700,1.5),("D4",0.07,"sine",900,1.5),
            ("G3",0.08,"sine",700,1.5),("B3",0.07,"sine",700,1.5),
        ],
        "game_synth": [
            ("C4",0.09,"sine",300,4.0),("G3",0.08,"sine",300,4.0),
            ("A3",0.09,"sine",300,4.0),("F3",0.08,"sine",300,4.0),
            ("G3",0.09,"sine",600,4.0),
        ],
        "game_heavy": [
            ("C3",0.12,"square",280,3.0),("F3",0.11,"square",280,3.0),
            ("G3",0.11,"square",280,3.0),("A3",0.11,"square",560,3.0),
        ],
        "game_ambient": [
            ("C4",0.06,"sine",600,2.0),("E4",0.06,"sine",600,2.0),
            ("G4",0.06,"sine",600,2.0),("B3",0.06,"sine",800,2.0),
            ("D4",0.06,"sine",600,2.0),
        ],
    }

    def __init__(self):
        self._sounds  = {}
        self._timer   = 0
        self._idx     = 0
        self._pattern = []
        self._channel = pygame.mixer.Channel(0)
        self._muted   = False

    def _get(self, note, vol, wave, dur, decay):
        key = (note, vol, wave, dur, decay)
        if key not in self._sounds:
            self._sounds[key] = _pcm(self._NOTES[note], dur, vol, wave, decay)
        return self._sounds[key]

    def play(self, pattern_key: str):
        self._pattern = self._PATTERNS.get(pattern_key, [])
        self._idx     = 0
        self._timer   = 0

    def update(self, dt_ms: int):
        if self._muted or not self._pattern:
            return
        self._timer -= dt_ms
        if self._timer <= 0:
            entry = self._pattern[self._idx % len(self._pattern)]
            note, vol, wave, dur, decay = entry
            snd = self._get(note, vol, wave, dur, decay)
            self._channel.play(snd)
            self._timer = dur
            self._idx  += 1

    def stop(self):
        self._channel.stop()
        self._pattern = []

    def toggle_mute(self):
        self._muted = not self._muted
        if self._muted:
            self._channel.stop()


# ═════════════════════════════════════════════════════════════════════════════
#  OPENGL HELPERS
# ═════════════════════════════════════════════════════════════════════════════
def gl_setup():
    glViewport(0, 0, WIDTH, HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIDTH, HEIGHT, 0)   # y=0 at top
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)


def gl_clear(r, g, b, a=1.0):
    glClearColor(r, g, b, a)
    glClear(GL_COLOR_BUFFER_BIT)


def gl_rect(x, y, w, h, r, g, b, a=1.0):
    glColor4f(r, g, b, a)
    glBegin(GL_QUADS)
    glVertex2f(x,     y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x,     y + h)
    glEnd()


def gl_rect_gradient_v(x, y, w, h, top_col, bot_col):
    """Vertical gradient quad."""
    glBegin(GL_QUADS)
    glColor4f(*top_col); glVertex2f(x, y);         glVertex2f(x + w, y)
    glColor4f(*bot_col); glVertex2f(x + w, y + h); glVertex2f(x,     y + h)
    glEnd()


def gl_circle(cx, cy, r, r_col, g_col, b_col, a=1.0, segments=32):
    glColor4f(r_col, g_col, b_col, a)
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(cx, cy)
    for i in range(segments + 1):
        ang = 2 * math.pi * i / segments
        glVertex2f(cx + math.cos(ang) * r, cy + math.sin(ang) * r)
    glEnd()


def gl_line(x1, y1, x2, y2, r, g, b, a=1.0, width=1.0):
    glLineWidth(width)
    glColor4f(r, g, b, a)
    glBegin(GL_LINES)
    glVertex2f(x1, y1)
    glVertex2f(x2, y2)
    glEnd()


# ── pygame surface → OpenGL texture (for text) ────────────────────────────────
_tex_cache: dict[int, int] = {}

def surf_to_tex(surf: pygame.Surface) -> int:
    key = id(surf)
    if key in _tex_cache:
        return _tex_cache[key]
    data   = pygame.image.tostring(surf, "RGBA", True)
    w, h   = surf.get_size()
    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)
    _tex_cache[key] = tex_id
    return tex_id


def draw_text_gl(font: pygame.font.Font, text: str, color,
                 cx: float, cy: float,
                 glow: bool = False, glow_color=None):
    """Render pygame text via a temporary texture, centered at (cx,cy)."""
    if glow and glow_color:
        gc = (*glow_color, 180)
        for dx, dy in [(-2,0),(2,0),(0,-2),(0,2),(-2,-2),(2,-2),(-2,2),(2,2)]:
            _blit_text_once(font, text, gc, cx + dx, cy + dy)
    _blit_text_once(font, text, color, cx, cy)


def _blit_text_once(font, text, color, cx, cy):
    surf   = font.render(text, True, color)
    data   = pygame.image.tostring(surf, "RGBA", True)
    w, h   = surf.get_size()
    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)

    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glColor4f(1, 1, 1, 1)

    x = cx - w / 2
    # OpenGL y is flipped: gluOrtho2D y=0 at top → y increases downward
    # tostring(..., True) flips vertically, so texture origin is at bottom-left
    # We place the quad normally and let the flip handle it.
    y = cy - h / 2
    glBegin(GL_QUADS)
    glTexCoord2f(0, 1); glVertex2f(x,     y)
    glTexCoord2f(1, 1); glVertex2f(x + w, y)
    glTexCoord2f(1, 0); glVertex2f(x + w, y + h)
    glTexCoord2f(0, 0); glVertex2f(x,     y + h)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glDeleteTextures([tex_id])


# ═════════════════════════════════════════════════════════════════════════════
#  PARTICLE
# ═════════════════════════════════════════════════════════════════════════════
class Particle:
    MAX_LIFE = 50

    def __init__(self, x, y, color):
        a      = random.uniform(0, 2 * math.pi)
        spd    = random.uniform(1.5, 7)
        self.x = x; self.y = y
        self.vx = math.cos(a) * spd
        self.vy = math.sin(a) * spd
        self.color = color
        self.life  = random.randint(20, self.MAX_LIFE)
        self.size  = random.uniform(1.5, 4.5)

    def update(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vy += 0.18
        self.life -= 1

    def draw(self):
        a = max(0.0, self.life / self.MAX_LIFE)
        r, g, b = self.color
        gl_circle(self.x, self.y, self.size * a + 0.5, r, g, b, a * 0.9)


# ═════════════════════════════════════════════════════════════════════════════
#  TRAIL DOT
# ═════════════════════════════════════════════════════════════════════════════
class TrailDot:
    MAX_LIFE = 20

    def __init__(self, x, y, color, size):
        self.x = x; self.y = y
        self.color = color
        self.size  = size
        self.life  = self.MAX_LIFE

    def update(self):  self.life -= 1

    def draw(self):
        a = max(0.0, self.life / self.MAX_LIFE) * 0.7
        r, g, b = self.color
        gl_circle(self.x, self.y, self.size * (self.life / self.MAX_LIFE), r, g, b, a)


# ═════════════════════════════════════════════════════════════════════════════
#  BALL
# ═════════════════════════════════════════════════════════════════════════════
class Ball:
    BASE_SPEED = 6.5

    def __init__(self, map_def: dict):
        self._colors    = map_def["ball_colors"]
        self._base_spd  = self.BASE_SPEED   # diupdate dari difficulty sebelum reset
        self._ball_max  = 13.0
        self.reset()

    def set_difficulty(self, diff_cfg: dict):
        self._base_spd = diff_cfg["ball_speed"]
        self._ball_max = diff_cfg["ball_max"]

    def reset(self):
        self.x = WIDTH  // 2
        self.y = HEIGHT // 2
        self.speed = self._base_spd
        ang  = random.choice([-1, 1]) * random.uniform(math.pi * 0.15, math.pi * 0.35)
        dirn = random.choice([0, math.pi])
        self.vx = math.cos(dirn + ang) * self.speed
        self.vy = math.sin(dirn + ang) * self.speed
        self._cidx = random.randint(0, len(self._colors) - 1)
        self.color = self._colors[self._cidx]
        self.trail: list[TrailDot] = []

    def set_map(self, map_def: dict):
        self._colors = map_def["ball_colors"]
        self._cidx = self._cidx % len(self._colors)
        self.color = self._colors[self._cidx]

    def cycle_color(self):
        self._cidx = (self._cidx + 1) % len(self._colors)
        self.color = self._colors[self._cidx]

    def rect(self):
        return pygame.Rect(
            int(self.x) - BALL_RADIUS, int(self.y) - BALL_RADIUS,
            BALL_RADIUS * 2, BALL_RADIUS * 2)

    def spawn_particles(self, particles, n):
        for _ in range(n):
            particles.append(Particle(self.x, self.y, self.color))

    def update(self, particles):
        self.trail.append(TrailDot(self.x, self.y, self.color, BALL_RADIUS - 2))
        for d in self.trail: d.update()
        self.trail = [d for d in self.trail if d.life > 0]

        self.x += self.vx
        self.y += self.vy

        if self.y - BALL_RADIUS <= 0:
            self.y  = BALL_RADIUS; self.vy = abs(self.vy)
            SFX["wall"].play()
            self.spawn_particles(particles, 8)
        elif self.y + BALL_RADIUS >= HEIGHT:
            self.y  = HEIGHT - BALL_RADIUS; self.vy = -abs(self.vy)
            SFX["wall"].play()
            self.spawn_particles(particles, 8)

    def draw(self):
        for d in self.trail: d.draw()
        r, g, b = self.color
        # outer glow
        gl_circle(self.x, self.y, BALL_RADIUS + 12, r, g, b, 0.12)
        gl_circle(self.x, self.y, BALL_RADIUS + 6,  r, g, b, 0.30)
        gl_circle(self.x, self.y, BALL_RADIUS + 2,  r, g, b, 0.70)
        # core
        gl_circle(self.x, self.y, BALL_RADIUS, r, g, b, 1.0)
        # specular dot
        gl_circle(self.x - BALL_RADIUS * 0.3, self.y - BALL_RADIUS * 0.3,
                  BALL_RADIUS * 0.35, 1, 1, 1, 0.55)


# ═════════════════════════════════════════════════════════════════════════════
#  PADDLE
# ═════════════════════════════════════════════════════════════════════════════
class Paddle:
    SPEED = 7.5

    def __init__(self, x: int, map_def: dict, is_ai=False):
        self.x     = x
        self.y     = HEIGHT // 2 - PADDLE_H // 2
        self.w     = PADDLE_W
        self.h     = PADDLE_H
        self.is_ai = is_ai
        self.vy    = 0.0
        self.score = 0
        self.flash = 0
        self._set_colors(map_def)

    def _set_colors(self, map_def):
        if self.is_ai:
            self.color = map_def["ai"]
        else:
            self.color = map_def["player"]

    def set_map(self, map_def: dict):
        self._set_colors(map_def)

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)

    # ── human ───────────────────────────────────────────────────────────────
    def move_human(self, keys, up_key, down_key):
        if keys[up_key]:
            self.vy = -self.SPEED
        elif keys[down_key]:
            self.vy = self.SPEED
        else:
            self.vy *= 0.70
        self._clamp()

    # ── AI  ─────────────────────────────────────────────────────────────────
    def move_ai(self, ball: Ball, diff_cfg: dict):
        center = self.y + self.h / 2
        noise  = random.uniform(-diff_cfg["noise"], diff_cfg["noise"])

        # prediction: estimate where ball will be when it reaches paddle x
        if diff_cfg["predict"] > 0 and ball.vx != 0:
            steps = abs((self.x - ball.x) / (ball.vx + 1e-9))
            pred_y = ball.y + ball.vy * steps * diff_cfg["predict"]
            # bounce off walls
            pred_y = pred_y % (HEIGHT * 2)
            if pred_y > HEIGHT: pred_y = HEIGHT * 2 - pred_y
            target = pred_y + noise
        else:
            target = ball.y + noise

        diff  = target - center
        speed = self.SPEED * diff_cfg["max_mul"]
        self.vy = max(-speed, min(speed, diff * 0.14 * diff_cfg["react"] * 10))
        self._clamp()

    def _clamp(self):
        self.y = max(0, min(HEIGHT - self.h, int(self.y + self.vy)))

    # ── draw ────────────────────────────────────────────────────────────────
    def draw(self):
        r, g, b = self.color
        x, y, w, h = self.x, self.y, self.w, self.h

        # glow aura
        gl_rect(x - 10, y - 10, w + 20, h + 20, r, g, b, 0.06)
        gl_rect(x - 5,  y - 5,  w + 10, h + 10, r, g, b, 0.14)

        # body gradient (bright center, darker edges)
        top_c  = (min(1, r * 0.5), min(1, g * 0.5), min(1, b * 0.5), 1.0)
        mid_c  = (r, g, b, 1.0)
        bot_c  = (min(1, r * 0.5), min(1, g * 0.5), min(1, b * 0.5), 1.0)
        gl_rect_gradient_v(x, y,         w, h // 2, top_c, mid_c)
        gl_rect_gradient_v(x, y + h // 2, w, h // 2, mid_c, bot_c)

        # rim highlight
        gl_rect(x, y,         w, 2, 1, 1, 1, 0.6)
        gl_rect(x, y + h - 2, w, 2, 1, 1, 1, 0.6)

    def scored(self):
        self.score += 1
        self.flash  = 70


# ═════════════════════════════════════════════════════════════════════════════
#  BACKGROUND RENDERERS  (one per map style)
# ═════════════════════════════════════════════════════════════════════════════
def draw_bg_neon(map_def, tick):
    r,g,b,a = map_def["bg"]
    gl_clear(r, g, b)
    gr, gg, gb, ga = map_def["grid"]
    offset = (tick // 2) % 40
    for x in range(-40, WIDTH + 40, 40):
        gl_line(x + offset, 0, x + offset, HEIGHT, gr, gg, gb, ga * 0.5, 1.0)
    for y in range(0, HEIGHT, 40):
        gl_line(0, y, WIDTH, y, gr, gg, gb, ga * 0.5, 1.0)
    _draw_divider(map_def, tick)


def draw_bg_lava(map_def, tick):
    r,g,b,a = map_def["bg"]
    gl_clear(r, g, b)
    # animated lava glow at bottom
    pulse = 0.5 + 0.5 * math.sin(tick * 0.04)
    gl_rect(0, HEIGHT - 60, WIDTH, 60, 0.6, 0.1, 0.0, 0.08 * pulse)
    gl_rect(0, HEIGHT - 20, WIDTH, 20, 0.8, 0.2, 0.0, 0.14 * pulse)
    # grid with lava tint
    gr, gg, gb, ga = map_def["grid"]
    offset = (tick // 3) % 50
    for x in range(-50, WIDTH + 50, 50):
        gl_line(x + offset, 0, x + offset, HEIGHT, gr, gg, gb, ga * 0.4, 1.0)
    for y in range(0, HEIGHT, 50):
        alpha = ga * (0.3 + 0.2 * math.sin(tick * 0.03 + y * 0.01))
        gl_line(0, y, WIDTH, y, gr, gg, gb, alpha, 1.0)
    _draw_divider(map_def, tick)


def draw_bg_arctic(map_def, tick):
    r,g,b,a = map_def["bg"]
    # gradient bg (darker top, slightly lighter bottom)
    top = (r, g, b, 1.0)
    bot = (r + 0.04, g + 0.06, b + 0.1, 1.0)
    gl_rect_gradient_v(0, 0, WIDTH, HEIGHT, top, bot)
    # snowflake-like sparkle dots
    random.seed(42)
    for _ in range(60):
        sx = random.randint(0, WIDTH)
        sy = random.randint(0, HEIGHT)
        s_alpha = 0.3 + 0.3 * math.sin(tick * 0.07 + sx * 0.1)
        gl_circle(sx, sy, 1.2, 0.8, 0.9, 1.0, s_alpha)
    random.seed()
    gr, gg, gb, ga = map_def["grid"]
    # subtle hex-ish grid
    for x in range(0, WIDTH, 55):
        gl_line(x, 0, x, HEIGHT, gr, gg, gb, ga * 0.25, 1.0)
    for y in range(0, HEIGHT, 55):
        gl_line(0, y, WIDTH, y, gr, gg, gb, ga * 0.25, 1.0)
    _draw_divider(map_def, tick)


def _draw_divider(map_def, tick):
    r, g, b = map_def["divider"]
    dash = 18
    for y in range(0, HEIGHT, dash * 2):
        alpha = 0.6 + 0.3 * math.sin(tick * 0.06 + y * 0.1)
        gl_rect(WIDTH // 2 - 2, y, 4, dash, r, g, b, alpha)


BG_RENDERERS = [draw_bg_neon, draw_bg_lava, draw_bg_arctic]


# ═════════════════════════════════════════════════════════════════════════════
#  HUD
# ═════════════════════════════════════════════════════════════════════════════
def draw_hud(fonts, player: Paddle, ai: Paddle, map_idx: int, game_mode: int):
    pr, pg, pb = player.color
    # player.color / ai.color are 0.0-1.0 floats — convert once to 0-255 ints
    pr, pg, pb = player.color
    ar, ag, ab = ai.color

    if player.flash > 0:
        p_col = (255, 255, 255)
        player.flash -= 1
    else:
        p_col = (int(pr * 255), int(pg * 255), int(pb * 255))

    if ai.flash > 0:
        a_col = (255, 255, 255)
        ai.flash -= 1
    else:
        a_col = (int(ar * 255), int(ag * 255), int(ab * 255))

    # glow = 40% brightness of the base color (already 0-255 ints)
    glow_p = (int(p_col[0] * 0.4), int(p_col[1] * 0.4), int(p_col[2] * 0.4))
    glow_a = (int(a_col[0] * 0.4), int(a_col[1] * 0.4), int(a_col[2] * 0.4))

    draw_text_gl(fonts["big"], str(player.score), p_col, WIDTH // 4,    52,
                 glow=True, glow_color=glow_p)
    draw_text_gl(fonts["big"], str(ai.score),     a_col, 3*WIDTH // 4, 52,
                 glow=True, glow_color=glow_a)

    # dim label — 70% of the base color
    p_dim = (int(p_col[0] * 0.7), int(p_col[1] * 0.7), int(p_col[2] * 0.7))
    a_dim = (int(a_col[0] * 0.7), int(a_col[1] * 0.7), int(a_col[2] * 0.7))
    p_label = "PLAYER 1" if game_mode == 1 else "PLAYER"
    a_label = "PLAYER 2" if game_mode == 1 else "AI"
    draw_text_gl(fonts["sm"], p_label, p_dim, WIDTH // 4,    90)
    draw_text_gl(fonts["sm"], a_label, a_dim, 3*WIDTH // 4, 90)

    # map name top-center subtle
    mname = MAPS[map_idx]["name"]
    draw_text_gl(fonts["xs"], mname, (120, 120, 160), WIDTH // 2, 20)


# ═════════════════════════════════════════════════════════════════════════════
#  MENU  (title / map / difficulty selection all in one screen)
# ═════════════════════════════════════════════════════════════════════════════
def draw_menu(fonts, tick, map_idx, diff_key, game_mode):
    map_def = MAPS[map_idx]
    BG_RENDERERS[map_idx](map_def, tick)

    # Title
    pulse = 0.5 + 0.5 * math.sin(tick * 0.05)
    r = int(80  + 175 * pulse)
    g = int(0   + 60  * pulse)
    b = int(200 + 55  * pulse)
    tc = (min(255, r + 80), g, min(255, b + 40))
    draw_text_gl(fonts["xl"], "MULTIPONG", tc, WIDTH // 2, 75,
                 glow=True, glow_color=(40, 0, 80))

    draw_text_gl(fonts["sm2"], "DELUXE  EDITION", (160, 160, 220), WIDTH // 2, 128)

    # ── Mode selector ────────────────────────────────────────────────────────
    draw_text_gl(fonts["med"], "MODE", (200, 200, 255), WIDTH // 2, 185)

    modes      = ["1P  vs  AI", "2P  vs  2P"]
    mode_descs = ["Player 1: W/S   |   AI controls right",
                  "Player 1: W/S   |   Player 2: UP/DOWN"]
    for i, label in enumerate(modes):
        mx  = WIDTH // 2 + (i - 1) * 240 + 120
        my  = 230
        sel = (i == game_mode)
        col_on  = (0, 255, 180) if i == 0 else (255, 160, 0)
        cr, cg, cb = (c / 255 for c in col_on)
        bx, by, bw, bh = mx - 105, my - 20, 210, 40
        if sel:
            gl_rect(bx - 2, by - 2, bw + 4, bh + 4, cr, cg, cb, 0.55)
        gl_rect(bx, by, bw, bh,
                cr * 0.25 if sel else 0.07,
                cg * 0.25 if sel else 0.07,
                cb * 0.25 if sel else 0.07, 0.95)
        draw_text_gl(fonts["sm"], label, col_on if sel else (130, 130, 155), mx, my)

    draw_text_gl(fonts["xs"], mode_descs[game_mode], (120, 180, 140), WIDTH // 2, 265)
    draw_text_gl(fonts["xs"], "< TAB to switch mode >", (100, 100, 140), WIDTH // 2, 288)

    # ── Map selector ─────────────────────────────────────────────────────────
    draw_text_gl(fonts["med"], "MAP", (200, 200, 255), WIDTH // 2, 325)

    for i, m in enumerate(MAPS):
        mx = WIDTH // 2 + (i - 1) * 240
        my = 372
        selected = (i == map_idx)
        mr, mg, mb = MAPS[i]["player"]
        alpha = 1.0 if selected else 0.4
        bx, by, bw, bh = mx - 90, my - 20, 180, 40
        if selected:
            gl_rect(bx - 2, by - 2, bw + 4, bh + 4, mr, mg, mb, 0.5)
        gl_rect(bx, by, bw, bh, mr * alpha * 0.3, mg * alpha * 0.3, mb * alpha * 0.3, 0.9)
        col = (int(mr * 255), int(mg * 255), int(mb * 255)) if selected else (140, 140, 160)
        draw_text_gl(fonts["sm"], m["name"], col, mx, my)

    draw_text_gl(fonts["xs"], "< LEFT / RIGHT to cycle >", (100, 100, 140), WIDTH // 2, 408)

    # ── Difficulty selector ───────────────────────────────────────────────────
    diff_label = "DIFFICULTY  (ball speed)" if game_mode == 1 else "DIFFICULTY  (AI + ball speed)"
    draw_text_gl(fonts["med"], diff_label, (200, 200, 255), WIDTH // 2, 450)

    diff_keys  = list(DIFFICULTIES.keys())
    diff_colors = {
        "EASY"  : (0.2,  1.0,  0.2),
        "MEDIUM": (1.0,  0.9,  0.1),
        "HARD"  : (1.0,  0.2,  0.2),
    }
    diff_speeds = {"EASY": "Ball speed: SLOW", "MEDIUM": "Ball speed: NORMAL", "HARD": "Ball speed: FAST"}
    for i, dk in enumerate(diff_keys):
        mx = WIDTH // 2 + (i - 1) * 220
        my = 497
        selected = (dk == diff_key)
        dr, dg, db = diff_colors[dk]
        bx, by, bw, bh = mx - 85, my - 20, 170, 40
        if selected:
            gl_rect(bx - 2, by - 2, bw + 4, bh + 4, dr, dg, db, 0.6)
        gl_rect(bx, by, bw, bh,
                dr * 0.25 if selected else 0.1,
                dg * 0.25 if selected else 0.1,
                db * 0.25 if selected else 0.1, 0.9)
        col = (int(dr * 255), int(dg * 255), int(db * 255)) if selected else (140, 140, 160)
        draw_text_gl(fonts["sm"], dk, col, mx, my)

    draw_text_gl(fonts["xs"], "1=EASY   2=MEDIUM   3=HARD      " + diff_speeds[diff_key],
                 (120, 120, 160), WIDTH // 2, 533)

    # ── Start prompt ─────────────────────────────────────────────────────────
    blink = (tick // 22) % 2 == 0
    bc    = (220, 220, 255) if blink else (100, 100, 140)
    draw_text_gl(fonts["med"], "PRESS  ENTER / SPACE  TO  PLAY", bc, WIDTH // 2, 585)

    draw_text_gl(fonts["xs"], "ESC – quit     M – mute/unmute BGM", (80, 80, 110), WIDTH // 2, 625)


# ═════════════════════════════════════════════════════════════════════════════
#  GAME OVER SCREEN
# ═════════════════════════════════════════════════════════════════════════════
def draw_gameover(fonts, tick, map_idx, winner_name, winner_color):
    map_def = MAPS[map_idx]
    BG_RENDERERS[map_idx](map_def, tick)

    r, g, b = winner_color
    gr, gg, gb = int(r * 90), int(g * 90), int(b * 90)
    draw_text_gl(fonts["xl"], winner_name + "  WINS!", (int(r*255), int(g*255), int(b*255)),
                 WIDTH // 2, HEIGHT // 2 - 90, glow=True, glow_color=(gr, gg, gb))

    blink = (tick // 22) % 2 == 0
    bc    = (220, 220, 255) if blink else (110, 110, 150)
    draw_text_gl(fonts["med"], "ENTER / ESC  –  Main Menu", bc,           WIDTH // 2, HEIGHT // 2 + 30)
    draw_text_gl(fonts["med"], "R  –  Rematch",              (150, 200, 150), WIDTH // 2, HEIGHT // 2 + 85)


# ═════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═════════════════════════════════════════════════════════════════════════════
def main():
    pygame.init()
    pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)

    # OpenGL window
    screen = pygame.display.set_mode(
        (WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("MULTIPONG")
    clock = pygame.time.Clock()
    gl_setup()

    global SFX
    SFX = _build_sfx()
    bgm = BGM()

    fonts = {
        "xl"  : pygame.font.SysFont("consolas", 86, bold=True),
        "big" : pygame.font.SysFont("consolas", 70, bold=True),
        "med" : pygame.font.SysFont("consolas", 34, bold=True),
        "sm2" : pygame.font.SysFont("consolas", 26, bold=True),
        "sm"  : pygame.font.SysFont("consolas", 22, bold=True),
        "xs"  : pygame.font.SysFont("consolas", 18),
    }

    # ── State machine ─────────────────────────────────────────────────────────
    ST_MENU, ST_PLAY, ST_OVER = "menu", "play", "over"
    state        = ST_MENU
    tick         = 0
    map_idx      = 0
    diff_key     = "MEDIUM"
    game_mode    = 0          # 0 = 1P vs AI,  1 = 2P vs 2P
    winner_name  = ""
    winner_color = (1.0, 1.0, 1.0)
    particles: list[Particle] = []

    map_def = MAPS[map_idx]
    ball    = Ball(map_def)
    ball.set_difficulty(DIFFICULTIES[diff_key])
    player  = Paddle(30,                    map_def, is_ai=False)
    ai_pad  = Paddle(WIDTH - 30 - PADDLE_W, map_def, is_ai=True)

    bgm.play(f"lobby_{map_def['bgm_style']}")

    def apply_map():
        nonlocal map_def
        map_def = MAPS[map_idx]
        ball.set_map(map_def)
        player.set_map(map_def)
        ai_pad.set_map(map_def)

    def reset_round():
        nonlocal particles
        ball.reset()
        particles.clear()
        player.y = HEIGHT // 2 - PADDLE_H // 2
        ai_pad.y = HEIGHT // 2 - PADDLE_H // 2

    def reset_game():
        player.score = 0
        ai_pad.score = 0
        reset_round()

    # ── Game loop ─────────────────────────────────────────────────────────────
    while True:
        dt = clock.tick(FPS)
        tick += 1
        bgm.update(dt)

        # ── Events ────────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit(); sys.exit()

            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    if state == ST_PLAY:
                        state = ST_MENU
                        bgm.stop()
                        bgm.play(f"lobby_{map_def['bgm_style']}")
                    elif state == ST_OVER:
                        # kembali ke main menu
                        state = ST_MENU
                        bgm.stop()
                        bgm.play(f"lobby_{map_def['bgm_style']}")
                    else:
                        pygame.quit(); sys.exit()

                elif event.key in (K_RETURN, K_KP_ENTER, K_SPACE):
                    if state == ST_MENU:
                        ball.set_difficulty(DIFFICULTIES[diff_key])
                        reset_game()
                        state = ST_PLAY
                        bgm.stop()
                        bgm.play(f"game_{map_def['bgm_style']}")
                    elif state == ST_OVER:
                        # ENTER dari game over → kembali ke menu
                        state = ST_MENU
                        bgm.stop()
                        bgm.play(f"lobby_{map_def['bgm_style']}")

                elif event.key == K_r and state == ST_OVER:
                    # R → rematch langsung tanpa lewat menu
                    ball.set_difficulty(DIFFICULTIES[diff_key])
                    reset_game()
                    state = ST_PLAY
                    bgm.stop()
                    bgm.play(f"game_{map_def['bgm_style']}")

                # Mode toggle (menu only)
                elif event.key == K_TAB and state == ST_MENU:
                    game_mode = 1 - game_mode   # toggle 0 ↔ 1

                # Map cycling (menu only)
                elif event.key == K_LEFT and state == ST_MENU:
                    map_idx = (map_idx - 1) % len(MAPS)
                    apply_map()
                    bgm.stop()
                    bgm.play(f"lobby_{MAPS[map_idx]['bgm_style']}")

                elif event.key == K_RIGHT and state == ST_MENU:
                    map_idx = (map_idx + 1) % len(MAPS)
                    apply_map()
                    bgm.stop()
                    bgm.play(f"lobby_{MAPS[map_idx]['bgm_style']}")

                # Difficulty (menu only)
                elif event.key == K_1 and state == ST_MENU:
                    diff_key = "EASY"
                elif event.key == K_2 and state == ST_MENU:
                    diff_key = "MEDIUM"
                elif event.key == K_3 and state == ST_MENU:
                    diff_key = "HARD"

                # Mute BGM any time
                elif event.key == K_m:
                    bgm.toggle_mute()

        # ── MENU ──────────────────────────────────────────────────────────────
        if state == ST_MENU:
            draw_menu(fonts, tick, map_idx, diff_key, game_mode)
            pygame.display.flip()
            continue

        # ── GAME OVER ─────────────────────────────────────────────────────────
        if state == ST_OVER:
            draw_gameover(fonts, tick, map_idx, winner_name, winner_color)
            pygame.display.flip()
            continue

        # ══ PLAYING ═══════════════════════════════════════════════════════════
        keys       = pygame.key.get_pressed()
        diff_cfg   = DIFFICULTIES[diff_key]

        player.move_human(keys, K_w, K_s)

        if game_mode == 1:
            # 2P — kanan dikontrol UP / DOWN
            ai_pad.move_human(keys, K_UP, K_DOWN)
        else:
            # 1P vs AI
            spd_bonus = (ball.speed - ball._base_spd) * 0.03
            tweaked = {**diff_cfg, "max_mul": diff_cfg["max_mul"] + spd_bonus}
            ai_pad.move_ai(ball, tweaked)
        ball.update(particles)

        # ── Collision ─────────────────────────────────────────────────────────
        for paddle in [player, ai_pad]:
            if ball.rect().colliderect(paddle.rect):
                if paddle.x < WIDTH // 2:
                    ball.x  = paddle.x + paddle.w + BALL_RADIUS
                    ball.vx = abs(ball.vx)
                else:
                    ball.x  = paddle.x - BALL_RADIUS
                    ball.vx = -abs(ball.vx)

                rel  = (ball.y - (paddle.y + paddle.h / 2)) / (paddle.h / 2)
                ball.vy = rel * ball.speed * 1.15
                ball.speed = min(ball._ball_max, ball.speed + 0.35)
                ball.vx    = math.copysign(ball.speed, ball.vx)
                ball.cycle_color()
                ball.spawn_particles(particles, 20)
                SFX["hit"].play()

        # ── Scoring ───────────────────────────────────────────────────────────
        if ball.x - BALL_RADIUS <= 0:
            ai_pad.scored()
            SFX["score"].play()
            ball.spawn_particles(particles, 60)
            reset_round()
        elif ball.x + BALL_RADIUS >= WIDTH:
            player.scored()
            SFX["score"].play()
            ball.spawn_particles(particles, 60)
            reset_round()

        # ── Win check ─────────────────────────────────────────────────────────
        if player.score >= WINNING_SCORE:
            winner_name  = "PLAYER 1" if game_mode == 1 else "PLAYER"
            winner_color = player.color
            state = ST_OVER
            bgm.stop()
        elif ai_pad.score >= WINNING_SCORE:
            winner_name  = "PLAYER 2" if game_mode == 1 else "AI"
            winner_color = ai_pad.color
            state = ST_OVER
            bgm.stop()

        # ── Particles ─────────────────────────────────────────────────────────
        for p in particles: p.update()
        particles = [p for p in particles if p.life > 0]

        # ── Draw ──────────────────────────────────────────────────────────────
        BG_RENDERERS[map_idx](MAPS[map_idx], tick)
        player.draw()
        ai_pad.draw()
        ball.draw()
        for p in particles: p.draw()
        draw_hud(fonts, player, ai_pad, map_idx, game_mode)

        pygame.display.flip()


# ── global SFX placeholder (populated in main) ───────────────────────────────
SFX: dict = {}

if __name__ == "__main__":
    main()
