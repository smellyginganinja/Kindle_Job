#!/usr/bin/env python3
"""Render layout D (landscape tile grid) for a Kindle Paperwhite 3.

Outputs:
  dashboard.png   1072x1448 greyscale, rotated for the Kindle (portrait panel)
  preview.png     1448x1072 landscape, for looking at
Data: Open-Meteo forecast + marine (sea level) APIs, no key needed.
Run with --sample to use built-in sample data (no network).
"""
import json, math, sys, datetime as dt, urllib.request, os
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

LAT, LON, TZ = -36.848, 174.763, "Pacific/Auckland"   # Auckland CBD
TIDE_LAT, TIDE_LON = -36.83, 174.78                    # Waitemata Harbour
W, H = 1448, 1072
FONT_DIR = os.environ.get("FONT_DIR", os.path.join(os.path.dirname(__file__), "fonts"))

def font(weight, size):
    for d in (FONT_DIR, "/usr/share/fonts/opentype/inter"):
        p = os.path.join(d, f"Inter-{weight}.otf")
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
        p = os.path.join(d, f"Inter-{weight}.ttf")
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)

WMO = {0:"Clear",1:"Mostly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",48:"Fog",
       51:"Light drizzle",53:"Drizzle",55:"Heavy drizzle",61:"Light rain",63:"Rain",65:"Heavy rain",
       66:"Freezing rain",67:"Freezing rain",71:"Light snow",73:"Snow",75:"Heavy snow",
       80:"Showers",81:"Showers",82:"Heavy showers",95:"Thunderstorm",96:"Thunderstorm",99:"Thunderstorm"}

def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)

def fetch():
    f = get("https://api.open-meteo.com/v1/forecast?"
            f"latitude={LAT}&longitude={LON}&timezone={TZ.replace('/','%2F')}"
            "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,wind_direction_10m,relative_humidity_2m"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset"
            "&forecast_days=5&wind_speed_unit=kmh")
    m = get("https://marine-api.open-meteo.com/v1/marine?"
            f"latitude={TIDE_LAT}&longitude={TIDE_LON}&timezone={TZ.replace('/','%2F')}"
            "&hourly=sea_level_height_msl&forecast_days=2")
    return {"forecast": f, "marine": m}

def sample():
    now = dt.datetime.now(ZoneInfo(TZ)).replace(minute=0, second=0, microsecond=0)
    days = [(now.date() + dt.timedelta(d)).isoformat() for d in range(5)]
    hours = [(now.replace(hour=0) + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(48)]
    return {"forecast": {"current": {"temperature_2m": 21.4, "apparent_temperature": 20.8, "weather_code": 2,
              "wind_speed_10m": 18, "wind_direction_10m": 225, "relative_humidity_2m": 68},
            "daily": {"time": days, "weather_code": [2, 61, 3, 0, 80],
              "temperature_2m_max": [23, 19, 21, 24, 20], "temperature_2m_min": [15, 14, 13, 14, 15],
              "precipitation_probability_max": [10, 80, 30, 0, 60],
              "sunrise": [d + "T05:58" for d in days], "sunset": [d + "T20:34" for d in days]}},
            "marine": {"hourly": {"time": hours,
              "sea_level_height_msl": [1.4 * math.cos((h - 3.2) * 2 * math.pi / 12.42) for h in range(48)]}}}

# ---------- icons (simple line art, black on white) ----------
def icon(d, code, cx, cy, s):
    lw = max(3, s // 14)
    def sun(x, y, r):
        d.ellipse([x-r, y-r, x+r, y+r], outline=0, width=lw)
        for a in range(0, 360, 45):
            t = math.radians(a)
            d.line([x+math.cos(t)*r*1.45, y+math.sin(t)*r*1.45, x+math.cos(t)*r*1.9, y+math.sin(t)*r*1.9], fill=0, width=lw)
    def cloud(x, y, w, fill=255):
        # draw silhouette on a mask, then outline = mask minus eroded mask
        from PIL import ImageFilter
        h = w * 0.5
        mask = Image.new("L", d.im.size, 0)
        md = ImageDraw.Draw(mask)
        for px, py, r in [(x-w*0.30, y, w*0.26), (x, y-h*0.25, w*0.32), (x+w*0.30, y, w*0.24)]:
            md.ellipse([px-r, py-r, px+r, py+r], fill=255)
        md.rounded_rectangle([x-w*0.55, y-h*0.05, x+w*0.55, y+h*0.45], radius=int(h*0.25), fill=255)
        box = (int(x-w*0.7), int(y-h*1.2), int(x+w*0.7), int(y+h*0.8))
        sub = mask.crop(box)
        inner = sub.filter(ImageFilter.MinFilter(2*lw+1))
        d.bitmap(box[:2], sub, fill=0)
        d.bitmap(box[:2], inner, fill=fill)
    if code in (0, 1):
        sun(cx, cy, s*0.28)
    elif code == 2:
        sun(cx-s*0.15, cy-s*0.15, s*0.2); cloud(cx+s*0.08, cy+s*0.08, s*0.75)
    elif code in (3, 45, 48):
        cloud(cx, cy, s*0.9)
        if code >= 45:
            for i in range(3):
                yy = cy + s*0.35 + i*lw*2.2
                d.line([cx-s*0.4, yy, cx+s*0.4, yy], fill=0, width=lw)
    else:
        cloud(cx, cy-s*0.1, s*0.85)
        if code >= 95:
            d.line([cx, cy+s*0.2, cx-s*0.1, cy+s*0.38, cx+s*0.06, cy+s*0.38, cx-s*0.06, cy+s*0.55], fill=0, width=lw)
        else:
            snow = code in (71, 73, 75)
            for i in range(-1, 2):
                x = cx + i*s*0.22
                if snow:
                    d.text((x, cy+s*0.38), "*", font=font("Bold", int(s*0.3)), fill=0, anchor="mm")
                else:
                    d.line([x, cy+s*0.25, x-s*0.07, cy+s*0.45], fill=0, width=lw)

def compass(deg):
    return ["N","NE","E","SE","S","SW","W","NW"][int((deg % 360) / 45 + 0.5) % 8]

def tide_extrema(times, levels):
    out = []
    for i in range(1, len(levels)-1):
        a, b, c = levels[i-1], levels[i], levels[i+1]
        if (b > a and b >= c) or (b < a and b <= c):
            # parabolic refinement for a better time estimate
            den = a - 2*b + c
            off = 0.5*(a - c)/den if den else 0
            t = dt.datetime.fromisoformat(times[i]) + dt.timedelta(hours=off)
            out.append(("High" if b > a else "Low", t, b))
    return out

CLOCK_FONT = 230
CELL_W, COLON_W, CELL_H = 150, 70, 200

def glyph(ch):
    w = COLON_W if ch == ":" else CELL_W
    g = Image.new("L", (w, CELL_H), 255)
    ImageDraw.Draw(g).text((w/2, CELL_H/2), ch, font=font("Bold", CLOCK_FONT), fill=0, anchor="mm")
    return g

def clock_cells(clock):
    total = 4*CELL_W + COLON_W
    x = (clock[0]+clock[2])//2 - total//2
    y = clock[1] + 235 - CELL_H//2
    out = []
    for ch in "00:00":
        out.append((x, y))
        x += COLON_W if ch == ":" else CELL_W
    return out

CLOCK_BOX = (36, 36, 860, 506)

def write_clock_assets(out):
    """Rotated digit tiles + positions for the Kindle's own clock redraw."""
    gdir = os.path.join(out, "glyphs"); os.makedirs(gdir, exist_ok=True)
    for ch, name in [(c, c) for c in "0123456789"] + [(":", "colon")]:
        glyph(ch).rotate(90, expand=True).save(os.path.join(gdir, f"{name}.png"), optimize=True)
    lines = []
    for i, (x, y) in enumerate(clock_cells(CLOCK_BOX)):
        w = COLON_W if i == 2 else CELL_W
        # landscape (x,y,w,h) -> portrait panel after rotate(90): (y, W-x-w)
        lines.append(f"CELL{i}_X={y}\nCELL{i}_Y={W - x - w}")
    open(os.path.join(out, "clock.env"), "w").write("\n".join(lines) + "\n")

def render(data, now=None):
    tz = ZoneInfo(TZ)
    now = now or dt.datetime.now(tz)
    f, m = data["forecast"], data["marine"]
    cur, daily = f["current"], f["daily"]
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    M, G = 36, 24                       # margin, gutter
    def tile(x0, y0, x1, y1, label):
        d.rounded_rectangle([x0, y0, x1, y1], radius=18, outline=0, width=3)
        d.text((x0+28, y0+22), label.upper(), font=font("SemiBold", 22), fill=90)

    # --- grid ---
    top_h = 470
    cx1 = 860                           # clock tile right edge
    clock = CLOCK_BOX
    wx = (cx1+G, M, W-M, M+top_h)
    by0 = M+top_h+G
    fc = (M, by0, cx1, H-M-56)
    td = (cx1+G, by0, W-M, H-M-56)

    # Clock: drawn from fixed-width cells so the Kindle can redraw HH:MM every minute
    tile(*clock, now.strftime("%A"))
    for (x, y), ch in zip(clock_cells(clock), now.strftime("%H:%M")):
        img.paste(glyph(ch), (x, y))
    d.text(((clock[0]+clock[2])//2, clock[3]-60), now.strftime("%-d %B %Y"), font=font("Medium", 44), fill=0, anchor="mm")

    # Current weather
    tile(*wx, "Auckland now")
    icon(d, cur["weather_code"], wx[0]+120, wx[1]+170, 170)
    d.text((wx[0]+230, wx[1]+170), f"{round(cur['temperature_2m'])}°", font=font("Bold", 150), fill=0, anchor="lm")
    d.text((wx[0]+30, wx[1]+290), WMO.get(cur["weather_code"], ""), font=font("SemiBold", 40), fill=0)
    hi, lo = round(daily["temperature_2m_max"][0]), round(daily["temperature_2m_min"][0])
    rows = [f"High {hi}°  ·  Low {lo}°",
            f"Feels {round(cur['apparent_temperature'])}°  ·  {round(cur['relative_humidity_2m'])}% humidity",
            f"Wind {compass(cur['wind_direction_10m'])} {round(cur['wind_speed_10m'])} km/h"]
    for i, r in enumerate(rows):
        d.text((wx[0]+30, wx[1]+350+i*36), r, font=font("Regular", 28), fill=40)

    # 4-day forecast
    tile(*fc, "Next four days")
    n = 4
    colw = (fc[2]-fc[0]-40) / n
    for i in range(n):
        k = i + 1
        x = fc[0] + 20 + colw*i + colw/2
        day = dt.date.fromisoformat(daily["time"][k]).strftime("%a")
        d.text((x, fc[1]+95), day, font=font("SemiBold", 38), fill=0, anchor="mm")
        code = daily["weather_code"][k]
        p = daily.get("precipitation_probability_max", [None]*5)[k]
        if code >= 51 and code < 95 and p is not None and p < 20:
            code = 3   # rain codes with a low chance of rain read better as cloud
        icon(d, code, int(x), fc[1]+195, 110)
        d.text((x, fc[1]+305), f"{round(daily['temperature_2m_max'][k])}°", font=font("Bold", 52), fill=0, anchor="mm")
        d.text((x, fc[1]+360), f"{round(daily['temperature_2m_min'][k])}°", font=font("Regular", 36), fill=70, anchor="mm")
        if p is not None:
            d.text((x, fc[1]+410), f"{p}% rain", font=font("Regular", 26), fill=70, anchor="mm")
        if i:
            lx = fc[0] + 20 + colw*i
            d.line([lx, fc[1]+70, lx, fc[3]-30], fill=170, width=2)

    # Tides
    tile(*td, "Waitematā tides")
    times, lv = m["hourly"]["time"], m["hourly"]["sea_level_height_msl"]
    ext = [e for e in tide_extrema(times, lv) if e[1].replace(tzinfo=tz) > now - dt.timedelta(hours=1)][:4]
    for i, (kind, t, h) in enumerate(ext):
        y = td[1]+80 + i*52
        d.text((td[0]+30, y), kind, font=font("SemiBold", 34), fill=0)
        d.text((td[0]+150, y), t.strftime("%H:%M"), font=font("Bold", 34), fill=0)
        d.text((td[2]-30, y), f"{h:+.1f} m", font=font("Regular", 28), fill=70, anchor="ra")
    # curve: next 24h
    gx0, gx1, gy0, gy1 = td[0]+30, td[2]-30, td[3]-150, td[3]-30
    start = now.replace(minute=0, second=0, microsecond=0, tzinfo=None)
    pts = [(dt.datetime.fromisoformat(t), v) for t, v in zip(times, lv)]
    pts = [(t, v) for t, v in pts if start <= t <= start + dt.timedelta(hours=24)]
    if len(pts) > 1:
        vmin, vmax = min(v for _, v in pts), max(v for _, v in pts)
        span = (vmax - vmin) or 1
        xy = [(gx0 + (gx1-gx0)*j/(len(pts)-1), gy1 - (gy1-gy0)*(v-vmin)/span) for j, (_, v) in enumerate(pts)]
        d.line(xy, fill=0, width=4)
        d.ellipse([xy[0][0]-9, xy[0][1]-9, xy[0][0]+9, xy[0][1]+9], fill=0)
        d.text((gx0, gy1+6), "now", font=font("Regular", 20), fill=90)
        d.text((gx1, gy1+6), "+24h", font=font("Regular", 20), fill=90, anchor="ra")

    # Footer
    sr = dt.datetime.fromisoformat(daily["sunrise"][0]).strftime("%H:%M")
    ss = dt.datetime.fromisoformat(daily["sunset"][0]).strftime("%H:%M")
    d.text((M+4, H-M-14), f"Sunrise {sr}   ·   Sunset {ss}", font=font("Medium", 26), fill=40, anchor="ls")
    d.text((W-M-4, H-M-14), f"Updated {now.strftime('%H:%M')}", font=font("Regular", 24), fill=110, anchor="rs")
    return img

def main():
    out = sys.argv[sys.argv.index("--out")+1] if "--out" in sys.argv else "."
    data = sample() if "--sample" in sys.argv else fetch()
    img = render(data)
    os.makedirs(out, exist_ok=True)
    img.save(os.path.join(out, "preview.png"), optimize=True)
    # Kindle panel is portrait 1072x1448; rotate so the device sits landscape (buttons/USB on the right)
    img.rotate(90, expand=True).save(os.path.join(out, "dashboard.png"), optimize=True)
    write_clock_assets(out)

if __name__ == "__main__":
    main()
