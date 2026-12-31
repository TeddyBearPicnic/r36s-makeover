"""Writes the twist shaders (*.glsl + *.glslp). Run once when building; not needed on the R36S."""
import os
H = os.path.dirname(os.path.abspath(__file__))
HEAD = '''// R36S twist: %s
#if defined(VERTEX)
#if __VERSION__ >= 130
#define OUT out
#define IN in
#else
#define OUT varying
#define IN attribute
#endif
IN vec4 VertexCoord; IN vec4 TexCoord;
OUT vec2 uv;
uniform mat4 MVPMatrix; uniform vec2 TextureSize; uniform vec2 InputSize;
void main() { gl_Position = MVPMatrix * VertexCoord; uv = TexCoord.xy * TextureSize / InputSize; }
#elif defined(FRAGMENT)
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
#endif
#if __VERSION__ >= 130
#define IN in
#define tex2 texture
out vec4 FragColor;
#else
#define IN varying
#define tex2 texture2D
#define FragColor gl_FragColor
#endif
IN vec2 uv;
uniform sampler2D Texture; uniform vec2 TextureSize; uniform vec2 InputSize; uniform vec2 OutputSize; uniform int FrameCount;
#define PI 3.14159265
vec3 px(vec2 p) { return tex2(Texture, clamp(p, 0.001, 0.999) * InputSize / TextureSize).rgb; }
vec2 snap(vec2 p) { return (floor(p * InputSize) + 0.5) / InputSize; }
float lum(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
float time() { return mod(float(FrameCount), 7200.0) / 60.0; }
void main() { vec3 c;
%s
FragColor = vec4(clamp(c, 0.0, 1.0), 1.0); }
#endif
'''
T = {
 "mirror": "c = px(snap(vec2(1.0 - uv.x, uv.y)));",
 "flip": "c = px(snap(1.0 - uv));",
 "torch": """float t = time();
vec2 d = (uv - vec2(0.5 + 0.02 * sin(t * 1.3), 0.52 + 0.02 * sin(t * 1.9))) * vec2(1.33, 1.0);
float r = 0.31 + 0.012 * sin(t * 9.0) + 0.008 * sin(t * 23.0);
float l = 1.0 - smoothstep(r * 0.45, r, length(d));
c = px(snap(uv)) * (vec3(1.12, 0.98, 0.78) * l + 0.05);""",
 "peagreen": """vec2 g = (floor(uv * vec2(160.0, 144.0)) + 0.5) / vec2(160.0, 144.0);
float l = lum((px(g) + px(g + vec2(0.0025, 0.0)) + px(g + vec2(0.0, 0.003))) / 3.0);
float dth = mod(floor(uv.x * 160.0) + floor(uv.y * 144.0), 2.0) * 0.10 - 0.05;
float q = floor(clamp(smoothstep(0.02, 0.92, l) + dth, 0.0, 0.999) * 4.0);
c = q < 0.5 ? vec3(0.06, 0.22, 0.06) : q < 1.5 ? vec3(0.19, 0.38, 0.19) : q < 2.5 ? vec3(0.55, 0.67, 0.06) : vec3(0.61, 0.74, 0.06);""",
 "film": """float t = floor(time() * 14.0);
vec2 j = vec2(0.0, 0.002 * sin(t * 12.9));
float l = lum(px(uv + j));
l = smoothstep(0.04, 0.92, l);
float n = fract(sin(dot(floor(uv * OutputSize * 0.5) + mod(t, 97.0), vec2(12.9898, 78.233))) * 43758.5453);
float line = step(0.9975, fract(uv.x * 0.73 + fract(sin(t * 0.37) * 91.7)));
vec2 v = uv - 0.5;
c = vec3(1.0, 0.97, 0.90) * (l + (n - 0.5) * 0.13 + line * 0.25) * (1.12 - dot(v, v) * 1.5) * (0.96 + 0.04 * sin(t * 3.1));""",
 "underwater": """float t = time();
vec2 p = uv + vec2(0.010 * sin(uv.y * 14.0 + t * 1.7), 0.008 * sin(uv.x * 11.0 + t * 1.3));
c = px(p);
float ray = pow(0.5 + 0.5 * sin(uv.x * 9.0 + uv.y * 5.0 + 1.5 * sin(t * 0.5 + uv.x * 4.0)), 4.0) * (1.0 - uv.y);
c = c * vec3(0.55, 0.90, 1.05) + vec3(0.0, 0.05, 0.10) + ray * vec3(0.06, 0.14, 0.14);""",
 "neon": """vec2 o = 1.0 / InputSize; vec2 p = snap(uv);
vec3 a = px(p + vec2(o.x, 0.0)), b = px(p - vec2(o.x, 0.0)), d = px(p + vec2(0.0, o.y)), e = px(p - vec2(0.0, o.y)), m = px(p);
float g = length(a - b) + length(d - e);
vec3 hue = 0.55 + 0.45 * cos(2.0 * PI * (vec3(0.0, 0.33, 0.67) + uv.y * 0.6 + time() * 0.05) + lum(m) * 3.0);
c = hue * smoothstep(0.12, 0.75, g) * 1.35 + m * 0.10;""",
 "comic": """vec2 o = 1.0 / InputSize; vec3 m = px(uv);
vec3 q = floor(m * 4.0 + 0.5) / 4.0; q = mix(vec3(lum(q)), q, 1.35);
float g = length(px(uv + vec2(o.x, 0.0)) - px(uv - vec2(o.x, 0.0))) + length(px(uv + vec2(0.0, o.y)) - px(uv - vec2(0.0, o.y)));
vec2 h = uv * OutputSize; h = vec2(h.x + h.y, h.x - h.y) / 7.0;
float dots = length(fract(h) - 0.5); float l = lum(m);
q *= mix(1.0, 0.72, step(dots, 0.62 - l * 0.75));
c = q * (1.0 - smoothstep(0.45, 0.95, g) * 0.85);""",
 "redboy": """float l = lum(px(snap(uv))); float q = floor(smoothstep(0.05, 0.90, l) * 4.0 + 0.45) / 4.0;
float s = 0.86 + 0.14 * step(0.5, fract(uv.y * InputSize.y * 0.5));
c = vec3(1.0, 0.06, 0.05) * q * s;""",
 "bigpix": """vec2 g = vec2(80.0, 60.0); vec2 p = (floor(uv * g) + 0.5) / g; vec2 o = 0.25 / g;
c = (px(p + o) + px(p - o) + px(p + vec2(o.x, -o.y)) + px(p + vec2(-o.x, o.y))) * 0.25;
vec2 f = fract(uv * g); float b = min(min(f.x, f.y), min(1.0 - f.x, 1.0 - f.y));
c *= 0.88 + 0.12 * step(0.09, b);""",
}
# looks: small passes that play.py stacks (colour first, then the picture)
L = {
 "bright1": "c = px(snap(uv)); c = pow(c, vec3(0.72));",
 "bright2": "c = px(snap(uv)); c = pow(c, vec3(0.52)); c = mix(vec3(lum(c)), c, 1.12);",
 "true": """c = pow(px(snap(uv)), vec3(1.45));
c = vec3(dot(c, vec3(0.86, 0.13, 0.01)), dot(c, vec3(0.07, 0.82, 0.11)), dot(c, vec3(0.06, 0.14, 0.80)));
c = mix(vec3(lum(c)), c, 1.18); c = pow(c, vec3(1.0 / 1.22));""",
 "cb1": """c = px(snap(uv)); float e = c.r - (0.1121 * c.r + 0.8853 * c.g - 0.0005 * c.b);
c += vec3(0.0, 0.7 * e, 0.7 * e);""",
 "cb2": """c = px(snap(uv)); float e = c.g - (0.2920 * c.r + 0.7054 * c.g - 0.0003 * c.b); float r = c.r - (0.2920 * c.r + 0.7054 * c.g - 0.0003 * c.b);
c += vec3(0.7 * e, 0.0, 0.7 * (r - e) * 0.5);""",
 "cb3": """c = px(snap(uv)); float e = c.b - (0.0 * c.r + 0.8739 * c.g + 0.1261 * c.b);
c += vec3(0.6 * e, 0.45 * e, 0.0);""",
 "turn": "c = px(snap(1.0 - uv));",
 "epx": """vec2 o = 1.0 / InputSize; vec2 t = uv * InputSize; vec2 p = (floor(t) + 0.5) * o; vec2 q = fract(t) - 0.5;
vec3 E = px(p), Bb = px(p - vec2(0.0, o.y)), H = px(p + vec2(0.0, o.y)), Dd = px(p - vec2(o.x, 0.0)), F = px(p + vec2(o.x, 0.0));
vec3 X = q.x < 0.0 ? Dd : F, Y = q.y < 0.0 ? Bb : H, NX = q.x < 0.0 ? F : Dd, NY = q.y < 0.0 ? H : Bb;
c = (distance(X, Y) < 0.06 && distance(X, NY) > 0.06 && distance(Y, NX) > 0.06) ? mix(X, Y, 0.5) : E;""",
 "clear": """vec2 z = vec2(ZOOM); vec2 m = clamp(vec2(ZX, ZY), 0.5 / z, 1.0 - 0.5 / z); vec2 u = m + (uv - 0.5) / z;
vec2 t = u * InputSize; vec2 sc = max(floor(OutputSize * z / InputSize + 0.01), vec2(1.0)); vec2 r = 0.5 - 0.5 / sc;
vec2 f = fract(t) - 0.5; f = (f - clamp(f, -r, r)) * sc + 0.5;
c = px((floor(t) + f) / InputSize);""",
}
for k, v in L.items():
    open(os.path.join(H, "look-" + k + ".glsl"), "w").write((HEAD % (k, v)).replace("#define PI", "#ifndef ZOOM\n#define ZOOM 1.0\n#define ZX 0.5\n#define ZY 0.5\n#endif\n#define PI") if k == "clear" else HEAD % (k, v))
for name, passes in (("crisp", [("clear", "true", "viewport", "1.0")]), ("smooth", [("epx", "false", "source", "2.0"), ("epx", "false", "source", "2.0"), ("clear", "true", "viewport", "1.0")])):
    open(os.path.join(H, "clear-" + name + ".glslp"), "w").write('shaders = "%d"\n' % len(passes) + "".join('shader%d = "look-%s.glsl"\nfilter_linear%d = "%s"\nscale_type%d = "%s"\nscale%d = "%s"\n' % (i, a, i, b, i, c2, i, d) for i, (a, b, c2, d) in enumerate(passes)))
for k, v in T.items():
    open(os.path.join(H, k + ".glsl"), "w").write(HEAD % (k, v))
    lin = "true" if k in ("film", "underwater", "comic", "bigpix") else "false"
    open(os.path.join(H, k + ".glslp"), "w").write('shaders = "1"\nshader0 = "%s.glsl"\nfilter_linear0 = "%s"\nscale_type0 = "viewport"\nscale0 = "1.0"\n' % (k, lin))
