"""Merry Christmas 3D Tree - live window.   pip install pygame-ce moderngl numpy pillow
Esc = close, Space = pause, R = grow again"""
import math, os, sys
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import numpy as np, moderngl
from PIL import Image, ImageDraw, ImageFont

N_WORDS, TOP, BASE = 12000, 10.0, 0.7
rng = np.random.default_rng(7)

def radius(y): return 4.6 * np.clip((TOP - y) / (TOP - BASE), 0, 1) ** .9 + .12

# ---------------- tree made of 12,000 "Merry Christmas" ----------------
def build_words():
    """rows: start xyz, end xyz, colour rgb, birth time"""
    rows = []
    def add(p, q, col, born): rows.append((*p, *q, *(c/255 for c in col), born))
    greens = [(52,100,50),(72,122,62),(95,140,74),(128,150,95),(175,185,135)]
    for i in range(260):                                     # trunk
        y = rng.uniform(0, TOP - .5); a = rng.uniform(0, 6.283); r = .22*(1 - y/12)
        p = np.array([r*math.cos(a), y, r*math.sin(a)])
        add(p, p + [0, .55, 0], (105,88,55), y/TOP*2.0)
    nb, branches = 440, []
    for i in range(nb):                                      # branches
        y = BASE + (TOP - BASE - .2) * ((i + rng.random())/nb) ** 1.15
        a = i*2.39996 + rng.uniform(-.2, .2)
        L = radius(y) * rng.uniform(.82, 1.08)
        d = np.array([math.cos(a), 0, math.sin(a)])
        def pt(u, d=d, L=L, y=y): return d*(L*u) + np.array([0, y - .24*L*u*u + .048*L*u**4, 0])
        born = .1 + 4.4*((TOP - y)/TOP)**.9*.8 + rng.uniform(0, .5)
        k = max(3, int(L/.42))
        for j in range(k):
            add(pt(j/k), pt((j + 1.1)/k), greens[rng.integers(3)], born + j*.04)
        branches.append((pt, d, L, born))
    weight = np.array([b[2] for b in branches]); weight /= weight.sum()
    j = 0
    for n, i in enumerate(rng.choice(nb, N_WORDS - len(rows), p=weight)):   # needles
        pt, d, L, born = branches[i]
        side = np.array([-d[2], 0, d[0]]); j += 1
        u = rng.uniform(.15, 1.0)
        p = pt(u) + rng.normal(0, .05, 3)
        q = p + (d*.55 + side*(1 if j % 2 else -1)*.8 + [0, rng.uniform(-.35, .12), 0]) * rng.uniform(.3, .65) * (1.15 - u*.4)
        add(p, q, greens[rng.integers(5)], born + .25 + u*.5)
    return np.array(rows, "f4")

def text_image():
    f = None
    for name in ("georgiab.ttf", "timesbd.ttf", "Georgia Bold.ttf", "DejaVuSerif-Bold.ttf"):
        try: f = ImageFont.truetype(name, 96); break
        except OSError: pass
    f = f or ImageFont.load_default(96)
    x0, y0, x1, y1 = f.getbbox("Merry Christmas")
    im = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8), 0)
    ImageDraw.Draw(im).text((4 - x0, 4 - y0), "Merry Christmas", font=f, fill=255)
    return im

# ---------------- decorations ----------------
def surface(n, lo, d0, d1):
    u = rng.random(n)
    y = lo + (TOP - .5 - lo)*(1 - np.sqrt(1 - u*.995))
    a = rng.uniform(0, 6.283, n); r = radius(y)*rng.uniform(d0, d1, n)
    return np.stack([r*np.cos(a), y - .2*r, r*np.sin(a)], 1)

COLORS = np.array([(255,60,70),(255,170,30),(60,220,110),(50,180,255),(190,80,255),(255,235,200),(255,80,180)])/255

def sprites(pos, size, col, born, phase):
    n = len(pos)
    return np.column_stack([pos, np.broadcast_to(size, n), col, np.broadcast_to(born, n), phase]).astype("f4")

def build_sprites():
    lights = surface(1440, BASE, .75, 1.02); balls = surface(130, 1.0, .95, 1.07)
    L = sprites(lights, .065, COLORS[rng.integers(7, size=1440)], 5.8 + lights[:,1]/TOP*.6 + rng.uniform(0,.8,1440), rng.uniform(0,6.3,1440))
    B = sprites(balls, .15, COLORS[rng.integers(7, size=130)], 6.6 + rng.uniform(0,1.3,130), rng.uniform(0,6.3,130))
    snow = np.stack([rng.uniform(-14,14,1600), rng.uniform(0,16,1600), rng.uniform(-14,14,1600)], 1)
    S = sprites(snow, .035, np.full((1600,3), .85), 0, rng.uniform(0,6.3,1600))
    a, e = rng.uniform(0,6.283,900), rng.uniform(-.05,.9,900)
    sky = 90*np.stack([np.cos(e)*np.cos(a), np.sin(e), np.cos(e)*np.sin(a)], 1)
    K = sprites(sky, rng.uniform(.07,.2,900), np.full((900,3), .75), 0, rng.uniform(0,6.3,900))
    return L, B, S, K

def quad(tri, a, b, c, col, born):
    n = np.cross(b - a, c - a); n = n/(np.linalg.norm(n) + 1e-9)
    light = .55 + .45*abs(float(n @ np.array([.4,.75,.53])))
    for p in tri: yield (*p, *(np.minimum(col*light, 1)), born)

def build_gifts():
    out = []
    def box(c, w, h, d, ang, col, born):
        R = np.array([[math.cos(ang),0,-math.sin(ang)],[0,1,0],[math.sin(ang),0,math.cos(ang)]])
        v = [c + R @ np.array([x*w/2, y*h, z*d/2]) for x in (-1,1) for y in (0,1) for z in (-1,1)]
        for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)]:
            a,b,cc,dd = (v[i] for i in f)
            out.extend(quad((a,b,cc,a,cc,dd), a, b, cc, col, born))
    gold = np.array([1,.8,.35])
    for i in range(14):
        ang = i*6.283/14 + rng.uniform(-.1,.1); r = rng.uniform(3.2,4.6)
        c = np.array([r*math.cos(ang), 0, r*math.sin(ang)])
        w, h, turn = rng.uniform(.65,1.05), rng.uniform(.55,1.1), rng.uniform(0,3.14)
        col = COLORS[[0,4,2,6,1,3,0][i % 7]]*.75; born = 7.8 + i*.12
        box(c, w, h, w, turn, col, born)
        box(c, w*1.03, h*1.01, w*.16, turn, gold, born)      # ribbons
        box(c, w*.16, h*1.02, w*1.03, turn, gold, born)
        for s in (-1, 1):                                    # bow
            box(c + [0, h, 0], w*.34, w*.16, w*.14, turn + s*.7, gold, born)
    return np.array(out, "f4")

def build_star():
    c = np.array([0, TOP + .45, 0.])
    rim = [c + np.array([math.sin(i*math.pi/5), math.cos(i*math.pi/5), 0])*(.75 if i % 2 == 0 else .32) for i in range(10)]
    out = []
    for z in (-.22, .22):
        tip = c + [0, 0, z]
        for i in range(10):
            a, b = rim[i], rim[(i+1) % 10]
            shade = 1.0 if i % 2 == 0 else .8
            for p in (tip, a, b): out.append((*p, shade, .84*shade, .38*shade, 4.8))
    return np.array(out, "f4")

# ---------------- Santa ----------------
SANTA_FIRST, SANTA_EVERY, SANTA_LASTS = 11.0, 20.0, 9.0     # seconds

def santa_image(step):
    """sleigh, Santa and 4 reindeer flying to the right; step 0/1 moves the legs"""
    k = 2
    im = Image.new("L", (760*k, 170*k), 0); d = ImageDraw.Draw(im)
    def E(x, y, a, b): d.ellipse([(x-a)*k, (y-b)*k, (x+a)*k, (y+b)*k], fill=255)
    def Ln(pts, w): d.line([(x*k, y*k) for x, y in pts], fill=255, width=w*k, joint="curve")
    for j in range(4):
        x, y = 290 + j*120, 92 - j*6
        E(x, y, 30, 14); Ln([(x+22, y-5), (x+36, y-24)], 12); E(x+40, y-25, 13, 9)
        Ln([(x+38, y-32), (x+28, y-52), (x+18, y-57)], 3); Ln([(x+31, y-47), (x+34, y-58)], 3)
        Ln([(x+44, y-32), (x+52, y-52)], 3); Ln([(x-29, y-5), (x-38, y-14)], 6)
        sw = 16 if (step + j) % 2 == 0 else -12
        for lx, sign in ((-18, -1), (18, 1)):
            Ln([(x+lx, y+6), (x+lx+sign*sw*.4, y+22), (x+lx+sign*sw, y+36)], 5)
    d.polygon([(x*k, y*k) for x, y in [(50,70),(75,115),(185,115),(215,75),(195,70),(175,92),(105,92),(80,62)]], fill=255)
    Ln([(60,135),(195,135),(220,120),(218,108)], 6)
    for x in (90, 170): Ln([(x,113),(x,135)], 5)
    E(88, 66, 30, 30)                                   # sack
    E(148, 72, 23, 27); E(152, 41, 14, 14); E(162, 52, 11, 12)      # body, head, beard
    d.polygon([(x*k, y*k) for x, y in [(139,34),(166,32),(123,10)]], fill=255); E(122, 10, 7, 7)
    Ln([(155,66),(186,76)], 9)
    Ln([(186,76),(300,88),(420,82),(540,76),(665,70)], 2)          # reins
    return im.resize((760, 170), Image.LANCZOS)

SANTA_VS = """#version 330
in vec2 corner; out vec2 uv; uniform vec2 res, center, box;
void main(){ uv=vec2(corner.x, 1.0-corner.y); vec2 px=center+(corner-0.5)*box;
  gl_Position=vec4(px/res*2.0-1.0, 0, 1); }"""
SANTA_FS = """#version 330
in vec2 uv; out vec4 f; uniform sampler2D tex; uniform float alpha;
void main(){ f=vec4(vec3(1.0,0.83,0.48), texture(tex,uv).r*alpha); }"""

# ---------------- shaders ----------------
CAMERA = """#version 330
uniform mat3 rot; uniform vec3 eye; uniform float focal, t; uniform vec2 res;
vec3 view(vec3 p){ return rot*(p-eye); }
vec4 clip(vec2 px, float z){
  float n=0.1, f=200.0;
  return vec4(px*2.0/res*z, (f+n)/(f-n)*z - 2.0*f*n/(f-n), z);
}
"""
WORD_VS = CAMERA + """
in vec2 corner; in vec3 p0, p1, color; in float born;
out vec2 uv; out vec4 col;
uniform float aspect, mid;
void main(){
  vec3 a=view(p0), b=view(p1);
  if(t<born || a.z<0.3 || b.z<0.3){ gl_Position=vec4(2,2,2,1); return; }
  vec2 sa=a.xy*focal/a.z, sb=b.xy*focal/b.z;
  if(sb.x<sa.x){ vec2 s=sa; sa=sb; sb=s; vec3 q=a; a=b; b=q; }
  vec2 v=sb-sa; float len=max(length(v),0.001); vec2 ex=v/len, ey=vec2(-ex.y,ex.x);
  float h=max(len/aspect,1.7);
  vec2 px=mix(sa,sb,corner.x)+ey*(corner.y-0.5)*h;
  float z=mix(a.z,b.z,corner.x);
  float shade=clamp(1.0-(z-mid)*0.09, 0.45, 1.35);
  float fresh=clamp(1.0-(t-born)/0.9, 0.0, 1.0);
  vec3 c=color*shade + clamp((t-6.0)/3.0,0.0,1.0)*vec3(0.08,0.045,0.015);
  col=vec4(mix(c, vec3(1.0,0.94,0.72), fresh), 0.95);
  uv=vec2(corner.x, 1.0-corner.y);
  gl_Position=clip(px,z);
}"""
WORD_FS = """#version 330
in vec2 uv; in vec4 col; out vec4 f; uniform sampler2D tex;
void main(){ float a=texture(tex,uv).r*col.a; if(a<0.02) discard; f=vec4(col.rgb,a); }"""

SPRITE_VS = CAMERA + """
in vec2 corner; in vec3 pos, color; in float size, born, phase;
uniform int kind;
out vec2 uv; out vec3 col; out float power;
void main(){
  vec3 p=pos; float grow=clamp((t-born)/0.4,0.0,1.0);
  if(kind==2){ p.y=mod(pos.y-t*0.7,16.0); p.x+=0.3*sin(t+phase); }
  vec3 q=view(p);
  if(q.z<0.6 || (kind<2 && t<born)){ gl_Position=vec4(2,2,2,1); return; }
  float r=size*focal/q.z;
  power=1.0;
  if(kind==0){ power=0.6+0.4*sin(t*4.0+phase); r=min(r*2.4, res.y*0.022); }
  if(kind==1) r*=grow;
  if(kind==2) r=clamp(r,1.0,7.0);
  if(kind==3){ power=0.65+0.35*sin(t*1.5+phase); r=max(r,1.0); }
  if(kind==4){ r=1.9*focal/q.z*grow; q.z+=0.35; power=0.9+0.1*sin(t*3.0); }
  uv=corner*2.0-1.0; col=color;
  vec2 px=(q.xy*focal/(q.z - (kind==4?0.35:0.0))) + uv*r;
  gl_Position=clip(px,q.z);
}"""
SPRITE_FS = """#version 330
in vec2 uv; in vec3 col; in float power; out vec4 f; uniform int kind;
void main(){
  float d=length(uv);
  if(kind==4){                      // star halo with rays
    float ray=exp(-abs(uv.y)*45.0)*(1.0-abs(uv.x)) + exp(-abs(uv.x)*45.0)*(1.0-abs(uv.y));
    f=vec4(vec3(1.0,0.78,0.38)*(exp(-d*d*9.0)*0.7+max(ray,0.0)*0.6)*power,1.0); return; }
  if(d>1.0) discard;
  if(kind==1){                      // glossy bauble
    vec3 n=vec3(uv, sqrt(1.0-d*d)); vec3 l=normalize(vec3(-0.45,0.6,0.65));
    float diff=max(dot(n,l),0.0), spec=pow(diff,30.0), rim=pow(1.0-n.z,2.0);
    f=vec4(col*(0.25+0.75*diff)+spec+col*rim*0.6,1.0); return; }
  if(kind==0){                      // fairy light
    float core=smoothstep(0.42,0.2,d);
    f=vec4((mix(col,vec3(1.0),0.2)*core*0.8 + col*exp(-d*d*5.0)*0.25)*power,1.0); return; }
  f=vec4(col*power*(1.0-d*d)*0.9,1.0);
}"""
SOLID_VS = CAMERA + """
in vec3 pos, color; in float born; out vec3 col; uniform int spin;
void main(){
  vec3 p=pos;
  if(spin==1){ float a=t*0.9, c=cos(a), s=sin(a); p.xz=mat2(c,s,-s,c)*p.xz; }
  else { float k=clamp((t-born)/0.7,0.0,1.0); p.y+=5.0*(1.0-k*k*(3.0-2.0*k)); }
  vec3 q=view(p); col=color;
  if(t<born){ gl_Position=vec4(2,2,2,1); return; }
  gl_Position=clip(q.xy*focal/q.z, q.z);
}"""
SOLID_FS = "#version 330\nin vec3 col; out vec4 f; void main(){ f=vec4(col,1.0); }"
SCREEN_VS = "#version 330\nin vec2 corner; out vec2 uv; void main(){ uv=corner; gl_Position=vec4(corner*2.0-1.0,0,1); }"
SKY_FS = """#version 330
in vec2 uv; out vec4 f; uniform mat3 rot; uniform vec3 eye; uniform float focal, t; uniform vec2 res;
void main(){
  vec3 ray=normalize(transpose(rot)*vec3((uv-0.5)*res, focal));
  vec3 c=mix(vec3(0.062,0.092,0.135), vec3(0.018,0.030,0.075), clamp(ray.y*3.0+0.3,0.0,1.0));
  if(ray.y<0.0){
    vec3 p=eye+ray*(-eye.y/ray.y); float d=length(p.xz);
    vec3 g=vec3(0.085,0.105,0.09) + vec3(0.42,0.26,0.09)*exp(-d*d/20.0)*clamp((t-6.0)/3.0,0.0,1.0);
    c=mix(c, g, exp(-d*d/700.0));
  }
  f=vec4(c,1.0);
}"""
BLUR_FS = """#version 330
in vec2 uv; out vec4 f; uniform sampler2D tex; uniform vec2 step; uniform float cut;
void main(){
  float w[5]=float[](0.227,0.195,0.122,0.054,0.016); vec3 s=vec3(0);
  for(int i=-4;i<=4;i++){ vec3 c=texture(tex,uv+step*float(i)).rgb;
    c*=smoothstep(cut, cut+0.3, max(c.r,max(c.g,c.b))); s+=c*w[abs(i)]; }
  f=vec4(s,1.0);
}"""
FINAL_FS = """#version 330
in vec2 uv; out vec4 f; uniform sampler2D scene, near_glow, wide_glow;
void main(){
  vec3 c=texture(scene,uv).rgb;
  vec3 g=clamp(texture(near_glow,uv).rgb*0.55+texture(wide_glow,uv).rgb*0.6,0.0,1.0);
  c=1.0-(1.0-c)*(1.0-g);
  vec2 v=uv-0.5; c*=1.0-dot(v,v)*0.45;
  f=vec4(c,1.0);
}"""

# ---------------- renderer ----------------
def ease(x): x = min(max(x, 0), 1); return x*x*(3 - 2*x)

def camera(t):
    """Grow the tree (0-9 s), then orbit for ever with a slow zoom into the words."""
    intro = ease(t/5.0)
    dist, ty = 3.0 + 17.5*intro, 8.4 - 3.1*intro
    if t > 12:
        u = ((t - 12) % 26) / 26
        zoom = ease((u - .5)/.18) * (1 - ease((u - .82)/.18))
        dist += (8.0 - dist)*zoom; ty += (4.4 - ty)*zoom
    a = t*.27
    target = np.array([0, ty, 0.])
    eye = target + dist*np.array([math.sin(a), .12, math.cos(a)])
    fwd = (target - eye)/np.linalg.norm(target - eye)
    right = np.cross(fwd, [0,1,0]); right /= np.linalg.norm(right)
    return eye, np.stack([right, np.cross(right, fwd), fwd])

class Tree:
    def __init__(self, ctx):
        self.ctx = ctx
        P = lambda vs, fs: ctx.program(vertex_shader=vs, fragment_shader=fs)
        self.words, self.spr, self.solid = P(WORD_VS, WORD_FS), P(SPRITE_VS, SPRITE_FS), P(SOLID_VS, SOLID_FS)
        self.sky, self.blur, self.final = P(SCREEN_VS, SKY_FS), P(SCREEN_VS, BLUR_FS), P(SCREEN_VS, FINAL_FS)
        corner = ctx.buffer(np.array([0,0, 1,0, 0,1, 1,1], "f4").tobytes())
        self.screen = {p: ctx.vertex_array(p, [(corner, "2f", "corner")]) for p in (self.sky, self.blur, self.final)}
        im = text_image()
        self.tex = ctx.texture(im.size, 1, im.tobytes(), alignment=1)
        self.tex.build_mipmaps(); self.tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.tex.repeat_x = self.tex.repeat_y = False
        self.words["aspect"].value = im.width/im.height
        self.data = build_words()
        self.mids = (self.data[:,0:3] + self.data[:,3:6])/2
        self.wbuf = ctx.buffer(self.data.tobytes(), dynamic=True)
        self.wvao = ctx.vertex_array(self.words, [(corner, "2f", "corner"), (self.wbuf, "3f 3f 3f 1f/i", "p0", "p1", "color", "born")])
        L, B, S, K = build_sprites()
        H = sprites(np.array([[0, TOP + .45, 0]]), 1, np.ones((1,3)), 4.8, [0])
        def sv(a): return ctx.vertex_array(self.spr, [(corner, "2f", "corner"),
                    (ctx.buffer(a.tobytes()), "3f 1f 3f 1f 1f/i", "pos", "size", "color", "born", "phase")]), len(a)
        self.lights, self.balls, self.snow, self.stars, self.halo = map(sv, (L, B, S, K, H))
        def mv(a): return ctx.vertex_array(self.solid, [(ctx.buffer(a.tobytes()), "3f 3f 1f", "pos", "color", "born")])
        self.gifts, self.star = mv(build_gifts()), mv(build_star())
        self.santa = P(SANTA_VS, SANTA_FS)
        self.santa_vao = ctx.vertex_array(self.santa, [(corner, "2f", "corner")])
        self.santa_tex = []
        for step in (0, 1):
            pic = santa_image(step)
            tx = ctx.texture(pic.size, 1, pic.tobytes(), alignment=1)
            tx.repeat_x = tx.repeat_y = False
            self.santa_tex.append(tx)
        dot = Image.new("L", (32, 32), 0); ImageDraw.Draw(dot).ellipse([9, 9, 23, 23], fill=255)
        self.dot = ctx.texture(dot.size, 1, dot.tobytes(), alignment=1)
        self.size = None

    def resize(self, size):
        ctx, (w, h) = self.ctx, size
        self.size = size
        def target(w, h, depth=False):
            tex = ctx.texture((max(w,1), max(h,1)), 4); tex.repeat_x = tex.repeat_y = False
            return tex, ctx.framebuffer([tex], ctx.depth_renderbuffer(tex.size) if depth else None)
        self.scene = target(w, h, True)
        self.small = [target(w//4, h//4), target(w//4, h//4)]
        self.tiny = [target(w//8, h//8), target(w//8, h//8)]

    def draw_sprites(self, item, kind):
        self.spr["kind"].value = kind
        item[0].render(moderngl.TRIANGLE_STRIP, instances=item[1])

    def draw_santa(self, t, w, h):
        """appears, floats across the sky, then disappears; repeats"""
        if t < SANTA_FIRST: return
        u = ((t - SANTA_FIRST) % SANTA_EVERY) / SANTA_LASTS
        if u > 1: return
        fade = ease(u/.1) * ease((1 - u)/.1)
        sw = w*.62; sh = sw*170/760
        def path(v):
            return (-sw*.5 + v*(w + sw), h*.925 + math.sin(v*11)*h*.022)
        self.santa["res"].value = (w, h)
        def draw(tex, center, box, alpha):
            tex.use(0)
            self.santa["center"].value = center; self.santa["box"].value = box
            self.santa["alpha"].value = alpha
            self.santa_vao.render(moderngl.TRIANGLE_STRIP)
        for j in range(1, 70):                                 # sparkle trail
            v = u - j*.0045
            x, y = path(v)
            r = w*.032*(1 - j/75)
            twinkle = .55 + .45*math.sin(t*12 + j*1.7)
            draw(self.dot, (x - sw*.36, y - sh*.1 + math.sin(j*7.3)*j*h*.00025), (r, r), fade*twinkle*(1 - j/70))
        draw(self.santa_tex[int(t*6) % 2], path(u), (sw, sh), fade)

    def render(self, t, out, size):
        ctx = self.ctx
        if size != self.size: self.resize(size)
        w, h = size
        eye, rot = camera(t)
        focal = min(h*1.45, w*2.0)
        for p in (self.words, self.spr, self.solid, self.sky):
            for name, val in (("eye", tuple(eye)), ("focal", focal), ("t", t), ("res", (w, h))):
                if name in p: p[name].value = val
            p["rot"].write(rot.T.astype("f4").tobytes())
        self.words["mid"].value = float(np.linalg.norm(eye - [0,5,0]))
        order = np.argsort(-((self.mids - eye) @ rot[2]))      # far words first
        self.wbuf.write(self.data[order].tobytes())

        fbo = self.scene[1]; fbo.use(); fbo.clear(depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        self.screen[self.sky].render(moderngl.TRIANGLE_STRIP)
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.ONE, moderngl.ONE
        fbo.depth_mask = False
        self.draw_sprites(self.stars, 3)
        fbo.depth_mask = True
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
        self.solid["spin"].value = 0; self.gifts.render()
        self.solid["spin"].value = 1; self.star.render()
        self.draw_sprites(self.balls, 1)
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        fbo.depth_mask = False
        self.tex.use(0)
        self.wvao.render(moderngl.TRIANGLE_STRIP, instances=len(self.data))
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.draw_sprites(self.lights, 0)
        self.draw_sprites(self.snow, 2)
        self.draw_sprites(self.halo, 4)
        fbo.depth_mask = True
        ctx.disable(moderngl.DEPTH_TEST)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self.draw_santa(t, w, h)
        ctx.disable(moderngl.BLEND)

        def blur(src, dst, step, cut):
            dst[1].use(); src[0].use(0)
            self.blur["step"].value = step; self.blur["cut"].value = cut
            self.screen[self.blur].render(moderngl.TRIANGLE_STRIP)
        a, b = self.small; c, d = self.tiny
        blur(self.scene, a, (4/w, 0), .68); blur(a, b, (0, 4/h), 0.0)
        blur(b, c, (12/w, 0), 0.0); blur(c, d, (0, 12/h), 0.0)
        out.use()
        for i, tex in enumerate((self.scene[0], b[0], d[0])): tex.use(i)
        for i, n in enumerate(("scene", "near_glow", "wide_glow")): self.final[n].value = i
        self.screen[self.final].render(moderngl.TRIANGLE_STRIP)

def main():
    import pygame
    if sys.platform == "win32":
        import ctypes; ctypes.windll.user32.SetProcessDPIAware()
    pygame.display.init()
    sh = pygame.display.get_desktop_sizes()[0][1]
    h = int(sh*.88); w = int(h*.66)
    for k, v in ((pygame.GL_CONTEXT_MAJOR_VERSION, 3), (pygame.GL_CONTEXT_MINOR_VERSION, 3),
                 (pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)):
        pygame.display.gl_set_attribute(k, v)
    pygame.display.set_mode((w, h), pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE)
    pygame.display.set_caption("Merry Christmas 3D Tree")
    ctx = moderngl.create_context()
    tree = Tree(ctx)
    clock, t, paused = pygame.time.Clock(), 0.0, False
    clock.tick()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit(); return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE: paused = not paused
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r: t = 0.0
        dt = clock.tick(60)/1000
        if not paused: t += min(dt, .1)
        size = pygame.display.get_window_size()
        if min(size) > 16:
            tree.render(t, ctx.screen, size)
            pygame.display.flip()

if __name__ == "__main__":
    main()