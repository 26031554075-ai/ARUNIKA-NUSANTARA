"""
======================= ARUNIKA NUSANTARA ===========================
"""
# ALUR: siapkan pygame -> muat soal & aset -> menu -> kuis -> hasil -> simpan progres
# 1. Import library yang dibutuhkan
import json
import math
import os
import random
import sys
import time
from array import array

import pygame

# 2. Catat waktu mulai, dipakai untuk log proses loading
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:5.1f} dtk] {msg}", flush=True)


log("pygame di-import")
# 3. Atur format suara lalu nyalakan pygame
pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
log("pygame.init selesai")

ENABLE_AUDIO = True  
AUDIO = False
RATE, CH = 22050, 1
_info = pygame.mixer.get_init()
if _info:
    RATE, _fmt, CH = _info
    AUDIO = _fmt == -16 and ENABLE_AUDIO

# 4. Buat layar penuh; game digambar di area 1000x680 lalu diskalakan
W, H = 1000, 680
window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)  
SW, SH = window.get_size()
CW, CH_LAYAR = max(W, round(H * SW / SH)), max(H, round(W * SH / SW))
OX, OY = (CW - W) // 2, (CH_LAYAR - H) // 2
canvas = pygame.Surface((CW, CH_LAYAR)).convert()  # seluruh layar: latar belakang
screen = canvas.subsurface((OX, OY, W, H))         # bagian tengah: tombol, teks, dll.


# Ubah posisi mouse di layar menjadi posisi di area game
def ke_game(x, y):
    """Posisi di layar -> posisi di area game."""
    return int(x * CW / SW) - OX, int(y * CH_LAYAR / SH) - OY
pygame.display.set_caption("Arunika Nusantara - Game Edukatif")
pygame.mouse.set_visible(False)  

_real_get_pos = pygame.mouse.get_pos


def _scaled_mouse_pos():
    return ke_game(*_real_get_pos())


pygame.mouse.get_pos = _scaled_mouse_pos


# 5. Kursor buatan sendiri
CURSOR_SHAPE = [(0, 0), (0, 21), (5, 16), (9, 25), (13, 23), (9, 15), (16, 15)]
CURSOR_SCALE = max(1.0, SH / 720)


def draw_cursor():
    x, y = _real_get_pos()
    pts = [(x + px * CURSOR_SCALE, y + py * CURSOR_SCALE) for px, py in CURSOR_SHAPE]
    pygame.draw.polygon(window, (255, 255, 255), pts)
    pygame.draw.polygon(window, (0, 0, 0), pts, 2)


# Tampilkan hasil gambar ke layar (dipanggil setiap frame)
def present():
    window.blit(pygame.transform.smoothscale(canvas, (SW, SH)), (0, 0))
    draw_cursor()
    pygame.display.flip()


pygame.mouse.set_pos((SW // 2, SH // 2))  
log("jendela dibuat")
clock = pygame.time.Clock()

# 6. Siapkan font (dari folder 'font' atau font bawaan komputer)
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font")
DISPLAY_FONTS = "arialroundedmtbold,berlinsansfbdemi,segoeuiblack,trebuchetms,verdana,arial"
BODY_FONTS = "trebuchetms,segoeui,verdana,arial"


def _font_file(name):
    for ext in (".ttf", ".otf"):
        path = os.path.join(FONT_DIR, name + ext)
        if os.path.exists(path):
            return path
    return None


def make_font(size, display=True, bold=True):
    path = _font_file("judul" if display else "isi")
    if path:
        try:
            return pygame.font.Font(path, size)
        except (pygame.error, OSError) as ex:
            print("Gagal membuka font", path, "->", ex)
    return pygame.font.SysFont(DISPLAY_FONTS if display else BODY_FONTS, size, bold=bold)


F_TITLE = make_font(52)                           
F_H = make_font(34)                               
F_M = make_font(24)                               
F_S = make_font(20, display=False, bold=False)    
F_XS = make_font(17, display=False, bold=False) 

OUTLINE = {id(F_TITLE): 4, id(F_H): 3, id(F_M): 2, id(F_S): 1, id(F_XS): 1}
OUTLINE_COLOR = (12, 14, 40)

JUDUL_GAME = "ARUNIKA NUSANTARA"
for _ukuran in range(88, 40, -2):  
    F_LOGO = make_font(_ukuran)
    if sum(F_LOGO.size(c)[0] for c in JUDUL_GAME) + 2 * (len(JUDUL_GAME) - 1) <= W - 50:
        break
OUTLINE[id(F_LOGO)] = 5
log("font siap")

# 7. Aturan game: soal per era, jumlah nyawa, panjang nickname, warna
Q_PER_ERA = 5
MAX_LIVES = 3
MAX_NICK = 10

ERA_COLORS = [(230, 130, 60), (45, 175, 170), (200, 85, 150), (70, 135, 230),
              (240, 190, 50), (230, 75, 80), (145, 105, 235)] 
OPT_COLORS = [(235, 85, 115), (70, 140, 235), (245, 170, 45), (60, 185, 140)]  
RAINBOW = [(255, 95, 95), (255, 170, 60), (255, 225, 80), (110, 230, 130), (90, 200, 255),
           (170, 130, 255), (255, 120, 210)]

MAIN_BTN_COLOR = RAINBOW[4]  
EXIT_BTN_COLOR = (165, 120, 240) 
SWITCH_BTN_COLOR = (235, 140, 185)  
RAINBOW2 = RAINBOW[3:] + RAINBOW[:3]  


def mix(a, b, t):
    """Campur dua warna: t=0 -> a, t=1 -> b."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)

# 8. Data 7 era sejarah: nama, tahun, warna langit, dan materi singkat
ERAS = [
    dict(
        name="Zaman Prasejarah", label="± 1,8 Juta Tahun Lalu", scene=0,
        sky=((20, 25, 60), (255, 150, 80)),
        intro=[
            "Belum ada tulisan. Sejarah dibaca dari fosil dan peralatan batu.",
            "Manusia purba hidup berburu dan meramu makanan, berpindah-pindah tempat.",
            "Penemuan api membuat mereka bisa memasak dan terlindung dari hewan buas.",
        ],
    ),
    dict(
        name="Kerajaan Hindu-Buddha", label="Abad ke-4 - 13 M", scene=1,
        sky=((40, 90, 160), (255, 210, 140)),
        intro=[
            "Pengaruh Hindu-Buddha dari India masuk lewat jalur perdagangan.",
            "Muncul kerajaan besar seperti Kutai, Tarumanegara, Sriwijaya, dan Mataram Kuno.",
            "Peninggalannya berupa prasasti dan candi megah, salah satunya Borobudur.",
        ],
    ),
    dict(
        name="Majapahit & Kerajaan Islam", label="1293 - 1600-an", scene=2,
        sky=((90, 50, 100), (255, 160, 90)),
        intro=[
            "Majapahit berdiri tahun 1293 dan menjadi kerajaan terbesar di Nusantara.",
            "Pada masa yang sama, agama Islam menyebar lewat perdagangan dan dakwah.",
            "Muncul kerajaan Islam seperti Samudra Pasai, Demak, dan Mataram Islam.",
        ],
    ),
    dict(
        name="Masa Kolonial", label="1602 - 1942", scene=3,
        sky=((60, 110, 180), (200, 225, 245)),
        intro=[
            "Bangsa Eropa datang mencari rempah-rempah, lalu menjajah.",
            "VOC memonopoli perdagangan, kemudian pemerintah Hindia Belanda berkuasa.",
            "Rakyat melawan di banyak daerah: Pattimura, Diponegoro, Imam Bonjol, dan lainnya.",
        ],
    ),
    dict(
        name="Pergerakan Nasional", label="1908 - 1928", scene=4,
        sky=((70, 80, 140), (240, 190, 150)),
        intro=[
            "Rakyat tidak lagi melawan lewat perang, tetapi lewat organisasi dan pendidikan.",
            "Budi Utomo (1908) menjadi tonggak kebangkitan nasional.",
            "Para pemuda bersatu dan mengikrarkan Sumpah Pemuda pada tahun 1928.",
        ],
    ),
    dict(
        name="Proklamasi Kemerdekaan", label="1945", scene=5,
        sky=((40, 60, 140), (255, 170, 100)),
        intro=[
            "Jepang kalah dari Sekutu pada Agustus 1945. Terjadi kekosongan kekuasaan.",
            "Para pemuda mendesak Soekarno-Hatta segera memproklamasikan kemerdekaan.",
            "Proklamasi dibacakan pada 17 Agustus 1945 di Jalan Pegangsaan Timur 56, Jakarta.",
        ],
    ),
    dict(
        name="Indonesia Modern", label="1955 - sekarang", scene=6,
        sky=((15, 15, 50), (90, 65, 150)),
        intro=[
            "Indonesia berperan di dunia lewat Konferensi Asia-Afrika 1955 di Bandung.",
            "Tahun 1998, gerakan Reformasi membuka era demokrasi yang lebih terbuka.",
            "Sejak 2004, presiden dipilih langsung oleh rakyat.",
        ],
    ),
]
N = len(ERAS)

# 9. Soal disimpan terpisah di soal.json
SOAL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soal.json")


# Baca soal.json dan cek formatnya; game berhenti jika ada yang salah
def muat_soal(path=SOAL_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        pygame.quit()
        sys.exit(f"File soal tidak ditemukan: {path}\nTaruh soal.json sejajar dengan file .py ini.")
    except json.JSONDecodeError as ex:
        pygame.quit()
        sys.exit(f"soal.json rusak, cek tanda koma/kurungnya: {ex}")
    hasil = {}
    for kunci in ("mudah", "sedang", "susah"):
        daftar_era = data.get(kunci)
        if not isinstance(daftar_era, list) or len(daftar_era) != N:
            pygame.quit()
            sys.exit(f'soal.json: tingkat "{kunci}" harus berisi {N} era.')
        hasil[kunci] = []
        for no_era, era in enumerate(daftar_era, 1):
            if not isinstance(era, list) or len(era) != Q_PER_ERA:
                pygame.quit()
                sys.exit(f'soal.json: "{kunci}" era ke-{no_era} harus berisi {Q_PER_ERA} soal.')
            soal_era = []
            for no_soal, item in enumerate(era, 1):
                try:
                    tanya, pilihan, jelas = item["pertanyaan"], list(item["pilihan"]), item["penjelasan"]
                except (KeyError, TypeError):
                    pygame.quit()
                    sys.exit(f'soal.json: "{kunci}" era {no_era} soal {no_soal} harus punya '
                             f'"pertanyaan", "pilihan", dan "penjelasan".')
                if len(pilihan) != 4:
                    pygame.quit()
                    sys.exit(f'soal.json: "{kunci}" era {no_era} soal {no_soal} harus punya tepat 4 pilihan.')
                soal_era.append((tanya, pilihan, jelas))
            hasil[kunci].append(soal_era)
    return hasil


_SOAL = muat_soal()
SOAL_MUDAH = _SOAL["mudah"]
SOAL_SEDANG = _SOAL["sedang"]
SOAL_SUSAH = _SOAL["susah"]


# 10. Tiga tingkat kesulitan beserta waktu per soal
MODES = [
    dict(key="mudah", name="MUDAH", color=(50, 170, 95), waktu=20, soal=SOAL_MUDAH,
         desc="Soal dasar untuk pemanasan"),
    dict(key="sedang", name="SEDANG", color=(235, 175, 50), waktu=20, soal=SOAL_SEDANG,
         desc="Soal yang lebih menantang"),
    dict(key="susah", name="SUSAH", color=(220, 75, 75), waktu=20, soal=SOAL_SUSAH,
         desc="Soal tingkat tinggi untuk ahli sejarah"),
]

# 11. AUDIO: musik dan efek suara dibuat langsung lewat kode
# Ubah nomor nada menjadi frekuensi (Hz)
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)

INSTR = {
    "bass":    ([(1, 1.0), (2, 0.45), (3, 0.2)], 0.005, 3.0, 0.0),
    "gamelan": ([(1, 1.0), (2.76, 0.45), (5.4, 0.18)], 0.002, 5.0, 0.0),
    "gong":    ([(1, 1.0), (1.5, 0.25), (2.02, 0.4), (2.74, 0.15)], 0.01, 3.0, 0.0),
    "flute":   ([(1, 1.0), (2, 0.18), (3, 0.08)], 0.05, 1.2, 0.006),
    "brass":   ([(1, 1.0), (2, 0.6), (3, 0.4), (4, 0.25), (5, 0.12)], 0.03, 1.4, 0.003),
    "string":  ([(1, 1.0), (2, 0.5), (3, 0.33), (4, 0.2)], 0.02, 2.2, 0.0),
    "pad":     ([(1, 1.0), (1.005, 0.8), (2, 0.2)], 0.25, 0.6, 0.0),
    "synth":   ([(1, 1.0), (1.007, 0.7), (3, 0.3), (5, 0.18)], 0.004, 4.0, 0.0),
    "marimba": ([(1, 1.0), (4, 0.3), (9.2, 0.08)], 0.002, 5.5, 0.0),
    "bell":    ([(1, 1.0), (2, 0.35), (3, 0.12), (4.2, 0.08)], 0.003, 4.5, 0.0),
}

_cache = {}


# Membuat satu nada instrumen
def note(kind, m, dur):
    """Satu nada (disimpan di cache supaya waktu memuat tetap cepat)."""
    key = (kind, m, round(dur, 4))
    if key not in _cache:
        partials, attack, decay, vib = INSTR[kind]
        n = int(RATE * dur)
        w = math.tau * midi(m) / RATE
        sin = math.sin
        if vib:
            lfo = math.tau * 5.5 / RATE
            ph = [w * i + vib * midi(m) / 5.5 * sin(lfo * i) for i in range(n)]
        else:
            ph = [w * i for i in range(n)]
        out = [0.0] * n
        for mult, amp in partials:
            if midi(m) * mult < RATE * 0.45:
                out = [o + amp * sin(mult * p) for o, p in zip(out, ph)]
        a = max(1, int(attack * RATE))
        tail = max(1, int(min(0.04, dur / 4) * RATE))
        k = math.exp(-decay / n)
        scale = 1.0 / sum(amp for _, amp in partials)
        _cache[key] = [v * scale * (k ** i) * min(1.0, i / a) * min(1.0, (n - i) / tail)
                       for i, v in enumerate(out)]
    return _cache[key]


# Membuat suara perkusi
def drum(kind):
    key = ("drum", kind)
    if key not in _cache:
        dur, f0, f1, tone, noise, decay = {
            "kick":   (0.28, 150, 45, 1.0, 0.02, 5),
            "tom":    (0.30, 190, 95, 1.0, 0.08, 5),
            "tomhi":  (0.22, 300, 170, 1.0, 0.10, 5),
            "boom":   (0.90, 90, 38, 1.0, 0.05, 4),
            "snare":  (0.18, 220, 180, 0.3, 0.8, 6),
            "hat":    (0.06, 0, 0, 0.0, 0.7, 5),
            "shaker": (0.10, 0, 0, 0.0, 0.5, 3),
            "wood":   (0.07, 900, 800, 0.9, 0.05, 6),
        }[kind]
        n = int(RATE * dur)
        rnd = random.Random(len(kind) * 31 + n)
        out, ph, prev = [], 0.0, 0.0
        for i in range(n):
            t = i / n
            ph += math.tau * (f1 + (f0 - f1) * (1 - t) ** 3) / RATE
            x = rnd.uniform(-1, 1)
            hiss = x - prev if kind in ("hat", "shaker") else x
            prev = x
            env = math.exp(-decay * t) * min(1.0, i / 30) * min(1.0, (n - i) / 80)
            out.append((math.sin(ph) * tone + hiss * noise) * env)
        _cache[key] = out
    return _cache[key]


# Menggabungkan banyak nada menjadi satu rekaman
def render(events, total):
    n = max(1, int(RATE * total))
    buf = [0.0] * n
    for start, samples, vol in events:
        s0 = int(start * RATE) % n
        size = min(len(samples), n)
        first = min(size, n - s0)
        buf[s0:s0 + first] = [a + b * vol for a, b in zip(buf[s0:s0 + first], samples[:first])]
        if first < size:
            rest = size - first
            buf[0:rest] = [a + b * vol for a, b in zip(buf[0:rest], samples[first:size])]
    return buf


def normalize(buf, peak=0.85):
    m = max((abs(x) for x in buf), default=1.0) or 1.0
    return [x * peak / m for x in buf]


def to_sound(buf, volume=1.0):
    arr = array("h", [int(max(-1.0, min(1.0, v)) * 32000) for v in buf])
    if CH == 2:
        stereo = array("h", bytes(len(arr) * 4))
        stereo[0::2] = arr
        stereo[1::2] = arr
        arr = stereo
    snd = pygame.mixer.Sound(buffer=arr.tobytes())
    snd.set_volume(volume)
    return snd


def warp_buffer(total=2.0):
    n = int(RATE * total)
    rnd = random.Random(3)
    wind, low = [], 0.0
    for i in range(n):
        t = i / n
        low += (rnd.uniform(-1, 1) - low) * (0.02 + 0.22 * t * t)  
        wind.append(low * math.sin(math.pi * min(1.0, t * 1.05)) ** 2)
    ev = [(0.0, normalize(wind), 0.35), (0.0, note("pad", 50, 1.9), 0.3), (0.0, note("pad", 57, 1.9), 0.22)]
    for i, m in enumerate([62, 66, 69, 74, 78, 81, 86, 90]):
        ev.append((0.12 + i * 0.17, note("bell", m, 0.6), 0.2 + i * 0.015))
    for m in (62, 69, 74, 78):  
        ev.append((1.55, note("bell", m, 0.75), 0.22))
    ev.append((1.55, drum("boom"), 0.55))

    return normalize(render(ev, total + 0.4), 0.8)


def jingle(notes, total, peak=0.8):
    return normalize(render([(t, note(k, m, d), v) for t, k, m, d, v in notes], total), peak)


# Efek suara: benar, salah, klik, detik, menang, kalah, pindah waktu
def make_sfx():
    s = {}

    ok = [(0.0, "marimba", 79, 0.18, 0.8), (0.0, "bell", 91, 0.18, 0.3),
          (0.11, "marimba", 86, 0.55, 0.9), (0.11, "bell", 98, 0.55, 0.4)]
    ok += [(0.18 + i * 0.045, "bell", m, 0.25, 0.18) for i, m in enumerate([91, 95, 98, 103])]
    s["correct"] = to_sound(jingle(ok, 0.7), 0.9)

    no = [(0.0, "marimba", 58, 0.22, 0.9), (0.0, "string", 46, 0.2, 0.5),
          (0.18, "marimba", 52, 0.45, 1.0), (0.18, "string", 40, 0.45, 0.6), (0.18, "bass", 28, 0.45, 0.6)]
    s["wrong"] = to_sound(jingle(no, 0.65, 0.8), 0.9)
    s["click"] = to_sound(jingle([(0.0, "bell", 84, 0.09, 1.0)], 0.09, 0.6), 0.75)
    s["tick"] = to_sound(normalize(drum("wood"), 0.8), 0.75)

    for stars in (1, 2, 3):
        ev = []
        for k in range(stars):
            t, m = k * 0.32, 84 + k * 4
            ev += [(t, "bell", m, 0.7, 0.8), (t + 0.04, "bell", m + 7, 0.6, 0.45),
                   (t + 0.08, "bell", m + 12, 0.5, 0.3), (t, "marimba", m - 12, 0.3, 0.5)]
        end = stars * 0.32 + 0.1
        ev += [(end, "brass", m, 1.1, 0.35) for m in (60, 67, 72, 76)]
        ev += [(end + i * 0.06, "bell", m, 0.6, 0.22) for i, m in enumerate([84, 88, 91, 96, 100, 103])]
        total = end + 1.3
        buf = render([(t, note(k, m, d), v) for t, k, m, d, v in ev] + [(end, drum("boom"), 0.5)], total)
        s[f"win{stars}"] = to_sound(normalize(buf, 0.85), 0.95)
    lose = [(0.0, "string", 67, 0.35, 0.8), (0.3, "string", 63, 0.35, 0.8), (0.6, "string", 60, 0.35, 0.8),
            (0.9, "string", 55, 0.9, 0.8), (0.9, "bass", 36, 0.9, 0.7)]
    s["lose"] = to_sound(jingle(lose, 1.85, 0.75), 0.85)
    s["warp"] = to_sound(warp_buffer(), 0.9)
    return s


MUSIC_VOL = 0.45  

# Pola musik untuk menu dan tiap era
THEMES = {
    "menu": dict(
        bpm=112, roots=[38, 45, 35, 43], chords=[[62, 66, 69], [61, 64, 69], [62, 66, 71], [62, 67, 71]],
        drums={"kick": ("x.......x.x.....", 0.5), "snare": ("....x.......x...", 0.22),
               "shaker": ("x.x.x.x.x.x.x.x.", 0.18)},
        bass=("x..x..x.x..x..x.", 0.35), arp=("01210120", "marimba", 12, 0.3), pad=0.12,
        lead="brass", lead_vol=0.24,
        mel=[[(0, 74, .5), (.5, 78, .5), (1, 81, 1.5), (2.5, 78, .5), (3, 83, 1)], [(0, 81, 2), (2, 76, 2)],
             [(0, 78, .5), (.5, 83, .5), (1, 86, 1.5), (2.5, 85, .5), (3, 83, 1)],
             [(0, 79, 1), (1, 83, 1), (2, 81, 2)]]),

    "era0": dict(
        bpm=138, roots=[28, 28, 31, 26], chords=[[52, 55, 59], [52, 57, 59], [55, 59, 62], [50, 55, 57]],
        drums={"boom": ("x..x....x..x....", 0.65), "tom": ("..x...xx..x.x.xx", 0.5),
               "tomhi": ("....x.......xxxx", 0.35), "wood": ("x.xx.x.xx.xx.x.x", 0.28)},
        bass=("x.....x.x.....x.", 0.35), arp=("0.102.12", "marimba", 12, 0.32), pad=0.08,
        lead="brass", lead_vol=0.3,
        mel=[[(0, 64, .5), (.5, 64, .5), (1, 71, 2)], [(2, 69, .5), (2.5, 67, .5), (3, 64, 1)],
             [(0, 67, .5), (.5, 67, .5), (1, 74, 2)], [(0, 71, 1), (1, 69, 1), (2, 64, 2)]]),

    "era1": dict(
        bpm=112, roots=[38, 38, 43, 36], chords=[[62, 67, 69], [64, 69, 72], [62, 67, 72], [60, 64, 67]],
        drums={"tom": ("x.....x...x.x...", 0.4), "tomhi": ("...x..x..x...xxx", 0.28),
               "wood": ("....x.......x...", 0.2)},
        bass=("x.......x.......", 0.3), arp=("01202120", "gamelan", 12, 0.28), pad=0.08, gong=38,
        lead="gamelan", lead_vol=0.35,
        mel=[[(0, 81, 1), (1, 79, 1), (2, 76, 1), (3, 79, 1)], [(0, 81, 2), (2, 84, 2)],
             [(0, 86, 1), (1, 84, 1), (2, 81, 1), (3, 79, 1)], [(0, 76, 2), (2, 74, 2)]]),

    "era2": dict(
        bpm=132, roots=[38, 39, 43, 38], chords=[[62, 66, 69], [63, 67, 70], [62, 67, 70], [62, 66, 69]],
        drums={"boom": ("x.........x.....", 0.6), "tom": ("x..x..x.x..x..x.", 0.4),
               "tomhi": ("..x...x...x.xxxx", 0.3), "shaker": ("xxxxxxxxxxxxxxxx", 0.12)},
        bass=("x.xxx.x.x.xxx.x.", 0.3), arp=("02120212", "gamelan", 12, 0.16), pad=0.08, gong=38,
        lead="flute", lead_vol=0.32,
        mel=[[(0, 74, 1), (1, 75, .5), (1.5, 78, .5), (2, 79, 1), (3, 78, 1)],
             [(0, 75, 1.5), (1.5, 78, .5), (2, 75, 2)],
             [(0, 79, 1), (1, 81, .5), (1.5, 82, .5), (2, 81, 1), (3, 79, 1)],
             [(0, 78, .5), (.5, 75, .5), (1, 74, 3)]]),

    "era3": dict(
        bpm=104, roots=[38, 34, 31, 33], chords=[[50, 53, 57], [50, 53, 58], [50, 55, 58], [49, 52, 57]],
        drums={"boom": ("x.....x.x.......", 0.7), "tom": ("..........x.xxxx", 0.45),
               "snare": ("....x.......x...", 0.3), "hat": ("x.x.x.x.x.x.x.x.", 0.12)},
        bass=("x..x..x.x..x..x.", 0.4), arp=("00102010", "string", 12, 0.34), pad=0.14,
        lead="brass", lead_vol=0.34,
        mel=[[(0, 62, 1.5), (1.5, 65, .5), (2, 69, 2)], [(0, 70, 3), (3, 69, 1)],
             [(0, 67, 1.5), (1.5, 70, .5), (2, 74, 2)], [(0, 73, 2), (2, 76, 2)]]),

    "era4": dict(
        bpm=144, roots=[40, 36, 43, 38], chords=[[64, 67, 71], [64, 67, 72], [62, 67, 71], [62, 66, 69]],
        drums={"kick": ("x..x..x.x..x..x.", 0.6), "snare": ("....x.......x..x", 0.4),
               "hat": ("xxxxxxxxxxxxxxxx", 0.12)},
        bass=("x.xxx.xxx.xxx.xx", 0.34), arp=("01201202", "marimba", 12, 0.28), pad=0.1,
        lead="string", lead_vol=0.3,
        mel=[[(0, 76, 1), (1, 79, .5), (1.5, 83, 1.5), (3, 81, 1)], [(0, 79, 1.5), (1.5, 76, .5), (2, 84, 2)],
             [(0, 83, 1), (1, 79, .5), (1.5, 86, 1.5), (3, 83, 1)], [(0, 81, 1), (1, 83, 1), (2, 86, 2)]]),

    "era5": dict(
        bpm=136, roots=[38, 43, 35, 45], chords=[[62, 66, 69], [62, 67, 71], [62, 66, 71], [61, 64, 69]],
        drums={"boom": ("x.......x.......", 0.55), "kick": ("x...x...x...x...", 0.4),
               "snare": ("....x.......x.xx", 0.35), "tom": ("..........xx....", 0.35)},
        bass=("x.x.x.x.x.x.x.x.", 0.32), arp=("01210121", "string", 12, 0.18), pad=0.12,
        lead="brass", lead_vol=0.34,
        mel=[[(0, 69, .5), (.5, 74, .5), (1, 78, 2), (3, 76, 1)], [(0, 79, 1.5), (1.5, 78, .5), (2, 74, 2)],
             [(0, 78, 1), (1, 81, 1), (2, 83, 2)], [(0, 81, 1.5), (1.5, 79, .5), (2, 76, 2)]]),

    "era6": dict(
        bpm=128, roots=[29, 31, 28, 33], chords=[[65, 69, 72], [67, 71, 74], [64, 67, 71], [64, 69, 72]],
        drums={"kick": ("x...x...x...x...", 0.75), "snare": ("....x.......x...", 0.45),
               "hat": ("..x...x...x...x.", 0.35), "shaker": ("xxxxxxxxxxxxxxxx", 0.1)},
        bass=("..x...x...x...x.", 0.55), arp=("2.12.12.", "synth", 0, 0.32), pad=0.16,
        lead="bell", lead_vol=0.4,
        mel=[[(0, 84, .75), (.75, 84, .75), (1.5, 81, 1), (2.5, 84, .5), (3, 88, 1)],
             [(0, 86, .75), (.75, 86, .75), (1.5, 83, 2)],
             [(0, 83, .75), (.75, 83, .75), (1.5, 79, 1), (2.5, 83, .5), (3, 86, 1)],
             [(0, 88, 1.5), (1.5, 84, .5), (2, 81, 2)]]),
}


# Menyusun musik 8 birama dari pola tema
def build_track(name):
    th = THEMES[name]
    beat = 60.0 / th["bpm"]
    step, bar = beat / 4, 4 * beat
    ev = []
    for b in range(8):
        t0, c = b * bar, b % 4
        root, tones = th["roots"][c], th["chords"][c]
        for kind, (pattern, vol) in th["drums"].items():
            ev += [(t0 + i * step, drum(kind), vol) for i, ch in enumerate(pattern) if ch == "x"]
        pattern, vol = th["bass"]
        ev += [(t0 + i * step, note("bass", root, beat * 0.45), vol) for i, ch in enumerate(pattern) if ch == "x"]
        if th["arp"]:
            seq, inst, shift, vol = th["arp"]
            ev += [(t0 + i * beat / 2, note(inst, tones[int(ch)] + shift, beat * 0.6), vol)
                   for i, ch in enumerate(seq) if ch != "."]
        ev += [(t0, note("pad", m, bar), th["pad"]) for m in tones]
        if "gong" in th and c == 0:
            ev.append((t0, note("gong", th["gong"], bar), 0.5))
        if b >= 4:
            ev += [(t0 + pos * beat, note(th["lead"], m, length * beat), th["lead_vol"])
                   for pos, m, length in th["mel"][c]]
    return normalize(render(ev, 8 * bar), 0.85)


# Mengatur pemutaran musik dan efek suara (tombol M dan N)
class SoundManager:
    def __init__(self):
        self.ready = False
        self.music_on = True
        self.sfx_on = True
        self.cur = None
        self.sfx, self.tracks = {}, {}

    def build(self, progress=None):
        if not AUDIO:
            return

        def report(frac):
            if progress:
                progress(frac)

        try:
            report(0.0)
            self.sfx = make_sfx()
            for i, name in enumerate(THEMES):
                report((i + 1) / (len(THEMES) + 1))
                self.tracks[name] = to_sound(build_track(name), MUSIC_VOL)
            _cache.clear()
            report(1.0)
            self.ready = True
        except Exception as ex:  
            print("Audio dinonaktifkan:", ex)

    def play(self, name):
        if self.ready and self.sfx_on and name in self.sfx:
            self.sfx[name].play()

    def music(self, name):
        if not self.ready or name == self.cur:
            return
        if self.cur in self.tracks:
            self.tracks[self.cur].fadeout(600)
        self.cur = name
        if name and self.music_on:
            self.tracks[name].play(loops=-1, fade_ms=900)

    def toggle_music(self):
        self.music_on = not self.music_on
        if not self.ready:
            return
        if self.music_on and self.cur:
            self.tracks[self.cur].play(loops=-1, fade_ms=500)
        elif self.cur:
            self.tracks[self.cur].fadeout(300)

    def toggle_sfx(self):
        self.sfx_on = not self.sfx_on

    def hint(self):
        if not self.ready:
            return "Audio tidak tersedia"
        return f"M: musik {'ON' if self.music_on else 'OFF'}   |   N: efek suara {'ON' if self.sfx_on else 'OFF'}"


Snd = SoundManager()

# 12. Fungsi bantu tampilan: gradasi, teks, panel, bintang, hati, tombol
def lerp(a, b, t):
    return a + (b - a) * t


def gradient(surf, top, bot):
    for y in range(H):
        t = y / H
        col = (int(lerp(top[0], bot[0], t)), int(lerp(top[1], bot[1], t)), int(lerp(top[2], bot[2], t)))
        surf.fill(col, (0, y, W, 1))


def wrap(txt, font, maxw):
    lines, cur = [], ""
    for w in str(txt).split():
        t = (cur + " " + w).strip()
        if font.size(t)[0] <= maxw:
            cur = t
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in w: 
            if cur and font.size(cur + ch)[0] > maxw:
                lines.append(cur)
                cur = ""
            cur += ch
    if cur:
        lines.append(cur)
    return lines


_TEXT_CACHE = {}


def _render_text(s, font, color):
    key = (s, id(font), color)
    img = _TEXT_CACHE.get(key)
    if img is None:
        base = font.render(s, True, color)
        ow = OUTLINE.get(id(font), 0)
        if ow:
            dark = font.render(s, True, OUTLINE_COLOR)
            img = pygame.Surface((base.get_width() + 2 * ow, base.get_height() + 2 * ow), pygame.SRCALPHA)
            for dx in range(-ow, ow + 1):
                for dy in range(-ow, ow + 1):
                    if (dx or dy) and dx * dx + dy * dy <= ow * ow + 1:
                        img.blit(dark, (ow + dx, ow + dy))
            img.blit(base, (ow, ow))
        else:
            img = base
        if len(_TEXT_CACHE) > 600:
            _TEXT_CACHE.clear()
        _TEXT_CACHE[key] = img
    return img


def text(surf, s, font, color, pos, center=False):
    img = _render_text(s, font, tuple(color))
    ow = OUTLINE.get(id(font), 0)
    r = img.get_rect(center=pos) if center else img.get_rect(topleft=(pos[0] - ow, pos[1] - ow))
    surf.blit(img, r)
    return r


def fancy_text(surf, s, font, pos, t, palette, wave=6, speed=3.0, gap=2):

    widths = [font.size(ch)[0] for ch in s]
    x = pos[0] - (sum(widths) + gap * (len(s) - 1)) / 2
    ci = 0
    for i, (ch, w) in enumerate(zip(s, widths)):
        if ch != " ":
            y = pos[1] + math.sin(t * speed + i * 0.45) * wave
            text(surf, ch, font, palette[ci % len(palette)], (x + w / 2, y), True)
            ci += 1
        x += w + gap


def para(surf, s, font, color, x, y, maxw, lh=None, center=False):
    lh = lh or font.get_linesize() + 3
    for line in wrap(s, font, maxw):
        text(surf, line, font, color, (x, y), center)
        y += lh
    return y


def panel(surf, rect, color=(10, 12, 35, 205), border=(120, 200, 255), r=16, bw=2):
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(s, color, (0, 0, rect[2], rect[3]), border_radius=r)
    surf.blit(s, (rect[0], rect[1]))
    if border:
        pygame.draw.rect(surf, border, rect, bw, border_radius=r)


def draw_star(surf, cx, cy, r, color, outline=None):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, outline, pts, 2)


def draw_heart(surf, cx, cy, r, color, outline=(255, 255, 255)):
    pts = []
    for i in range(40):
        t = i / 40 * math.tau
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * r / 16, cy - y * r / 16))
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, outline, pts, 2)


def draw_lives(surf, lives, right_x, y):
    for i in range(MAX_LIVES):
        x = right_x - (MAX_LIVES - 1 - i) * 40 - 16
        alive = i < lives
        draw_heart(surf, x, y, 17, (235, 60, 90) if alive else (60, 62, 85),
                   (255, 255, 255) if alive else (110, 112, 140))


def button(surf, rect, label, hover, color=(40, 90, 200)):

    col = tuple(min(255, c + 40) for c in color) if hover else color
    pygame.draw.rect(surf, shade(col, 0.5), rect.move(0, 5), border_radius=14)
    pygame.draw.rect(surf, col, rect, border_radius=14)
    gloss = pygame.Rect(rect.x + 8, rect.y + 5, rect.w - 16, max(4, rect.h // 2 - 6))
    pygame.draw.rect(surf, mix(col, (255, 255, 255), 0.22), gloss, border_radius=10)
    pygame.draw.rect(surf, (255, 255, 255), rect, 2, border_radius=14)
    text(surf, label, F_M, (255, 255, 255), rect.center, True)


# 13. Gambar latar tiap era, dipakai jika tidak ada file gambar
def scene_prasejarah(s):
    pygame.draw.circle(s, (255, 225, 160), (830, 130), 55)
    pygame.draw.polygon(s, (60, 40, 60), [(0, 520), (170, 340), (340, 520)])
    pygame.draw.polygon(s, (75, 48, 58), [(380, 520), (560, 260), (760, 520)])
    pygame.draw.polygon(s, (255, 90, 30), [(520, 290), (560, 260), (600, 290), (560, 305)])
    pygame.draw.line(s, (255, 110, 40), (545, 300), (500, 420), 6)
    pygame.draw.line(s, (255, 110, 40), (575, 300), (610, 440), 6)
    pygame.draw.rect(s, (90, 60, 40), (0, 520, W, 160))
    pygame.draw.ellipse(s, (25, 15, 15), (40, 440, 220, 150))


def scene_hindu(s):
    for x in (90, 180, 830, 920):
        pygame.draw.rect(s, (70, 45, 30), (x - 6, 400, 12, 120))
        pygame.draw.circle(s, (30, 100, 50), (x, 390), 45)
    pygame.draw.rect(s, (60, 120, 60), (0, 520, W, 160))
    for i in range(6):
        w = 520 - i * 70
        y = 520 - (i + 1) * 38
        pygame.draw.rect(s, (165, 155, 145), (500 - w // 2, y, w, 38))
        pygame.draw.rect(s, (110, 100, 95), (500 - w // 2, y, w, 38), 2)
    pygame.draw.circle(s, (175, 165, 155), (500, 262), 36)
    pygame.draw.circle(s, (110, 100, 95), (500, 262), 36, 2)
    pygame.draw.rect(s, (175, 165, 155), (496, 205, 8, 30))
    for x in (330, 410, 590, 670):
        pygame.draw.circle(s, (175, 165, 155), (x, 436), 20)
        pygame.draw.circle(s, (110, 100, 95), (x, 436), 20, 2)


def scene_majapahit(s):
    pygame.draw.rect(s, (70, 110, 55), (0, 520, W, 160))
    for i in range(8):
        width = 200 - i * 18
        y = 520 - (i + 1) * 42
        for rx in (420 - width, 580):
            pygame.draw.rect(s, (175, 72, 50), (rx, y, width, 42))
            pygame.draw.rect(s, (110, 40, 30), (rx, y, width, 42), 2)
    pygame.draw.polygon(s, (140, 55, 40), [(300, 184), (330, 150), (360, 184)])
    pygame.draw.polygon(s, (140, 55, 40), [(640, 184), (670, 150), (700, 184)])
    for x in (80, 160, 860, 930):
        pygame.draw.rect(s, (60, 40, 30), (x - 5, 430, 10, 90))
        pygame.draw.circle(s, (35, 90, 45), (x, 420), 42)


def scene_kolonial(s):
    pygame.draw.rect(s, (30, 85, 155), (0, 470, W, 210))
    for cx, cy in ((150, 120), (600, 90), (850, 160)):
        for dx, dy, r in ((0, 0, 32), (35, 8, 26), (-35, 8, 26)):
            pygame.draw.circle(s, (245, 245, 250), (cx + dx, cy + dy), r)


def scene_pergerakan(s):
    pygame.draw.rect(s, (110, 100, 85), (0, 520, W, 160))
    pygame.draw.rect(s, (228, 212, 172), (260, 330, 480, 190))
    pygame.draw.polygon(s, (140, 70, 60), [(230, 330), (500, 230), (770, 330)])
    for x in range(290, 720, 70):
        pygame.draw.rect(s, (250, 245, 230), (x, 345, 22, 175))
    pygame.draw.rect(s, (60, 40, 30), (470, 430, 60, 90))
    pygame.draw.rect(s, (200, 200, 200), (498, 160, 4, 75))
    pygame.draw.rect(s, (220, 30, 40), (502, 162, 34, 11))
    pygame.draw.rect(s, (250, 250, 250), (502, 173, 34, 11))
    rnd = random.Random(7)
    for x in range(30, W, 34):
        y = 585 + rnd.randint(-12, 14)
        pygame.draw.rect(s, rnd.choice([(40, 40, 70), (90, 40, 40), (40, 70, 60), (70, 60, 40)]), (x - 9, y, 18, 40))
        pygame.draw.circle(s, (225, 185, 150), (x, y - 8), 10)


def scene_kemerdekaan(s):
    pygame.draw.circle(s, (255, 225, 120), (720, 440), 70)
    pygame.draw.polygon(s, (50, 70, 70), [(0, 520), (260, 400), (560, 520)])
    pygame.draw.rect(s, (70, 120, 60), (0, 520, W, 160))
    pygame.draw.rect(s, (200, 200, 205), (416, 180, 8, 345))
    pygame.draw.circle(s, (255, 215, 90), (420, 176), 8)


def scene_modern(s):
    rnd = random.Random(11)
    x = 0
    while x < 720:
        w = rnd.randint(55, 95)
        h = rnd.randint(130, 320)
        pygame.draw.rect(s, (28, 32, 70), (x, 520 - h, w, h))
        for wy in range(520 - h + 12, 505, 22):
            for wx in range(x + 8, x + w - 10, 18):
                if rnd.random() > 0.35:
                    pygame.draw.rect(s, (255, 225, 120), (wx, wy, 7, 10))
        x += w + 6
    pygame.draw.rect(s, (200, 200, 210), (740, 480, 130, 40))
    pygame.draw.polygon(s, (235, 235, 240), [(795, 480), (815, 480), (808, 240), (802, 240)])
    pygame.draw.rect(s, (225, 225, 230), (780, 440, 50, 12))
    pygame.draw.rect(s, (40, 80, 55), (0, 520, W, 160))


SCENES = [scene_prasejarah, scene_hindu, scene_majapahit, scene_kolonial,
          scene_pergerakan, scene_kemerdekaan, scene_modern]


# 14. Memuat gambar latar dari folder 'gambar'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE_DIR, "gambar")
DARKEN = 90  


def fit_cover(img, w, h):
    """Skala gambar sampai menutupi layar tanpa gepeng, lalu potong bagian tengahnya."""
    iw, ih = img.get_size()
    scale = max(w / iw, h / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    img = pygame.transform.smoothscale(img, (nw, nh))
    out = pygame.Surface((w, h))
    out.blit(img, (0, 0), ((nw - w) // 2, (nh - h) // 2, w, h))
    return out


def load_image(name):
    for ext in (".jpg", ".jpeg", ".png"):
        path = os.path.join(IMG_DIR, f"{name}{ext}")
        if os.path.exists(path):
            try:
                raw = pygame.image.load(path)
                log(f"membuka {os.path.basename(path)} (ukuran asli {raw.get_width()}x{raw.get_height()})")
                img = fit_cover(raw.convert(), CW, CH_LAYAR)
            except pygame.error as ex:
                print("Gagal membuka", path, "->", ex)
                return None
            shade_surf = pygame.Surface((CW, CH_LAYAR))
            shade_surf.set_alpha(DARKEN)
            img.blit(shade_surf, (0, 0))
            return img
    return None


def load_bg(index):
    return load_image(f"era{index + 1}")


BG = [None] * N
USE_IMG = [False] * N  
EXTRA_BG = {}  


def perluas(surf):
    full = pygame.Surface((CW, CH_LAYAR))
    full.blit(surf, (OX, OY))
    if OX:  # tarik kolom paling kiri dan kanan
        for x, src in ((0, 0), (OX + W, W - 1)):
            lebar = OX if x == 0 else CW - OX - W
            full.blit(pygame.transform.scale(surf.subsurface((src, 0, 1, H)), (lebar, H)), (x, OY))
    if OY:  # tarik baris paling atas dan bawah
        for y, src in ((0, OY), (OY + H, OY + H - 1)):
            tinggi = OY if y == 0 else CH_LAYAR - OY - H
            full.blit(pygame.transform.scale(full.subsurface((0, src, CW, 1)), (CW, tinggi)), (0, y))
    return full


# Pakai gambar jika ada, kalau tidak gambar latarnya dibuat lewat kode
def load_backgrounds(progress=None):
    for idx, era in enumerate(ERAS):
        if progress:
            progress(idx / (N + 1))
        img = load_bg(idx)
        if img is not None:
            BG[idx] = img
            USE_IMG[idx] = True
            continue

        surf = pygame.Surface((W, H))
        gradient(surf, *era["sky"])
        rnd = random.Random(era["scene"])
        if era["scene"] in (0, 2, 5, 6): 
            for _ in range(60):
                pygame.draw.circle(surf, (255, 255, 255), (rnd.randint(0, W), rnd.randint(0, 260)), 1)
        SCENES[era["scene"]](surf)
        BG[idx] = perluas(surf)
    if progress:
        progress(N / (N + 1))
    EXTRA_BG["title"] = load_image("awal")


# Animasi latar: api, kapal dan ombak, bendera
def animate_scene(scene, t):
    if scene == 0:  
        for i in range(7):
            r = 16 - i * 2 + math.sin(t * 12 + i) * 3
            col = (255, 80 + i * 25, 20)
            pygame.draw.circle(screen, col, (int(150 + math.sin(t * 9 + i) * 4), int(560 - i * 5)), max(2, int(r)))
    elif scene == 3:  
        bob = math.sin(t * 1.6) * 6
        by = 470 + bob
        pygame.draw.polygon(screen, (110, 70, 40), [(370, by), (650, by), (605, by + 55), (415, by + 55)])
        pygame.draw.rect(screen, (80, 50, 30), (505, by - 200, 8, 205))
        pygame.draw.polygon(screen, (245, 235, 205), [(512, by - 190), (512, by - 40), (610, by - 40)])
        pygame.draw.polygon(screen, (245, 235, 205), [(500, by - 170), (500, by - 40), (410, by - 40)])
        pygame.draw.polygon(screen, (200, 30, 40), [(513, by - 200), (550, by - 190), (513, by - 180)])
        for k, col in enumerate(((40, 110, 185), (55, 130, 205), (75, 150, 220))):
            pts = [(x, OY + 520 + k * 38 + math.sin((x - OX) * 0.03 + t * 2 + k) * 6)
                   for x in range(0, CW + 10, 10)]
            pts += [(CW, CH_LAYAR), (0, CH_LAYAR)]
            pygame.draw.polygon(canvas, col, pts)
    elif scene == 5:  
        for i in range(34):
            off = math.sin(i * 0.33 - t * 4.5) * 7 * (i / 34)
            x = 424 + i * 7
            pygame.draw.rect(screen, (225, 30, 40), (x, 190 + off, 8, 42))
            pygame.draw.rect(screen, (250, 250, 250), (x, 232 + off, 8, 42))


# 15. Efek konfeti saat jawaban benar atau menang
class Particle:
    def __init__(self, x, y, color):
        ang = random.uniform(0, math.tau)
        sp = random.uniform(80, 380)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * sp, math.sin(ang) * sp - 120
        self.life = random.uniform(0.8, 1.6)
        self.color = color

    def update(self, dt):
        self.vy += 500 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def draw(self):
        pygame.draw.rect(screen, self.color, (int(self.x), int(self.y), 6, 6))


CONFETTI = [(255, 90, 90), (255, 210, 80), (90, 220, 130), (100, 180, 255), (255, 130, 230)]


# 16. Posisi tombol dan kotak di layar
MENU_STATES = ("nick", "pilih", "home", "mode", "map", "final")

HOME_PLAY = pygame.Rect(W // 2 - 160, 305, 320, 62)
HOME_SWITCH = pygame.Rect(W // 2 - 160, 388, 320, 62)
HOME_EXIT = pygame.Rect(W // 2 - 160, 471, 320, 62)
NICK_BOX = pygame.Rect(W // 2 - 250, 250, 500, 70)
NICK_OK = pygame.Rect(W // 2 - 150, 350, 300, 58)
PILIH_LANJUT = pygame.Rect(W // 2 - 330, 450, 310, 62)
PILIH_ULANG = pygame.Rect(W // 2 + 20, 450, 310, 62)
MODE_RECTS = [pygame.Rect(50 + i * 310, 170, 280, 330) for i in range(3)]
BACK_BTN = pygame.Rect(20, 20, 150, 44)
START_BTN = pygame.Rect(W // 2 - 170, 585, 340, 56)
CONT_BTN = pygame.Rect(W // 2 - 280, 540, 270, 56)
RETRY_BTN = pygame.Rect(W // 2 + 10, 540, 270, 56)
OPT_RECTS = [pygame.Rect(60 + (i % 2) * 450, 320 + (i // 2) * 105, 430, 90) for i in range(4)]
Q_BOX = pygame.Rect(60, 70, W - 120, 195)
FB_BOX = pygame.Rect(60, 530, W - 120, 142)
OPT_TEXT_W = OPT_RECTS[0].w - 80
Q_TEXT_W = Q_BOX.w - 70
EXP_TEXT_W = FB_BOX.w - 40


# Cari ukuran font agar semua teks soal muat di kotaknya
def font_seragam(teks, awal, maxw, maxh, jarak, garis, **gaya):
    for size in range(awal, 11, -1):
        font = make_font(size, **gaya)
        lh = font.get_linesize() + jarak
        if all(len(wrap(s, font, maxw)) * lh <= maxh
               and all(font.size(w)[0] <= maxw for w in str(s).split()) for s in teks):
            break
    OUTLINE[id(font)] = garis
    return font


_SEMUA = [q for m in MODES for era in m["soal"] for q in era]
F_Q = font_seragam([q[0] for q in _SEMUA], 26, Q_TEXT_W, Q_BOX.h - 20, 4, 2)
F_OPT = font_seragam([p for q in _SEMUA for p in q[1]], 22, OPT_TEXT_W, OPT_RECTS[0].h - 10, 2, 2)
F_EXP = font_seragam([q[2] for q in _SEMUA], 20, EXP_TEXT_W, FB_BOX.h - 50, 1, 1,
                     display=False, bold=False)

NODES = [(int(110 + i * (W - 220) / (N - 1)), int(350 + math.sin(i * 1.15) * 70)) for i in range(N)]
WARP_DUR = 2.0
WARP_LINES = [(random.uniform(0, math.tau), random.uniform(0.6, 1.4), random.random()) for _ in range(150)]
STARS = [[random.randint(0, W), random.randint(0, H), random.uniform(0.3, 2.0)] for _ in range(130)]


# 17. Progres tiap pemain disimpan di progres.json
PROGRES_FILE = os.path.join(BASE_DIR, "progres.json")


def progres_kosong():
    return [dict(unlocked=0, stars=[0] * N, best=[0] * N) for _ in MODES]


def _baca_pg(d):
    pg = dict(unlocked=0, stars=[0] * N, best=[0] * N)
    if not isinstance(d, dict):
        return pg
    stars, best = d.get("stars"), d.get("best")
    if (isinstance(stars, list) and isinstance(best, list) and len(stars) == N and len(best) == N
            and all(isinstance(v, int) for v in stars + best)):
        pg["stars"] = [max(0, min(MAX_LIVES, v)) for v in stars]
        pg["best"] = [max(0, v) for v in best]
        u = d.get("unlocked", 0)
        pg["unlocked"] = max(0, min(N - 1, u)) if isinstance(u, int) else 0
    return pg


# Membaca data pemain
def muat_db():

    db = {}
    try:
        with open(PROGRES_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return db
    pemain = data.get("pemain") if isinstance(data, dict) else None
    if not isinstance(pemain, dict):
        return db
    for key, d in pemain.items():
        if not isinstance(d, dict):
            continue
        nama = " ".join(str(d.get("nama", key)).split())[:MAX_NICK] or key
        db[key] = dict(nama=nama, progres=[_baca_pg(d.get(mode["key"])) for mode in MODES])
    return db


# Menyimpan data pemain
def simpan_db(db):

    data = {"pemain": {}}
    for key, p in db.items():
        item = {"nama": p["nama"]}
        for mode, pg in zip(MODES, p["progres"]):
            item[mode["key"]] = pg
        data["pemain"][key] = item
    try:
        with open(PROGRES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as ex:
        print("Gagal menyimpan progres:", ex)


def quit_game():
    pygame.quit()
    sys.exit()


# 18. INTI GAME. Alur layar (state):
# nick -> pilih (jika punya progres) -> home -> mode -> map -> warp -> intro
# -> quiz <-> feedback -> result -> map, atau final jika semua era tamat
class Game:
    def __init__(self):
        self.mode_i = 0  
        self.db = muat_db()
        self.nick_key = None  
        self.player = ""  
        self.input_text = ""
        self.nick_msg = ""
        self.progress = progres_kosong()
        self.cur = 0
        self.t = 0.0
        self.warp_t = 0.0
        self.parts = []
        self.qi = self.correct = self.era_score = 0
        self.lives = MAX_LIVES
        self.order = list(range(Q_PER_ERA))
        self.opts, self.ans, self.chosen = [], 0, None
        self.time_left = 20
        self.last_tick = -1
        self.flash_t = 0.0
        self.gained = 0
        self.passed = False
        self.set_state("nick")

    @property
    def mode(self):
        return MODES[self.mode_i]

    @property
    def pg(self):
        return self.progress[self.mode_i]


    def to_nick(self):
        self.input_text = ""
        self.nick_msg = ""
        self.set_state("nick")

    # Masuk dengan nickname; dibuatkan data baru jika belum ada
    def login(self, name):
        key = name.lower()
        if key not in self.db:
            self.db[key] = dict(nama=name, progres=progres_kosong())
        self.nick_key = key
        self.player = self.db[key]["nama"]
        self.progress = self.db[key]["progres"]

    def has_progress(self):
        return any(s > 0 for pg in self.progress for s in pg["stars"])

    # Hapus progres pemain (Mulai Baru)
    def reset_player(self):
        self.db[self.nick_key]["progres"] = progres_kosong()
        self.progress = self.db[self.nick_key]["progres"]
        simpan_db(self.db)

    def submit_nick(self):
        name = " ".join(self.input_text.split())[:MAX_NICK]
        if not name:
            self.nick_msg = "Nickname tidak boleh kosong"
            return
        Snd.play("click")
        self.nick_msg = ""
        self.login(name)
        self.set_state("pilih" if self.has_progress() else "home")

    # Menangani ketikan nickname
    def nick_input(self, e):
        if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.submit_nick()
        elif e.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
            self.nick_msg = ""
        elif e.key == pygame.K_ESCAPE:
            if self.nick_key:  
                Snd.play("click")
                self.set_state("home")
            else:
                quit_game()
        elif e.unicode and e.unicode.isprintable() and len(self.input_text) < MAX_NICK:
            if e.unicode == " " and not self.input_text:
                return  
            self.input_text += e.unicode
            self.nick_msg = ""


    # Pindah layar sekaligus mengganti musik
    def set_state(self, s):
        self.state = s
        if s == "warp":
            Snd.music(None)
        else:
            Snd.music("menu" if s in MENU_STATES else f"era{self.cur}")
        if s == "warp":
            Snd.play("warp")

    def select_mode(self, i):
        self.mode_i = i
        self.set_state("map")

    # Mulai era: tampilkan animasi mesin waktu dulu
    def start_era(self, i):
        self.cur = i
        self.warp_t = 0.0
        self.set_state("warp")

    # Reset skor dan nyawa, lalu acak urutan soal
    def begin_quiz(self):
        self.qi = self.correct = self.era_score = 0
        self.lives = MAX_LIVES
        self.order = random.sample(range(Q_PER_ERA), Q_PER_ERA)
        self.load_question()

    def question(self):
        return self.mode["soal"][self.cur][self.order[self.qi]]

    # Ambil soal dan acak pilihan (di soal.json, pilihan pertama = jawaban benar)
    def load_question(self):
        q = self.question()
        opts = list(q[1])
        right = opts[0]
        random.shuffle(opts)
        self.opts, self.ans = opts, opts.index(right)
        self.chosen = None
        self.time_left = self.mode["waktu"]
        self.last_tick = self.mode["waktu"]
        self.set_state("quiz")

    # Cek jawaban: benar dapat 100 + sisa detik x 5, salah nyawa berkurang
    def answer(self, i):
        self.chosen = i if i is not None else -1
        self.gained = 0
        if i == self.ans:
            self.correct += 1
            self.gained = 100 + int(self.time_left) * 5
            self.era_score += self.gained
            self.burst(W // 2, 200, 45)
            Snd.play("correct")
        else:
            self.lives -= 1
            self.flash_t = 0.35
            Snd.play("wrong")
        self.set_state("feedback")

    # Lanjut soal; jika nyawa habis gagal, jika 5 soal selesai buka era berikutnya
    def advance(self):
        if self.lives <= 0:  
            self.passed = False
            Snd.play("lose")
            self.set_state("result")
            return
        self.qi += 1
        if self.qi < Q_PER_ERA:
            self.load_question()
            return
        self.passed = True
        pg = self.pg
        pg["stars"][self.cur] = max(pg["stars"][self.cur], self.lives)
        pg["best"][self.cur] = max(pg["best"][self.cur], self.era_score)
        pg["unlocked"] = max(pg["unlocked"], min(self.cur + 1, N - 1))
        simpan_db(self.db)  # simpan ke progres.json setiap era selesai
        self.burst(W // 2, 250, 90)
        Snd.play(f"win{self.lives}")
        self.set_state("result")

    # Dari hasil menuju peta atau layar tamat
    def leave_result(self):
        if self.passed and self.cur == N - 1 and all(s > 0 for s in self.pg["stars"]):
            self.burst(W // 2, 220, 120)
            self.set_state("final")
        else:
            self.set_state("map")

    def burst(self, x, y, n):
        self.parts += [Particle(x, y, random.choice(CONFETTI)) for _ in range(n)]

    def total(self, mi=None):
        return sum(self.progress[self.mode_i if mi is None else mi]["best"])


    # Dijalankan tiap frame: animasi, waktu mundur, perpindahan otomatis
    def update(self, dt):
        self.t += dt
        self.flash_t = max(0.0, self.flash_t - dt)
        for s in STARS:
            s[1] += s[2] * 25 * dt
            if s[1] > H:
                s[0], s[1] = random.randint(0, W), 0
        for p in self.parts[:]:
            p.update(dt)
            if p.life <= 0:
                self.parts.remove(p)
        if self.state == "warp":
            self.warp_t += dt
            if self.warp_t >= WARP_DUR:
                self.set_state("intro")
        elif self.state == "quiz":
            self.time_left -= dt
            sec = int(self.time_left)
            if 0 < self.time_left <= 5 and sec != self.last_tick:
                self.last_tick = sec
                Snd.play("tick")
            if self.time_left <= 0:
                self.answer(None)


    def space_bg(self):

        img = EXTRA_BG.get("title")
        if img is not None:
            canvas.blit(img, (0, 0))
            return

        canvas.fill((6, 8, 26))
        for x, y, sp in STARS:
            c = int(90 + sp * 80)
            pygame.draw.circle(canvas, (c, c, c), (int(x * CW / W), int(y * CH_LAYAR / H)), 1 if sp < 1.2 else 2)

    # Menggambar layar sesuai state saat ini
    def draw(self):
        st = self.state
        if st in ("intro", "quiz", "feedback", "result"):
            canvas.blit(BG[self.cur], (0, 0))
            if not USE_IMG[self.cur]: 
                animate_scene(ERAS[self.cur]["scene"], self.t)
        elif st == "warp":
            self.draw_warp()
        else:
            self.space_bg()
        if st == "nick":
            self.draw_nick()
        elif st == "pilih":
            self.draw_pilih()
        elif st == "home":
            self.draw_home()
        elif st == "mode":
            self.draw_mode()
        elif st == "map":
            self.draw_map()
        elif st == "intro":
            self.draw_intro()
        elif st in ("quiz", "feedback"):
            self.draw_quiz()
        elif st == "result":
            self.draw_result()
        elif st == "final":
            self.draw_final()
        for p in self.parts:
            p.draw()
        if st not in ("quiz", "feedback", "warp", "nick"):
            hint = F_XS.render(Snd.hint(), True, (170, 180, 210))
            canvas.blit(hint, (CW - 12 - hint.get_width(), CH_LAYAR - 24))
        if self.flash_t > 0:
            fl = pygame.Surface((CW, CH_LAYAR))
            fl.fill((255, 40, 40))
            fl.set_alpha(int(110 * self.flash_t / 0.35))
            canvas.blit(fl, (0, 0))

    def draw_warp(self):
        p = self.warp_t / WARP_DUR
        canvas.fill((0, 0, 10))
        cx, cy = CW // 2, CH_LAYAR // 2
        for a, sp, off in WARP_LINES:
            d = (p * sp * 3 + off) % 1.0
            r1 = d * d * 900
            r2 = r1 + 20 + d * 170
            c = int(80 + 175 * d)
            pygame.draw.line(canvas, (c, c, 255), (cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                             (cx + math.cos(a) * r2, cy + math.sin(a) * r2), 1 + int(d * 3))
        era = ERAS[self.cur]
        s = era["label"]
        if p < 0.75:
            s = "".join(random.choice("0123456789") if ch.isdigit() and random.random() > p / 0.75 else ch for ch in s)
        cx, cy = W // 2, H // 2  # teks memakai koordinat area game
        text(screen, "MENUJU TAHUN...", F_M, (180, 200, 255), (cx, cy - 70), True)
        text(screen, s, F_TITLE, (255, 255, 255), (cx, cy), True)
        text(screen, era["name"], F_M, (255, 230, 120), (cx, cy + 60), True)
        if p > 0.88:
            flash = pygame.Surface((CW, CH_LAYAR))
            flash.fill((255, 255, 255))
            flash.set_alpha(int((p - 0.88) / 0.12 * 255))
            canvas.blit(flash, (0, 0))


    def draw_nick(self):
        fancy_text(screen, "NICKNAME", F_TITLE, (W // 2, 130), self.t, RAINBOW)
        text(screen, "Ketik nama panggilanmu, lalu tekan ENTER", F_S, (255, 255, 255), (W // 2, 205), True)
        panel(screen, NICK_BOX, (14, 18, 48, 235), (110, 220, 255), 16, 3)
        if self.input_text:
            r = text(screen, self.input_text, F_H, (255, 255, 255), NICK_BOX.center, True)
            cx = r.right + 4
        else:
            r = text(screen, "ketik di sini...", F_S, (150, 160, 190), NICK_BOX.center, True)
            cx = r.left - 8  
        if int(self.t * 2) % 2 == 0:  
            pygame.draw.rect(screen, (255, 255, 255), (cx, NICK_BOX.y + 14, 3, NICK_BOX.h - 28))
        text(screen, f"{len(self.input_text)}/{MAX_NICK}", F_XS, (170, 180, 210),
             (NICK_BOX.right - 30, NICK_BOX.bottom + 14), True)
        mx, my = pygame.mouse.get_pos()
        button(screen, NICK_OK, "LANJUT (ENTER)", NICK_OK.collidepoint(mx, my), MAIN_BTN_COLOR)
        if self.nick_msg:
            text(screen, self.nick_msg, F_S, (255, 120, 130), (W // 2, 440), True)
        if self.db:
            names = [p["nama"] for p in self.db.values()]
            shown = ", ".join(names[:8]) + (", ..." if len(names) > 8 else "")
            text(screen, "Pemain tersimpan:", F_S, (255, 230, 120), (W // 2, 490), True)
            para(screen, shown, F_S, (225, 230, 245), W // 2, 520, 760, 26, center=True)
        text(screen, "ESC: kembali" if self.nick_key else "ESC: keluar", F_XS, (190, 200, 225),
             (W // 2, 630), True)


    def draw_pilih(self):
        panel(screen, (120, 90, W - 240, 510))
        text(screen, f"Halo, {self.player}!", F_H, (255, 255, 255), (W // 2, 145), True)
        text(screen, "Kamu sudah punya progres tersimpan:", F_S, (255, 230, 120), (W // 2, 200), True)
        y = 270
        for m, pg in zip(MODES, self.progress):
            done = sum(1 for s in pg["stars"] if s > 0)
            text(screen, f"{m['name']}:  {done}/{N} era  |  {sum(pg['stars'])} bintang  |  skor {sum(pg['best'])}",
                 F_M, m["color"], (W // 2, y), True)
            y += 55
        mx, my = pygame.mouse.get_pos()
        button(screen, PILIH_LANJUT, "LANJUT (1)", PILIH_LANJUT.collidepoint(mx, my), (40, 130, 70))
        button(screen, PILIH_ULANG, "MULAI BARU (2)", PILIH_ULANG.collidepoint(mx, my), (170, 70, 60))
        text(screen, "Mulai dari awal akan menghapus semua progres nickname ini", F_S, (255, 160, 140),
             (W // 2, 555), True)
        text(screen, "1 / SPASI: lanjut   |   2: mulai dari awal   |   ESC: ganti nickname", F_XS,
             (190, 200, 225), (W // 2, 625), True)


    def draw_home(self):
        fancy_text(screen, JUDUL_GAME, F_LOGO, (W // 2, 135), self.t, RAINBOW)
        text(screen, "Naiki mesin waktu dan jelajahi 7 era sejarah bangsa!", F_S, (255, 255, 255),
             (W // 2, 220), True)
        text(screen, f"Pemain: {self.player}", F_M, (255, 230, 120), (W // 2, 258), True)
        mx, my = pygame.mouse.get_pos()
        button(screen, HOME_PLAY, "MAIN", HOME_PLAY.collidepoint(mx, my), MAIN_BTN_COLOR)
        button(screen, HOME_SWITCH, "GANTI PEMAIN", HOME_SWITCH.collidepoint(mx, my), SWITCH_BTN_COLOR)
        button(screen, HOME_EXIT, "KELUAR", HOME_EXIT.collidepoint(mx, my), EXIT_BTN_COLOR)
        text(screen, "SPASI: main  |  G: ganti pemain  |  ESC: keluar", F_XS, (190, 200, 225),
             (W // 2, 575), True)

    def draw_mode(self):
        text(screen, "PILIH TINGKAT KESULITAN", F_H, (110, 220, 255), (W // 2, 70), True)
        text(screen, "Klik kartu atau tekan angka 1-3", F_S, (190, 200, 225), (W // 2, 112), True)
        mx, my = pygame.mouse.get_pos()
        for i, (m, r) in enumerate(zip(MODES, MODE_RECTS)):
            hover = r.collidepoint(mx, my)
            fill = (*mix((10, 12, 35), m["color"], 0.42 if hover else 0.28), 235 if hover else 215)
            panel(screen, r, fill, m["color"], 18, 4 if hover else 2)
            text(screen, str(i + 1), F_H, m["color"], (r.centerx, r.y + 45), True)
            text(screen, m["name"], F_H, (255, 255, 255), (r.centerx, r.y + 100), True)
            para(screen, m["desc"], F_S, (225, 230, 245), r.centerx, r.y + 150, r.w - 40, 26, center=True)
            text(screen, f"{m['waktu']} detik per soal", F_XS, (255, 230, 120), (r.centerx, r.y + 225), True)
            pg = self.progress[i]
            done = sum(1 for s in pg["stars"] if s > 0)
            text(screen, f"Era selesai: {done}/{N}", F_S, (255, 255, 255), (r.centerx, r.y + 265), True)
            text(screen, f"Bintang: {sum(pg['stars'])}/{N * 3}  |  Skor: {sum(pg['best'])}", F_XS,
                 (190, 200, 225), (r.centerx, r.y + 298), True)
        button(screen, BACK_BTN, "< Kembali", BACK_BTN.collidepoint(mx, my), (60, 70, 120))


    def node_hover(self):
        mx, my = pygame.mouse.get_pos()
        for i, (x, y) in enumerate(NODES):
            if (mx - x) ** 2 + (my - y) ** 2 <= 38 ** 2:
                return i
        return None

    def draw_map(self):
        pg = self.pg
        text(screen, "PETA WAKTU", F_H, (110, 220, 255), (W // 2, 50), True)
        text(screen, f"Mode {self.mode['name']}  |  Klik era atau tekan angka 1-7", F_S,
             self.mode["color"], (W // 2, 90), True)
        text(screen, f"Skor total: {self.total()}", F_M, (255, 255, 255), (W - 140, 42), True)
        mx, my = pygame.mouse.get_pos()
        button(screen, BACK_BTN, "< Kembali", BACK_BTN.collidepoint(mx, my), (60, 70, 120))
        for i in range(N - 1):
            col = (110, 220, 255) if i < pg["unlocked"] else (60, 70, 100)
            pygame.draw.line(screen, col, NODES[i], NODES[i + 1], 5)
        hov = self.node_hover()
        for i, (x, y) in enumerate(NODES):
            open_ = i <= pg["unlocked"]
            done = pg["stars"][i] > 0
            if i == pg["unlocked"] and not done:
                pulse = 40 + int(math.sin(self.t * 4) * 6)
                pygame.draw.circle(screen, (255, 230, 120), (x, y), pulse, 3)
            col = ERA_COLORS[i] if open_ else (55, 60, 85)  # tiap era punya warna sendiri
            if hov == i:
                col = tuple(min(255, c + 40) for c in col)
            pygame.draw.circle(screen, shade(col, 0.55), (x, y + 4), 32)
            pygame.draw.circle(screen, col, (x, y), 32)
            if open_:
                pygame.draw.circle(screen, mix(col, (255, 255, 255), 0.25), (x - 7, y - 9), 11)
            ring = (255, 215, 60) if done else ((255, 255, 255) if open_ else (110, 115, 140))
            pygame.draw.circle(screen, ring, (x, y), 32, 4 if done else 3)
            text(screen, str(i + 1) if open_ else "?", F_M, (255, 255, 255), (x, y), True)
            for k in range(3):
                draw_star(screen, x - 24 + k * 24, y + 56, 9,
                          (255, 215, 60) if k < pg["stars"][i] else (70, 75, 100))
        panel(screen, (140, 520, W - 280, 110))
        if hov is not None and hov <= pg["unlocked"]:
            e = ERAS[hov]
            text(screen, e["name"], F_H, (255, 255, 255), (W // 2, 560), True)
            text(screen, f"{e['label']}   |   Skor terbaik: {pg['best'][hov]}", F_S, (255, 230, 120),
                 (W // 2, 605), True)
        elif hov is not None:
            text(screen, "Era terkunci", F_H, (170, 175, 200), (W // 2, 560), True)
            text(screen, "Selesaikan era sebelumnya dulu", F_S, (190, 200, 225), (W // 2, 605), True)
        else:
            text(screen, "Arahkan mouse ke sebuah era", F_M, (190, 200, 225), (W // 2, 575), True)

    def draw_intro(self):
        e = ERAS[self.cur]
        panel(screen, (80, 70, W - 160, 470), border=ERA_COLORS[self.cur], bw=3)
        text(screen, "Kamu tiba di...", F_S, (190, 200, 225), (W // 2, 105), True)
        text(screen, e["name"], F_H, (255, 255, 255), (W // 2, 150), True)
        text(screen, e["label"], F_M, (255, 230, 120), (W // 2, 195), True)
        y = 240
        for line in e["intro"]:
            text(screen, "•", F_M, ERA_COLORS[self.cur], (125, y))
            y = para(screen, line, F_S, (240, 240, 250), 155, y + 2, W - 340, 28) + 22
        text(screen, "Aturan: 3 nyawa per era. Salah = -1 nyawa. Nyawa habis = ulang era dari awal.", F_S,
             (255, 200, 120), (W // 2, 505), True)
        mx, my = pygame.mouse.get_pos()
        button(screen, START_BTN, "Mulai Misi (SPASI)", START_BTN.collidepoint(mx, my), (40, 130, 70))

    def draw_quiz(self):
        e = ERAS[self.cur]
        fb = self.state == "feedback"
        text(screen, f"{e['name']}  |  Mode {self.mode['name']}", F_S, (200, 215, 255), (W // 2, 18), True)
        text(screen, f"Soal {self.qi + 1}/{Q_PER_ERA}   |   Skor {self.era_score}", F_M, (255, 230, 120),
             (W // 2, 46), True)
        draw_lives(screen, self.lives, W - 60, 34)
        panel(screen, Q_BOX, border=ERA_COLORS[self.cur], bw=3)
        q = self.question()
        lh = F_Q.get_linesize() + 4
        qy = Q_BOX.centery - (len(wrap(q[0], F_Q, Q_TEXT_W)) - 1) * lh // 2 
        para(screen, q[0], F_Q, (255, 255, 255), W // 2, qy, Q_TEXT_W, lh, center=True)
        frac = max(self.time_left, 0) / self.mode["waktu"]
        pygame.draw.rect(screen, (30, 30, 60), (60, 282, W - 120, 14), border_radius=7)
        col = (90, 220, 120) if frac > 0.5 else (255, 210, 70) if frac > 0.25 else (255, 90, 90)
        if not fb:
            pygame.draw.rect(screen, col, (60, 282, int((W - 120) * frac), 14), border_radius=7)
        mx, my = pygame.mouse.get_pos()
        for i, r in enumerate(OPT_RECTS):
            oc = OPT_COLORS[i] 
            base = mix((14, 18, 48), oc, 0.35)
            border, badge = oc, oc
            if fb:
                if i == self.ans:
                    base, border, badge = (25, 125, 65), (140, 255, 170), (60, 200, 110)
                elif i == self.chosen:
                    base, border, badge = (150, 40, 55), (255, 140, 150), (220, 70, 90)
                else:
                    base, border, badge = (28, 30, 55), mix((28, 30, 55), oc, 0.3), (70, 72, 100)
            elif r.collidepoint(mx, my):
                base = mix((14, 18, 48), oc, 0.6)
            pygame.draw.rect(screen, base, r, border_radius=14)
            pygame.draw.rect(screen, border, r, 3, border_radius=14)
            pygame.draw.circle(screen, badge, (r.x + 30, r.centery), 22)
            pygame.draw.circle(screen, (255, 255, 255), (r.x + 30, r.centery), 22, 2)
            text(screen, str(i + 1), F_M, (255, 255, 255), (r.x + 30, r.centery), True)
            lines = wrap(self.opts[i], F_OPT, OPT_TEXT_W)
            lh = F_OPT.get_linesize() + 2
            yy = r.centery - len(lines) * lh // 2
            for ln in lines:
                text(screen, ln, F_OPT, (255, 255, 255), (r.x + 62, yy))
                yy += lh
        if fb:
            panel(screen, FB_BOX, (10, 12, 35, 225))
            if self.chosen == self.ans:
                head, hc = f"BENAR!  +{self.gained} poin", (110, 255, 150)
            elif self.chosen == -1:
                head, hc = "Waktu habis!  Nyawa -1", (255, 170, 90)
            else:
                head, hc = "Kurang tepat.  Nyawa -1", (255, 110, 120)
            if self.lives <= 0:
                head += "   (NYAWA HABIS)"
            text(screen, head, F_M, hc, (FB_BOX.x + 20, FB_BOX.y + 8))
            para(screen, q[2], F_EXP, (235, 235, 250), FB_BOX.x + 20, FB_BOX.y + 44, EXP_TEXT_W,
                 F_EXP.get_linesize() + 1)
            hint = F_XS.render("SPASI / klik: lanjut", True, (170, 180, 210))
            screen.blit(hint, (FB_BOX.right - 20 - hint.get_width(), FB_BOX.y + 12))

    def draw_result(self):
        panel(screen, (140, 70, W - 280, 440), border=ERA_COLORS[self.cur], bw=3)
        if self.passed:
            text(screen, "MISI SELESAI!", F_H, (110, 255, 150), (W // 2, 120), True)
        else:
            text(screen, "NYAWA HABIS!", F_H, (255, 110, 120), (W // 2, 120), True)
        text(screen, ERAS[self.cur]["name"], F_M, (255, 255, 255), (W // 2, 170), True)
        got = self.lives if self.passed else 0
        for k in range(3):
            draw_star(screen, W // 2 - 80 + k * 80, 260, 32 if k < got else 28,
                      (255, 215, 60) if k < got else (70, 75, 100), (255, 255, 255))
        if self.passed:
            text(screen, f"Nyawa tersisa: {self.lives}   |   Benar: {self.correct}/{Q_PER_ERA}", F_M,
                 (255, 255, 255), (W // 2, 340), True)
            text(screen, f"Skor era ini: {self.era_score}", F_M, (255, 230, 120), (W // 2, 385), True)
            msg = "Era berikutnya terbuka!" if self.cur < N - 1 else "Kamu menyelesaikan semua era!"
            text(screen, msg, F_S, (200, 210, 235), (W // 2, 440), True)
        else:
            text(screen, f"Kamu baru menjawab benar {self.correct} soal", F_M, (255, 255, 255), (W // 2, 340), True)
            text(screen, "Kamu harus mengulang era ini dari awal.", F_M, (255, 230, 120), (W // 2, 385), True)
            text(screen, "Era berikutnya masih terkunci sampai era ini selesai.", F_S, (200, 210, 235),
                 (W // 2, 440), True)
        mx, my = pygame.mouse.get_pos()
        if self.passed:
            button(screen, CONT_BTN, "Ke Peta (SPASI)", CONT_BTN.collidepoint(mx, my), (40, 90, 200))
            button(screen, RETRY_BTN, "Main Lagi (R)", RETRY_BTN.collidepoint(mx, my), (150, 90, 40))
        else:
            button(screen, CONT_BTN, "Ke Peta (P)", CONT_BTN.collidepoint(mx, my), (60, 70, 120))
            button(screen, RETRY_BTN, "Ulangi (SPASI)", RETRY_BTN.collidepoint(mx, my), (170, 70, 60))

    def draw_final(self):
        stars = self.pg["stars"]
        total_stars = sum(stars)
        rank = ("Sejarawan Legendaris" if total_stars >= 19
                else "Profesor Sejarah" if total_stars >= 14 else "Penjelajah Waktu")
        panel(screen, (100, 90, W - 200, 480))
        fancy_text(screen, "SELAMAT!", F_TITLE, (W // 2, 150), self.t, RAINBOW)
        text(screen, f"Mode {self.mode['name']} tamat!", F_M, self.mode["color"], (W // 2, 195), True)
        text(screen, "Kamu telah menjelajahi seluruh sejarah Indonesia", F_M, (255, 255, 255), (W // 2, 235), True)
        text(screen, f"Gelar: {rank}", F_H, (110, 220, 255), (W // 2, 295), True)
        text(screen, f"Skor total: {self.total()}   |   Bintang: {total_stars}/{N * 3}", F_M,
             (255, 255, 255), (W // 2, 352), True)

        perfect = sum(1 for s in stars if s == 3)
        for i in range(N):
            draw_star(screen, W // 2 - 150 + i * 50, 430, 18,
                      (255, 215, 60) if i < perfect else (90, 95, 125))
        text(screen, f"Era dengan 3 bintang: {perfect}/{N}", F_S, (200, 210, 235), (W // 2, 480), True)
        text(screen, "Klik atau tekan SPASI untuk kembali ke peta (perbaiki bintangmu!)", F_S,
             (190, 200, 225), (W // 2, 540), True)


# 19. Layar loading
def splash(msg, frac=None):
    for ev in pygame.event.get():  
        if ev.type == pygame.QUIT:
            quit_game()
    canvas.fill((6, 8, 26))
    text(screen, msg, F_M, (255, 255, 255), (W // 2, H // 2 - 24), True)
    if frac is not None:
        pygame.draw.rect(screen, (40, 50, 90), (W // 2 - 200, H // 2 + 16, 400, 16), border_radius=8)
        pygame.draw.rect(screen, (110, 220, 255), (W // 2 - 200, H // 2 + 16, int(400 * frac), 16), border_radius=8)
    present()


# 20. PROGRAM UTAMA: muat gambar dan suara, lalu masuk game loop
def main():
    log("memuat gambar...")
    splash("Memuat gambar...", 0.0)
    load_backgrounds(lambda f: splash("Memuat gambar...", f))
    log("menyiapkan suara...")
    splash("Menyiapkan suara...", 0.0)
    Snd.build(lambda f: splash("Menyiapkan suara...", f))
    g = Game()
    log("siap! masuk loop game")
    # Game loop 60 FPS: baca input -> update -> gambar -> tampilkan
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                quit_game()
            # Input keyboard, aksinya tergantung layar yang aktif
            if e.type == pygame.KEYDOWN:
                if g.state == "nick":  
                    g.nick_input(e)
                elif e.key == pygame.K_ESCAPE:  
                    if g.state == "pilih":
                        g.to_nick()
                    elif g.state == "mode":
                        g.set_state("home")
                    elif g.state == "map":
                        g.set_state("mode")
                    else:
                        quit_game()
                elif e.key == pygame.K_m:
                    Snd.toggle_music()
                elif e.key == pygame.K_n:
                    Snd.toggle_sfx()
                elif g.state == "pilih":
                    if e.key in (pygame.K_1, pygame.K_SPACE, pygame.K_RETURN, pygame.K_l):
                        Snd.play("click")
                        g.set_state("home")
                    elif e.key in (pygame.K_2, pygame.K_r):
                        Snd.play("click")
                        g.reset_player()
                        g.set_state("home")
                elif g.state == "home" and e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    Snd.play("click")
                    g.set_state("mode")
                elif g.state == "home" and e.key == pygame.K_g:
                    Snd.play("click")
                    g.to_nick()
                elif g.state == "mode" and pygame.K_1 <= e.key <= pygame.K_3:
                    Snd.play("click")
                    g.select_mode(e.key - pygame.K_1)
                elif g.state == "map" and e.key == pygame.K_b:
                    g.set_state("mode")
                elif g.state == "map" and pygame.K_1 <= e.key <= pygame.K_7:
                    i = e.key - pygame.K_1
                    if i <= g.pg["unlocked"]:
                        Snd.play("click")
                        g.start_era(i)
                elif g.state == "intro" and e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    Snd.play("click")
                    g.begin_quiz()
                elif g.state == "quiz" and pygame.K_1 <= e.key <= pygame.K_4:
                    g.answer(e.key - pygame.K_1)
                elif g.state == "feedback" and e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    g.advance()
                elif g.state == "result":
                    if e.key == pygame.K_SPACE:
                        if g.passed:
                            g.leave_result()
                        else:
                            Snd.play("click")
                            g.begin_quiz()
                    elif e.key == pygame.K_r:
                        Snd.play("click")
                        g.begin_quiz()
                    elif e.key == pygame.K_p:
                        g.set_state("map")
                elif g.state == "final" and e.key == pygame.K_SPACE:
                    g.set_state("map")
            # Input klik mouse
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                pos = ke_game(*e.pos)
                if g.state == "nick":
                    if NICK_OK.collidepoint(pos):
                        g.submit_nick()
                elif g.state == "pilih":
                    if PILIH_LANJUT.collidepoint(pos):
                        Snd.play("click")
                        g.set_state("home")
                    elif PILIH_ULANG.collidepoint(pos):
                        Snd.play("click")
                        g.reset_player()
                        g.set_state("home")
                elif g.state == "home":
                    if HOME_PLAY.collidepoint(pos):
                        Snd.play("click")
                        g.set_state("mode")
                    elif HOME_SWITCH.collidepoint(pos):
                        Snd.play("click")
                        g.to_nick()
                    elif HOME_EXIT.collidepoint(pos):
                        quit_game()
                elif g.state == "mode":
                    if BACK_BTN.collidepoint(pos):
                        Snd.play("click")
                        g.set_state("home")
                    else:
                        for i, r in enumerate(MODE_RECTS):
                            if r.collidepoint(pos):
                                Snd.play("click")
                                g.select_mode(i)
                                break
                elif g.state == "map":
                    if BACK_BTN.collidepoint(pos):
                        Snd.play("click")
                        g.set_state("mode")
                    else:
                        i = g.node_hover()
                        if i is not None and i <= g.pg["unlocked"]:
                            Snd.play("click")
                            g.start_era(i)
                elif g.state == "intro" and START_BTN.collidepoint(pos):
                    Snd.play("click")
                    g.begin_quiz()
                elif g.state == "quiz":
                    for i, r in enumerate(OPT_RECTS):
                        if r.collidepoint(pos):
                            g.answer(i)
                            break
                elif g.state == "feedback":
                    g.advance()
                elif g.state == "result":
                    if CONT_BTN.collidepoint(pos):
                        if g.passed:
                            g.leave_result()
                        else:
                            g.set_state("map")
                    elif RETRY_BTN.collidepoint(pos):
                        Snd.play("click")
                        g.begin_quiz()
                elif g.state == "final":
                    g.set_state("map")
        # Perbarui logika dan tampilan
        g.update(dt)
        g.draw()
        present()


# Titik awal program
if __name__ == "__main__":
    main()