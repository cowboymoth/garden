-- bar.lua : draws the Balatro score bar, 52 x 16 pixels.
-- Plain Lua with no dependencies, so the SAME file runs in the browser preview
-- (Mac) and, later, inside the Balatro mod (Windows).
--
-- Two ways in:   bar_event(kind, data)  "something happened in the game"
--                bar_frame(t)           "draw the screen at time t (seconds)"
-- bar_frame returns 832 colours, left to right then top to bottom, as 0xRRGGBB.
-- Written for both Lua 5.1 (Balatro) and 5.3 (browser): no //, no bit operators.

local W, H = 52, 16
local floor, max, min, sin, random = math.floor, math.max, math.min, math.sin, math.random

---------------------------------------------------------------- colours
-- BLUE and RED are the chips and mult colours; RED is a little purer than the
-- game's FE5F55, which washes out to pink on glowing pixels.
local WHITE, BLUE, RED = {255,255,255}, {0,145,255}, {254,62,50}
local GOLD, GREY, BLACK = {255,180,30}, {110,120,130}, {0,0,0}

local function mix(a, b, k)
  return { a[1]+(b[1]-a[1])*k, a[2]+(b[2]-a[2])*k, a[3]+(b[3]-a[3])*k }
end

---------------------------------------------------------------- canvas
local R, G, B = {}, {}, {}
local shake_x, shake_y = 0, 0

local function px(x, y, c, a)
  x, y = floor(x) + shake_x, floor(y) + shake_y
  if x < 0 or y < 0 or x >= W or y >= H then return end
  local i = y*W + x + 1
  a = a or 1
  R[i] = R[i] + (c[1]-R[i])*a
  G[i] = G[i] + (c[2]-G[i])*a
  B[i] = B[i] + (c[3]-B[i])*a
end

local function rect(x, y, w, h, c, a)
  for j = y, y+h-1 do for i = x, x+w-1 do px(i, j, c, a) end end
end

---------------------------------------------------------------- font (3x5, some glyphs wider)
local FONT = {
  A="010101111101101", B="110101110101110", C="011100100100011", D="110101101101110",
  E="111100110100111", F="111100110100100", G="011100101101011", H="101101111101101",
  I="111010010010111", J="001001001101010", K="101101110101101", L="100100100100111",
  O="010101101101010", P="110101110100100", Q="010101101110011", R="110101110101101",
  S="011100010001110", T="111010010010010", U="101101101101111", V="101101101101010",
  X="101101010101101", Y="101101010010010", Z="111001010100111",
  M="1000111011101011000110001", N="10011101101110011001", W="1000110001101011101110001",
  ["0"]="111101101101111", ["1"]="010110010010111", ["2"]="111001111100111",
  ["3"]="111001011001111", ["4"]="101101111001001", ["5"]="111100111001111",
  ["6"]="111100111101111", ["7"]="111001001010010", ["8"]="111101111101111",
  ["9"]="111101111001111", ["+"]="000010111010000", ["-"]="000000111000000",
  ["/"]="001001010100100", ["$"]="111100111001111", ["e"]="000111111100111",
  ["."]="00001", ["!"]="11101", ["'"]="11000", ["?"]="111001011000010", [" "]="0000000000",
}

local function text_w(s, k)
  k = k or 1
  local w = 0
  for i = 1, #s do
    local g = FONT[s:sub(i,i)] or FONT[" "]
    w = w + (#g/5 + 1)*k
  end
  return w - k
end

local function text(s, x, y, c, k, a)
  k = k or 1
  for n = 1, #s do
    local g = FONT[s:sub(n,n)] or FONT[" "]
    local gw = floor(#g/5)
    for j = 0, 4 do for i = 0, gw-1 do
      if g:sub(j*gw+i+1, j*gw+i+1) == "1" then rect(x+i*k, y+j*k, k, k, c, a) end
    end end
    if s:sub(n,n) == "$" then              -- an S with ticks poking out top and bottom
      rect(x+k, y-k, k, k, c, a); rect(x+k, y+5*k, k, k, c, a)
    end
    x = x + (gw+1)*k
  end
end

-- dark halo first, so numbers stay readable on top of fire
local function outlined(s, x, y, c, k)
  for dy = -1, 1 do for dx = -1, 1 do
    if dx ~= 0 or dy ~= 0 then text(s, x+dx, y+dy, BLACK, k, 0.45) end
  end end
  text(s, x, y, c, k)
end

local function centered(s, y, c, k, x0, w)
  x0, w = x0 or 0, w or W
  outlined(s, x0 + floor((w - text_w(s, k))/2), y, c, k)
end

---------------------------------------------------------------- numbers
-- Shorten a number until it fits `room` pixels: 98765 -> 98.7K -> 98K -> 3.4e12
local SUFFIX = { {1e9,"B"}, {1e6,"M"}, {1e3,"K"} }
local function trunc1(v) return string.format("%.1f", floor(v*10 + 1e-6)/10) end

local function num(v, room, k)
  if type(v) == "string" then return v end   -- the game shows "?" for hidden hands
  if v ~= v or v == math.huge then return "e999" end
  if v < 100 and v ~= floor(v) then return trunc1(v) end
  local s = string.format("%.0f", floor(v))
  if text_w(s, k) <= room then return s end
  if v < 1e12 then
    for _, u in ipairs(SUFFIX) do
      if v >= u[1] then
        s = trunc1(v/u[1]) .. u[2]
        if text_w(s, k) <= room then return s end
        return string.format("%.0f", floor(v/u[1])) .. u[2]
      end
    end
  end
  local e = floor(math.log(v)/math.log(10) + 1e-9)
  s = trunc1(v/10^e) .. "e" .. string.format("%d", e)
  if text_w(s, k) <= room then return s end
  return string.format("%.0f", floor(v/10^e)) .. "e" .. string.format("%d", e)
end

---------------------------------------------------------------- state
local S = { score=0, target=300, hands=4, discards=3, ante=1, money=4,
            left=0, color={0,145,255}, blind="SMALL BLIND" }
local mode, mode_t = "idle", 0      -- which screen, and when it started
local now, last = 0, nil
local hand = { name="", level=1, chips=0, mult=0 }
local pop                           -- the "+11" / "X3" message during scoring
local chip_hit, mult_hit = -9, -9   -- when each box last changed (for the flash)
local fire_want, fire = 0, 0        -- target and current flame strength, 0..10 like the game
local prize, best = 0, 0
local place = "SHOP"
local flame_t, flame_vel, flame_at = 0, 0, -1
-- `wild` is 0..1: how absurd this hand is, on top of ordinary fire. 0 up to 10x
-- the blind, then climbing smoothly to 1 at a million times the blind.
local wild_want, wild = 0, 0
local spread = 1                    -- 0: flames sit on the two boxes, 1: they fill the screen
local snap, wipe_t = nil, -9        -- the picture being wiped away after a discard
local shot = {}                     -- the last picture drawn
local pack = { kind="Standard", n=3 }
local joker_in = false              -- does the Joker show up on the payout screen?

local got = nil                     -- a joker he just got: { name, t }

local function go(m) mode, mode_t = m, now end

-- Balatro's own rule: fire starts when this one hand is worth the whole blind,
-- and its size is log base 5 of the points, minus 2.
local function check_fire()
  fire_want, wild_want = 0, 0
  if type(hand.chips) ~= "number" or type(hand.mult) ~= "number" then return end
  local v = hand.chips * hand.mult
  if S.target > 0 and v >= S.target then
    fire_want = min(10, max(0, math.log(v)/math.log(5) - 2))
    wild_want = max(0, min(1, (math.log(v/S.target)/math.log(10) - 1)/5))
  end
end

function bar_event(kind, d)
  d = d or {}
  -- moving on cuts a joker's animation short; just landing back in the shop doesn't
  if kind ~= "state" and not (kind == "shop" and not d.place or kind == "shop" and d.place == "SHOP" or kind == "pack" and d.again) then got = nil end
  if kind == "joker" then got = { name=d.name, t=now }; return end
  if kind == "state" then
    for k, v in pairs(d) do S[k] = v end
    if d.r then S.color = { d.r, d.g, d.b } end
  elseif kind == "idle" then
    fire_want = 0; go("idle")
  elseif kind == "blind" then
    fire_want = 0; fire = 0; go("blind")
  elseif kind == "select" then
    hand = { name=d.name, level=d.level, chips=d.chips, mult=d.mult }
    fire_want, fire, flame_vel = 0, 0, 0; pop = nil
    if mode ~= "select" then go("select") end
  elseif kind == "step" then        -- one card or joker triggers
    if d.chips ~= hand.chips then chip_hit = now end
    if d.mult ~= hand.mult then mult_hit = now end
    hand.chips, hand.mult = d.chips, d.mult
    pop = { s=d.label, blue=(d.side == "chips"), t=now }
    if mode ~= "scoring" then go("scoring") end
    check_fire()
  elseif kind == "label" then       -- the game's own wording, e.g. "X3" not "+8"
    if pop and now - pop.t < 0.5 then pop.s = d.label end
  elseif kind == "total" then       -- S.score and S.left then follow the game live
    S.left = d.gain; go("total")
  elseif kind == "beaten" then prize = d.prize; if mode ~= "beaten" then joker_in = fire > 1; go("beaten") end
  elseif kind == "shop" then fire_want = 0; place = d.place or "SHOP"; fire = 0; go("shop")
  elseif kind == "discard" then snap, wipe_t = shot, now
  elseif kind == "pack" then
    fire, fire_want = 0, 0; pack = { kind=d.pack, n=max(1, min(5, d.n or 3)) }
    go("pack"); if d.again then mode_t = now - 9 end     -- same pack, already open
  elseif kind == "menu" then fire_want = 3.2; go("menu")
  elseif kind == "gameover" then fire_want = 0; best = d.best; fire = 0; go("gameover")
  end
end

---------------------------------------------------------------- fire
-- Balatro's flames, not realistic ones: flat, hard-edged blobs in the colour of
-- the box below, with lighter tips. This follows the maths of the game's own
-- flame effect, worked out for our few pixels instead of on a graphics card.
local cos, sqrt = math.cos, math.sqrt
local FC = {}                                 -- flame colour per pixel, or false
for i = 1, W*H do FC[i] = false end
local BLUE_TIP, RED_TIP = {92,211,92}, {255,158,26}

-- u, v: position in the flame's own square (0,0 is the middle, v grows down)
local function flame_at_point(u, v, t, id, I, base, tip)
  local k = 1 + 0.01*sin(-1.123*u + 0.2*t)*cos(5.3332*v + 0.931*t)
  local x0, y0 = u*k, v*k
  local scale = 7.5 + 3/(2 + 2*I)
  local up = 4*t + 1.781*id
  local x, y = x0*scale, y0*scale + up
  local speed = 20.781*id + sin(t + id)*cos(t*0.151 + id)
  local x2, y2 = 0, 0
  for i = 0, 4 do                             -- swirl the space five times
    local l = sqrt(x*x + y*y)
    local w = 0.3*(cos(l*0.411) + 0.3344*sin(l) - 0.23*cos(l))
    x2, y2 = x2 + x + 0.05*y2 + w, y2 + y + 0.05*x2 + w
    x, y = x + 0.5*cos(cos(y2) + speed*0.0812)*sin(3.22 + x2 - speed*0.1531),
           y + 0.5*sin(-x2*1.21222 + 0.113785*speed)*cos(y2*0.91213 - 0.13582*speed)
  end
  local dx, dy = x/scale*5, (y - up)/scale*5
  local s = max(0, (sqrt(dx*dx + dy*dy) + 0.1*(sqrt(x0*x0 + y0*y0) - 0.5)) * 2/(2 + 0.2*I))
  s = s + max(0, 2 - 0.3*I)*max(0, 2*(y0-0.5)*(y0-0.5))
  local au = u < 0 and -u or u
  if au > 0.4 then s = s + 10*(au - 0.4) end
  local e = sqrt((u*0.19)^2 + (v-0.1)^2)      -- always solid right at the base
  if e < min(0.1, I*0.5) and s > 1 then s = s + min(8.5, I*10)*(e - 0.1) end
  if s > 1 then return false end
  local d = 0.12 - v
  if d <= 0 then return base end
  local m = 1 + (-2 + 0.5*I*s)*d              -- darker core, bright edge
  return { min(255, max(0, (base[1]*(1-0.5*d) + 2.5*d*tip[1])*m)),
           min(255, max(0, (base[2]*(1-0.5*d) + 2.5*d*tip[2])*m)),
           min(255, max(0, (base[3]*(1-0.5*d) + 2.5*d*tip[3])*m)) }
end

local function step_fire(dt)
  while dt > 0 do                             -- same springy growth as the game
    local d = min(dt, 1/60); dt = dt - d
    local keep = math.exp(-0.4*d)
    flame_t = flame_t + d*(1 + fire_want*0.16 + wild*0.8)
    if flame_vel < 0 then flame_vel = flame_vel*(1 - 10*d) end
    flame_vel = (1-keep)*(fire_want - fire)*d*25 + keep*flame_vel
    fire = max(0, fire + flame_vel)
    -- absurdity builds a little behind the flames, so each joker visibly adds to it
    wild = wild + ((fire_want > 0 and wild_want or 0) - wild)*(1 - math.exp(-3.5*d))
    if fire < 0.1 then wild = 0 end
    local to = mode == "scoring" and 0 or 1
    spread = to == 0 and 0 or min(1, spread + d*4)
  end
end

-- rainbow colour, like the game's Polychrome cards
local function rainbow(h)
  h = (h % 1)*6
  local f = h % 1
  if h < 1 then return {255, 255*f, 40} elseif h < 2 then return {255*(1-f), 255, 40}
  elseif h < 3 then return {40, 255, 255*f} elseif h < 4 then return {40, 255*(1-f), 255}
  elseif h < 5 then return {255*f, 40, 255} else return {255, 40, 255*(1-f)} end
end
local function sheen(x, y) return rainbow(x/60 + y/38 - now*0.45 + 0.08*sin(y*0.5 + now*2)) end

-- how strongly a stage of the madness shows, as `wild` climbs from a to b
local function stage(a, b)
  local k = max(0, min(1, (wild-a)/(b-a)))
  return k*k*(3-2*k)
end

local function draw_fire()
  if fire < 0.1 then return end
  local e = spread*spread*(3-2*spread)
  local poly, flood = stage(0.08, 0.95), stage(0.15, 0.6)
  if now - flame_at > 0.045 or now < flame_at then
    flame_at = now
    -- strength rises quickly at first and never quite tops out, so there is always
    -- visible room for a bigger hand
    local I = 10*(1 - math.exp(-fire/5.5)) + 2.5*wild
    local w = floor(23 + 3*max(e, flood) + 0.5)     -- wide enough to close the middle gap
    for i = 1, W*H do FC[i] = false end
    for side = 0, 1 do
      local left = side == 0 and 0 or W - w
      local base = side == 0 and BLUE or RED
      local tip = side == 0 and BLUE_TIP or RED_TIP
      for y = 0, 13 do
        local v0 = 0.1 - (5.5 - y)*0.07             -- sitting on the boxes
        local v1 = 0.16 - (13 - y)*0.041            -- filling the screen
        local v = v0 + (v1 - v0)*e
        for i = 0, w-1 do
          local u = (i - (w-1)/2)/w*(0.82 - 0.1*flood)
          local c = v > 0.12 and e < 0.5 and base or flame_at_point(u, v, flame_t, side == 0 and 3.3 or 7.9, min(12, I), base, tip)
          -- the rainbow starts at the tips and works its way down as hands get sillier
          local p = max(0, min(1, poly*2.2 - y/(e < 0.5 and 9 or 13)))
          if c and p > 0 then
            local lum = max(c[1], c[2], c[3])/255
            c = mix(c, mix(BLACK, sheen(left+i, y), 0.45 + 0.55*lum), p*0.9)
          end
          FC[y*W + left + i + 1] = c
        end
      end
    end
  end
  for y = 0, 13 do for x = 0, W-1 do
    local c = FC[y*W + x + 1]
    -- behind the boxes only once the fire has flooded over them
    if c and (y < 6 or e > 0 or flood > 0) then px(x, y, c, (y < 6 or e > 0) and 1 or flood) end
  end end
  -- embers: a few at first, a storm at the top
  for i = 1, floor(28*wild^0.7 + 0.5) do
    local life = (now*(0.55 + (i*37 % 10)/14) + i*0.618) % 1
    local x = (i*29 + floor(now*0.55 + i*0.618)*17) % W + sin(now*3 + i)*2
    px(x, 13 - life*16, mix(poly > 0.3 and sheen(x, i*3) or {255,190,70}, WHITE, 0.45), 1 - life*0.6)
  end
end

-- text whose letters float up and down in a slow wave
local function floaty(s, x, y, c, k)
  for i = 1, #s do
    local ch = s:sub(i, i)
    text(ch, x, y + floor(0.75*sin(now*1.9 - i*0.9) + 0.5), c, k)
    x = x + text_w(ch, k) + (k or 1)
  end
end

---------------------------------------------------------------- pieces
local function progress(preview)
  local full = S.target > 0 and S.score/S.target or 0
  local n = min(W, full*W)
  local won = full >= 1
  local c = won and GOLD or S.color
  rect(0, 14, W, 2, BLACK)
  for x = 0, W-1 do
    local a = max(0, min(1, n - x))
    local shine = 0.82 + 0.18*sin(x*0.35 - now*4)
    if won and wild > 0.45 then c = mix(GOLD, sheen(x, 0), stage(0.45, 0.95)) end
    local col = mix(mix(BLACK, S.color, 0.16), mix(BLACK, c, shine), a)
    px(x, 14, mix(col, WHITE, 0.22*a)); px(x, 15, col)
  end
  -- ghost: what the selected cards are worth before any bonuses
  if type(preview) == "number" and preview > 0 and not won then
    local e = min(W, n + preview/S.target*W)
    local a = 0.38 + 0.22*sin(now*6)
    for x = floor(n), W-1 do
      if x < e then rect(x, 14, 1, 2, WHITE, a) end
    end
  end
end

local function box(x, w, value, c, hit)
  local f = max(0, 1 - (now-hit)/0.22)       -- flash that fades
  local grow = f > 0.55 and 1 or 0           -- and a 1px "bump"
  rect(x, 6-grow, w, 7+grow, mix(c, WHITE, f*0.6), 1 - 0.8*stage(0.15, 0.6)*min(1, fire)*(1-f))
  local s = num(value, w-2)
  outlined(s, x + floor((w - text_w(s))/2), 7-grow, WHITE)
end

local function times(c)
  px(25,8,c); px(27,8,c); px(26,9,c); px(25,10,c); px(27,10,c)
end

local function count(n) return n > 9 and "+" or string.format("%d", n) end

-- `side` 0..1: how far the boxes are tucked in to make room for the counters
local function boxes(side)
  local w = floor(23 - 5*side + 0.5)
  box(23-w, w, hand.chips, BLUE, chip_hit)
  times(RED)
  box(29, w, hand.mult, RED, mult_hit)
end

local LEVEL = { {150,160,170}, {90,170,255}, {80,220,130}, {255,200,60}, {255,130,40}, {255,80,80}, {210,110,255} }

local function chip_icon(cx, cy, r, c)       -- spinning blind token
  for y = -r, r do for x = -r, r do
    local d = math.sqrt(x*x + y*y)
    if d <= r + 0.3 then
      local ang = math.atan2 and math.atan2(y, x) or math.atan(y, x)
      local col = c
      if d > r - 1.6 then col = sin(ang*4 + now*3) > 0.15 and WHITE or mix(c, BLACK, 0.35)
      elseif d < r - 3 then col = mix(c, WHITE, 0.35) end
      px(cx+x, cy+y, col)
    end
  end end
end

---------------------------------------------------------------- the Joker, 15 x 15
local JOKER = {
  "...RRR...BBB...", "..RRRRR.BBBBB..", ".RRRRRRRBBBBBB.", ".RR.RRRRBBB.BB.",
  "....RRRRBBB....", "...GGGGGGGGG...", "...WWWWWWWWW...",
  "..WWWKWWWKWWW..", "..WWKWKWKWKWW..", "..WWWWWRWWWWW..", "..WRWWWWWWWRW..",
}
local MOUTH_SHUT = { "..WRRRRRRRRRW..", "...WRRRRRRRW...", "....WWWWWWW....", "..............." }
local MOUTH_OPEN = { "..WRTTTTTTTRW..", "..WRKKKKKKKRW..", "...WRKRRRKRW...", "....WWWWWWW...." }
local JC = { R={240,50,45}, B={30,120,255}, G=GOLD, W={215,205,190}, K={25,10,30}, T={255,255,255} }

local function joker(x, y, laughing)
  local open = laughing and sin(now*17) > 0
  local bob = open and -1 or 0
  y = y + (laughing and bob + 1 or 0)
  local function rows(t, y0)
    for j, row in ipairs(t) do for i = 1, 15 do
      local c = JC[row:sub(i,i)]
      if c then px(x+i-1, y0+j-1, c) end
    end end
  end
  rows(JOKER, y); rows(open and MOUTH_OPEN or MOUTH_SHUT, y+11)
  local l, r = sin(now*9) > 0 and 1 or 0, sin(now*9+2) > 0 and 1 or 0   -- hat bells swing
  rect(x + l, y+4, 2, 2, GOLD); rect(x+13 - r, y+4, 2, 2, GOLD)
end

---------------------------------------------------------------- buying a joker
-- Three to four seconds of nonsense for each notable joker. Every other joker gets a
-- shared one: the card drops in, flips over and shows its name.
-- Each function draws the whole screen; t = seconds since he got the joker.
local JK, jk_name, jk_clock = {}, nil, nil
do
local FACE_ROWS = {}
for i = 1, 11 do FACE_ROWS[i] = JOKER[i] end
for i = 1, 4 do FACE_ROWS[11+i] = MOUTH_SHUT[i] end
local abs, cos, pi = math.abs, math.cos, math.pi
local PINK, GREEN, SKY = {255,130,170}, {60,210,90}, {110,210,255}
local function clamp(v) return max(0, min(1, v)) end
local function ease(v) v = clamp(v); return 1 - (1-v)^3 end
-- same "random" number every frame, so scattered things stay put
local function rnd(i) local v = sin(i*127.1)*43758.5; return v - floor(v) end

local function face_at(i, j) local r = FACE_ROWS[j]; return r and JC[r:sub(i,i)] end
-- the joker's head at any size; f(colour, column, row) can recolour or hide pixels
local function jok(x, y, s, f)
  local n = max(1, floor(15*s + 0.5))
  for j = 0, n-1 do for i = 0, n-1 do
    local a, b = floor((i+0.5)*15/n) + 1, floor((j+0.5)*15/n) + 1
    local c, al = face_at(a, b), 1
    if c and f then c, al = f(c, a, b) end
    if c then px(x+i, y+j, c, al) end
  end end
end
local function spr(rows, x, y, pal, flip)
  for j, r in ipairs(rows) do for i = 1, #r do
    local c = pal[r:sub(i,i)]
    if c then px(x + (flip and #r-i or i-1), y+j-1, c) end
  end end
end
local function line(x, y, a, n, c, al) for s = 0, n do px(x + cos(a)*s + 0.5, y + sin(a)*s + 0.5, c, al) end end
local function seg(x1, y1, x2, y2, k, c, al)
  local n = max(abs(x2-x1), abs(y2-y1), 1)
  for s = 0, floor(n*k) do px(x1 + (x2-x1)*s/n + 0.5, y1 + (y2-y1)*s/n + 0.5, c, al) end
end
local function disc(cx, cy, r, c, al)
  for y = floor(cy-r), floor(cy+r+1) do for x = floor(cx-r), floor(cx+r+1) do
    if (x-cx)^2 + (y-cy)^2 <= r*r then px(x, y, c, al) end
  end end
end
local function stars(t, speed) for i = 1, 16 do px((rnd(i)*W - t*speed*(0.5+rnd(i+50))) % W, rnd(i+99)*H, WHITE, 0.25 + 0.45*abs(sin(t*3+i))) end end
local function glitter(t, c, n) for i = 1, n or 8 do local k = floor(t*6) + i*31; px(rnd(k)*W, rnd(k+7)*H, c, 0.9) end end
local function flash(k, c) if k > 0 then rect(0, 0, W, H, c or WHITE, min(1, k)*0.8) end end
local function big(s, x, y, c, t) if t > 0 then outlined(s, x, y - (t < 0.12 and 1 or 0), t < 0.2 and WHITE or c, 2) end end
-- brightness of each part of his face, so he still reads when drawn in one colour
local TONE = { [JC.R]=0.5, [JC.B]=0.3, [JC.G]=1, [JC.W]=0.85, [JC.K]=0.02, [JC.T]=1 }
local function tone(c, r, g, b) local v = TONE[c] or 0.8; return { r*v, g*v, b*v } end

local function banana(t, skin, dark, at)
  local p = ease((t-0.45)/0.7)
  local x, wob = at or 24, t < 0.45 and floor(sin(t*30)*1.2 + 0.5) or 0
  if p > 0 then rect(x, 2, 5, 9, {255,244,205}); px(x+2, 1, {255,244,205}); rect(x+4, 3, 1, 8, {225,205,150}) end
  if p == 0 then                                                   -- unpeeled: a proper curve
    for y = 1, 14 do local bend = (y-7.5)^2/9; local w = (y < 3 or y > 13) and 2 or 5; rect(x+wob+bend-1, y, w, 1, y == 1 and dark or skin); if w == 5 then px(x+wob+bend-1, y, dark) end end
  else rect(x-1, 9, 7, 6, skin); rect(x+5, 9, 1, 6, dark); rect(x+1, 15, 3, 1, dark) end
  if p > 0 then for k = 0, 1 do                                    -- the skin folds outward and down
    line(x-1, 9+k, -pi/2 - p*2.3, 8, k == 0 and skin or dark); line(x+5, 9+k, -pi/2 + p*2.3, 8, k == 0 and skin or dark)
  end end
end
JK["Gros Michel"] = function(t) banana(t, {255,220,40}, {170,125,20}, 10); big("+15", 28, 3, RED, t-1.25) end
JK["Cavendish"] = function(t)
  banana(t, GOLD, {200,110,10}); if t > 1.1 then glitter(t, {255,240,150}, 7); big("X3", 37, 3, RED, t-1.2); flash(1 - (t-1.1)/0.25, GOLD) end
end
JK["Hologram"] = function(t)
  local on = clamp(t/1.1)
  rect(14, 15, 24, 1, SKY); for y = 0, 14 do local w = floor((15-y)*0.4); rect(18+w, y, 16-2*w, 1, SKY, 0.07) end
  local shift = {}; for j = 1, 15 do shift[j] = random() < 0.35*(1.03-on) and random(-5, 5) or 0 end
  jok(18, 0, 1, function(c, i, j)
    if random() > on + 0.15 then return end
    local v = (TONE[c] or 0.8) + 0.05; if (j + floor(t*7)) % 5 == 0 then v = v*0.5 end
    local x = 18 + i-1 + shift[j]; px(x, j-1, {70*v, 200*v, 255*v}); return nil
  end)
end
JK["Blueprint"] = function(t)
  rect(0, 0, W, H, {12,45,130}); for x = 2, W-1, 6 do rect(x, 0, 1, H, WHITE, 0.09) end; for y = 3, H-1, 6 do rect(0, y, W, 1, WHITE, 0.09) end
  jok(6, 0, 1)
  local edge, fill = clamp((t-0.3)/1.0)*17, clamp((t-1.45)/0.4)*17
  jok(31, 0, 1, function(c, i, j)
    if i <= fill then return tone(c, 200, 225, 255) end               -- then shaded in
    if i > edge then return end                                       -- first the outline, in white pencil
    if not (face_at(i-1, j) and face_at(i+1, j) and face_at(i, j-1) and face_at(i, j+1)) or c == JC.K then return WHITE, 0.95 end
  end)
  if edge < 16 then local y = 7 + floor(sin(t*22)*5); px(31+edge, y, GOLD); px(32+edge, y-1, GOLD); px(33+edge, y-2, PINK) end
end
local PIP = { {{5,5}}, {{2,2},{8,8}}, {{2,2},{5,5},{8,8}}, {{2,2},{8,2},{2,8},{8,8}}, {{2,2},{8,2},{5,5},{2,8},{8,8}}, {{2,2},{8,2},{2,5},{8,5},{2,8},{8,8}} }
JK["Oops! All 6s"] = function(t)
  for d = 0, 1 do
    local land = 0.95 + d*0.25; local p = clamp(t/land)
    local x = d == 0 and -14 + 24*p or 54 - 23*p
    local y = 2 - floor(abs(sin(p*pi*2.5))*7*(1-p) + 0.5)
    local n = p < 1 and random(1, 6) or 6
    rect(x, y+1, 13, 11, {40,170,80}); rect(x+1, y, 11, 13, {40,170,80})
    for _, q in ipairs(PIP[n]) do rect(x+q[1]+0, y+q[2]+0, 2, 2, WHITE) end
    if p == 1 and t-land < 0.2 then rect(x, y, 13, 13, WHITE, 0.6) end
  end
end
local ROCKET = { "..R..", ".RRR.", ".WWW.", ".WBW.", ".WWW.", ".WWW.", "RWWWR", "R.G.R" }
local RP = { R=RED, W={225,225,235}, B=BLUE, G=GREY }
JK["Rocket"] = function(t)
  stars(t, 0)
  local up = max(0, t-0.8); local y = 7 - floor(up*up*17); local x = 24 + (t < 0.95 and random(0,1) or 0)
  spr(ROCKET, x, y, RP)
  if t > 0.25 then for i = 0, 5 do local w = max(0, 2 - floor(i/2)); rect(x+2-w+random(0,1), y+8+i, w*2+1, 1, i < 2 and {255,240,170} or i < 4 and GOLD or RED) end end
  if t > 0.4 then local s = min(1.6, t-0.4); for i = 1, 12 do disc(26 + (rnd(i)-0.5)*44*s*0.7, 15 - rnd(i+20)*3, 1 + rnd(i+9)*1.6, {170,170,180}, 0.4*clamp(2.2-t)) end end
end
JK["Space Joker"] = function(t)
  stars(t, 26)
  disc(9, 10, 4.3, {215,110,60}); rect(6, 8, 7, 1, {240,150,90}); rect(6, 12, 6, 1, {165,75,45})
  rect(1, 10, 17, 1, {250,215,140}); px(0, 11, {250,215,140}); px(18, 9, {250,215,140})
  local x, y = 56 - t*32, floor(sin(t*3.5)*1.4 + 0.5)
  disc(x+7, y+7, 9, SKY, 0.16); jok(x, y, 1)
  for a = 0, 60 do local q = a*pi/30; px(x+7+cos(q)*9+0.5, y+7+sin(q)*8.6+0.5, SKY, 0.75) end
  rect(x+2, y+2, 2, 1, WHITE); px(x+1, y+3, WHITE)
end
JK["Ramen"] = function(t)
  local p = clamp((t-0.4)/1.3); local foot = 12 - p*p*18
  for n = 0, 5 do for y = 0, floor(foot) do px(20 + n*2.4 + sin(y*0.8 - t*16 + n)*1.1, y, n % 2 == 0 and {255,225,130} or {240,190,90}) end end
  rect(14, 9, 24, 2, {255,235,200}); rect(15, 11, 22, 2, RED); rect(17, 13, 18, 2, {190,35,30}); rect(21, 15, 10, 1, {140,25,25})
  if p < 1 then rect(17, 9, 18, 1, {225,150,60}) else for i = 0, 2 do px(22+i*4+sin(t*8+i), 7 - (t*9+i*2)%6, WHITE, 0.4) end end
end
local SKULL = { "..WWWWWWW..", ".WWWWWWWWW.", "WWWWWWWWWWW", "WKKKWWWKKKW", "WKRKWWWKRKW", "WKKKWWWKKKW", "WWWWWKWWWWW", ".WWWWWWWWW.", "..WKWKWKW.." }
local SP = { W={235,230,215}, K={20,10,25}, R=RED }
JK["Mr. Bones"] = function(t)
  local y = floor((1 - ease(t/0.6))*16); local jaw = t > 0.7 and floor(t*9) % 2 * 2 or 0
  spr(SKULL, 20, y, SP); rect(22, y+10+jaw, 7, 1, SP.W); rect(23, y+11+jaw, 5, 1, SP.W); for i = 0, 2 do px(23+i*2, y+9+jaw, SP.W) end
  if t > 0.7 then text("CLAK", 1, 2 + jaw, GREY); text("CLAK", 35, 9 - jaw, GREY) end
end
JK["Ice Cream"] = function(t)
  local m = clamp((t-0.5)/1.5)
  for j = 0, 7 do rect(23+floor(j/2), 8+j, 7-2*floor(j/2), 1, (j % 2 == 0) and {215,150,75} or {180,115,50}) end
  local r = 4.6*(1 - m*0.75); disc(26, 8 - r*0.9, r, {255,175,200}); disc(25, 7.2 - r, r*0.4, {255,225,235})
  if m < 0.7 then disc(27, 7 - r*1.9, 1, RED) end
  for i = 0, 3 do local d = (t*1.3 + i*0.27) % 1; if m > 0 then px(23 + i*2, 8 + d*7, {255,175,200}) end end
  local w = floor(m*17); rect(26-w, 15, w*2+1, 1, {255,175,200}); if m > 0.5 then rect(26-floor(w*0.6), 14, floor(w*1.2), 1, {255,175,200}, 0.8) end
end
local BAT = { { "V..V.....V..V", "VVVVV.V.VVVVV", ".VVVVVVVVVVV.", "...VVRVRVV...", ".....VVV....." }, { ".....V.V.....", "...VVVVVVV...", ".VVVVRVRVVVV.", "VVV..VVV..VVV", "V.....V.....V" } }
JK["Vampire"] = function(t)
  if t < 1.35 then return spr(BAT[floor(t*8) % 2 + 1], -14 + t*28, 5 + floor(sin(t*6)*3), { V={150,90,215}, R={255,230,60} }) end
  local s = t - 1.35                                                -- poof: it was him all along
  rect(0, 0, W, H, {120,5,20}, 0.55*clamp(s*4))
  for x = 0, 14 do local h = 15 - abs(x-7)*0.4; rect(19+x, 16-h*0.6, 1, 10, {45,15,60}) end
  jok(19, 0, 1, function(c) return c == JC.K and {255,40,40} or c == JC.W and {205,215,205} or c end)
  if s > 0.3 then rect(23, 13, 1, 3, WHITE); rect(29, 13, 1, 3, WHITE); px(24, 13, WHITE); px(28, 13, WHITE) end
  if s < 0.35 then for i = 1, 9 do disc(26 + (rnd(i)-0.5)*26*(0.5+s), 8 + (rnd(i+9)-0.5)*14, 3.5 - s*7, {190,160,220}, 0.8) end end
end
JK["Wee Joker"] = function(t)
  local s = 3.4*(1 - ease(t/1.3)) + 0.14; local n = 15*s
  if t < 1.35 then jok(26 - n/2, 8 - n/2 + (s < 1 and 0 or 0), s)
  else local hop = floor(abs(sin((t-1.35)*9))*3); rect(25, 13-hop, 1, 1, RED); rect(26, 13-hop, 1, 1, BLUE); rect(25, 14-hop, 2, 1, {225,215,200}); text("HI", 30, 9 - (hop > 1 and 1 or 0), WHITE, 1, clamp((t-1.5)*5)) end
end
JK["Invisible Joker"] = function(t)
  local a = clamp(1.25 - t); jok(18, 0, 1, function(c) return c, a end)
  if t > 0.7 and not (t > 1.9 and t < 2.02) then                     -- two eyes: look left, look right, blink
    local look = t < 1.2 and 2 or t < 1.55 and 1 or 3
    for _, x in ipairs{19, 27} do rect(x, 6, 6, 4, WHITE, clamp((t-0.7)*4)); rect(x+look, 7, 2, 2, BLACK) end
  end
end
local function legend(name)
  return function(t)
    for y = 0, H-1 do for x = 0, W-1 do
      local a = math.atan((y-7.5)/(x-7.5+0.01)); if sin(a*10 + t*5) > 0.2 then px(x, y, GOLD, 0.35*clamp(t*2)) end
    end end
    jok(0, floor((1-ease(t/0.5))*-16), 1); local x = 16 + floor((36 - text_w(name))/2)
    outlined(name, x, 3, mix(GOLD, WHITE, 0.5 + 0.5*sin(t*9))); if t > 0.8 then outlined("LEGEND", 23, 10, WHITE) end
    glitter(t, {255,240,170}, 9); flash(1 - t/0.35, GOLD)
  end
end
JK["Caino"] = legend("CANIO"); JK["Triboulet"] = legend("TRIBOULET"); JK["Yorick"] = legend("YORICK"); JK["Chicot"] = legend("CHICOT"); JK["Perkeo"] = legend("PERKEO")
JK["Popcorn"] = function(t)
  for i = 1, 22 do local s = t - 0.25 - i*0.07
    if s > 0 then local x, y = 26 + (rnd(i)-0.5)*46*s, 9 - s*26*(0.7+rnd(i+40)*0.5) + s*s*30; px(x, y, {255,250,225}); px(x+1, y, {255,235,170}); px(x, y+1, WHITE) end end
  for i = 0, 10 do rect(21+i, 8, 1, 8, i % 4 < 2 and RED or WHITE) end; for i = 0, 5 do px(21+i*2, 7, {255,245,200}) end
end
JK["Egg"] = function(t)
  local w = t < 1 and floor(sin(t*20)*1.4*t + 0.5) or 0; local up = ease((t-1.1)/0.3)*5
  if t > 1.1 then disc(26, 8-up/2, 3.4, {255,220,60}); px(25, 7-up/2, BLACK); px(27, 7-up/2, BLACK); px(26, 8-up/2, {255,120,30}); px(29+floor(t*8)%2, 8-up/2, {255,220,60}); px(22-floor(t*8)%2, 8-up/2, {255,220,60}) end
  for y = 2, 15 do local r = 5.4*sqrt(max(0, 1 - ((y-9.2)/(y < 9 and 7.6 or 6.2))^2))
    if t < 1.1 or y > 9 + (floor(r) % 2) then rect(floor(26-r+0.5)+w, y, floor(2*r+0.5), 1, {250,235,210}) end end
  if t > 0.55 and t < 1.1 then for i = 0, floor((t-0.55)*20) do px(21+i+w, 8 + i % 2, {120,90,60}) end end
  if t > 1.4 then text("CHEEP", 32, 1, {255,220,60}) end
end
JK["Burglar"] = function(t)
  local cx = t < 1.3 and 4 + abs(sin(t*2.6))*42 or 26; cx = t < 1.3 and cx or 26
  local r = t < 1.3 and 6 or 6 + ease((t-1.3)/0.3)*6
  jok(18, 0, 1, function(c, i, j) if (18+i-1-cx)^2 + (j-1-8)^2 < r*r then return (j == 8 or j == 9) and not (c == JC.K) and {30,30,40} or c end end)
  for y = 0, H-1 do for x = 0, W-1 do if (x-cx)^2 + (y-8)^2 < r*r then px(x, y, {255,240,160}, 0.22) end end end
  if t > 1.5 then outlined("!", 39, 2, RED, 2) end
end
JK["Golden Joker"] = function(t)
  jok(4, floor((1-ease(t/0.4))*16), 1, function(c, i, j) local g = abs(i + j*0.5 - (t*26 - 8)) < 2; return g and WHITE or tone(c, 255, 190, 45) end)
  big("+$4", 23, 4, GOLD, t-0.8); if t > 0.8 then glitter(t, GOLD, 6) end
end
local CAT = { "W.........W", "WW.......WW", "WPWWWWWWWPW", "WWWWWWWWWWW", "WWKWWWWWKWW", "WKWKWWWKWKW", "WWWWWPWWWWW", ".WWWWWWWWW.", ".RRRRGRRRR.", ".WWWGGGWWW.", "WWWWWGWWWWW", "WWWWWWWWWWW", "WWWWWWWWWWW" }
JK["Lucky Cat"] = function(t)
  spr(CAT, 20, 3, { W={240,235,225}, P=PINK, K={40,25,40}, R=RED, G=GOLD })
  local up = sin(t*11) > 0; rect(31, up and 3 or 7, 3, up and 6 or 3, {240,235,225}); rect(31, up and 2 or 10, 3, 2, up and {240,235,225} or PINK)
  for i = 1, 7 do local x = rnd(i)*W; if x < 18 or x > 35 then local y = (t*20 + rnd(i+5)*24) % 24 - 4; rect(x, y, 2, 3, GOLD); px(x, y, WHITE) end end
end
JK["8 Ball"] = function(t)
  local p = ease(t/1.3); local x, a = -9 + 35*p, (1-p)*-9
  disc(x, 8, 7.6, {75,70,105}); disc(x, 8, 6.7, {28,26,44}); px(x-3, 3, WHITE); px(x-4, 4, WHITE, 0.6)
  local dx, front = sin(a)*4.5, cos(a) > -0.1
  if front then disc(x+dx, 8, 3.7, WHITE); if abs(dx) < 1.6 then text("8", floor(x+dx)-1, 6, BLACK) end end
  if t > 1.35 then for i = 0, 7 do local d = 10 + (t-1.35)*14; px(26+cos(i*pi/4)*d, 8+sin(i*pi/4)*d*0.8, {190,120,255}) end end
end
JK["Stuntman"] = function(t)
  local s = t - 0.55
  for i = 0, 7 do local k = s > 0 and s < 0.12 and -1 or 0; rect(1+i+k, 12-floor(i*0.6), 2, 4, {120,120,140}) end; disc(3, 14, 2, {90,60,40})
  if t < 0.55 then px(0, 10 - floor(t*4)%2, GOLD); px(1, 10, RED) end
  if s > 0 and s < 0.25 then disc(11, 7, 3+s*8, {255,230,150}, 0.8-s*2.5) end
  if s > 0 then local p = min(1, s/1.0); local x, y = 9 + p*34, 7 - sin(p*pi)*8 + p*3
    for i = 1, 6 do local q = max(0, p - i*0.05); disc(12 + q*34, 10 - sin(q*pi)*8 + q*3, 1, GREY, 0.5 - i*0.07) end
    if p < 1 then local up = floor(t*8) % 2 == 0; jok(x, y, 0.5, not up and function(_, i, j) return face_at(i, 16-j) end or nil) end end
  if s > 1 then local q = s-1; for i = 1, 16 do local a = i*pi/8; px(46+cos(a)*q*26, 11+sin(a)*q*16, i % 2 == 0 and GOLD or RED, clamp(1.2-q)) end; outlined("BAM!", 20, 2, WHITE) end
end
local BRAIN = { "....PPPPPP...", "..PPPDPPDPPP.", ".PPDPPDPPPDPP", "PPPPDPPDPPPPP", "PDPPPPDPPDDPP", "PPDDPPPPDPPPP", ".PPPPDPPPPDP.", "..PPPPDPPPP..", ".....PPPP....", "......PP....." }
JK["Brainstorm"] = function(t)
  local z = t > 0.6 and (floor(t*8) % 3 == 0); if z then flash(0.25, SKY) end
  spr(BRAIN, 19, 5 - (z and 1 or 0), { P=z and WHITE or PINK, D={190,70,115} })
  rect(12, 0, 28, 2, {90,95,115}); rect(16, 2, 20, 1, {70,75,95})
  if z then for k = 0, 1 do local x = k == 0 and 14 or 37; for y = 3, 15 do px(x, y, {255,245,140}); x = x + random(-1, 1) end end end
end
JK["Baron"] = function(t)
  local fall = t < 0.5 and -8 + (t/0.5)^2*8 or -floor(max(0, sin((t-0.5)*11)*2.4*max(0, 1.05-t)) + 0.5)
  rect(18, 5, 16, 11, {240,235,220}); text("K", 23, 6, RED, 2)
  local C = { "G..G..GG..G..G", "GG.GG.GG.GG.GG", "GGGGGGGGGGGGGG", "GRGGGGBBGGGGRG", "OOOOOOOOOOOOOO" }
  spr(C, 19, fall, { G=GOLD, R=RED, B=BLUE, O={205,120,15} })
  if t > 0.6 then for i = 0, 3 do local q = (t*1.6 + i*0.25) % 1; local x, y = ({12,39,9,43})[i+1], ({3,2,10,9})[i+1]; if q < 0.5 then px(x, y, WHITE); px(x-1, y, GOLD, 0.7); px(x+1, y, GOLD, 0.7); px(x, y-1, GOLD, 0.7); px(x, y+1, GOLD, 0.7) end end end
end
JK["To the Moon"] = function(t)
  stars(t, 3); disc(45, 5, 5.5, {225,225,205}); disc(43, 4, 1.2, {180,180,165}); disc(47, 7, 1, {180,180,165}); px(46, 2, {180,180,165})
  local p = clamp(t/1.7)^1.6; for i = 0, floor(p*36) do local y = 15 - (i/36)^1.8*10 + sin(i*1.1); px(2+i, y, GREEN); px(2+i, y+1, GREEN, 0.4) end
  local x, y = 2 + p*36, 15 - p^1.8*10; outlined("$", floor(x)-1, floor(y)-5, GOLD)
end
JK["Diet Cola"] = function(t)
  local sh = t < 0.8 and random(-1, 1) or 0
  rect(22+sh, 7, 8, 9, {200,205,215}); rect(22+sh, 9, 8, 5, {235,60,55}); rect(24+sh, 10, 1, 3, WHITE); rect(26+sh, 10, 2, 3, WHITE, 0.6); rect(23+sh, 6, 6, 1, GREY)
  if t > 0.8 then local s = t-0.8                                  -- psssht
    rect(24+random(0,1), 0, 3, 6, {255,240,220}, clamp(1.4-s))
    for i = 1, 70 do local q = (s*1.6 + rnd(i)) % 1; if q < s*1.6 then px(26 + (rnd(i+60)-0.5)*50*q, 5 - q*22 + q*q*32, i % 3 == 0 and {200,120,65} or {255,240,220}) end end end
end
JK["Campfire"] = function(t)
  local p = ease(t/0.8)
  for x = -6, 6 do local h = (11 - abs(x)*1.5)*p*(0.75 + 0.35*sin(t*13 + x*1.7) + 0.1*sin(t*23+x)); for y = 0, floor(max(0, h)) do px(26+x, 13-y, y < h*0.3 and {255,240,170} or y < h*0.65 and GOLD or {255,80,25}) end end
  line(19, 15, -0.18, 14, {140,80,40}); line(19, 13, 0.18, 14, {105,60,30})
  for i = 1, 9 do local q = (t*0.9 + rnd(i)) % 1; px(26 + (rnd(i+9)-0.5)*22*q + sin(q*9+i), 11 - q*13, GOLD, 1-q) end
end
JK["Glass Joker"] = function(t)
  local function tint(c) return tone(c, 140, 230, 255) end
  if t < 0.95 then jok(18, 0, 1, function(c, i, j) return abs(i - j*0.6 - t*26 + 8) < 1.5 and WHITE or tint(c) end)
    if t > 0.7 then line(25, 8, 0.6, 7, WHITE); line(25, 8, 2.5, 6, WHITE); line(25, 8, 4.4, 7, WHITE) end
  else local s = t-0.95; for j = 1, 15 do for i = 1, 15 do local c = face_at(i, j)
      if c then local k = floor(i/2)*7 + floor(j/2)*31; px(17+i + (i-8)*s*3*(0.5+rnd(k)), j-1 + (j-8)*s*1.5 - s*6*rnd(k+3) + s*s*15, tint(c), clamp(1.5-s)) end end end
    flash(1 - s/0.15) end
end
local BULL = {                      -- facing left: pale horns, dark head, ring in his nose
  "I...I.............", "II.II.........DD..", ".HHHHHDDDDDDDDDDD.", ".HKHHHDDDDDDDDDD.D", "HHHHHHDDDDDDDDDD.D", "HHHHHDDDDDDDDDDD.D", "GHHH.DDDDDDDDDDD..", "G.....DDDDDDDDDD..", "......DD.....DD...", "......DD.....DD...", "......KK.....KK..." }
JK["Bull"] = function(t)
  local s = t-0.8; local x = s < 0 and 33 + (floor(t*8) % 2) or 33 - s*s*75
  spr(BULL, x, 5, { I={250,245,225}, H={125,50,30}, D={190,90,50}, K={35,15,15}, G=GOLD })
  if s < 0 then for i = 0, 2 do px(x-2-i, 11 - i % 2 - floor(t*8) % 2, WHITE, 0.6) end                 -- snort
    rect(4, 2, 1, 14, GREY); for i = 0, 8 do rect(5+i, 2 + floor(sin(t*9 - i*0.8)*1.2 + 0.5), 1, 8, RED) end
  else for i = 1, 10 do local q = (t*2 + rnd(i)) % 1; px(x+18+q*12, 15 - q*5*rnd(i+4), {190,160,120}, 1-q) end end
  if s > 0.6 then for i = 1, 9 do px(6 + rnd(i)*14*(s-0.6)*2, 3 + (s-0.6)*10*rnd(i+8) + i, RED, clamp(1.6-s)) end; big("$$", 19, 4, GOLD, s-0.75) end
end
JK["Steel Joker"] = function(t)
  local y = min(0, -16 + (t/0.45)^2*16); local hit = t - 0.45
  jok(30 + (hit > 0 and hit < 0.25 and random(-1,1) or 0), y, 1, function(c, i, j) return abs(i + j*0.5 - (t-0.8)*26) < 2 and WHITE or tone(c, 185, 205, 240) end)
  if hit > 0 and hit < 0.5 then for i = 1, 12 do px(37 + (rnd(i)-0.5)*90*hit, 15 - hit*22*rnd(i+3) + hit*hit*26, i % 2 == 0 and GOLD or WHITE) end end
  if hit > 0.1 then outlined("CLANG", 5 + (hit < 0.4 and random(-1,1) or 0), 5, mix(WHITE, GREY, clamp(hit))) end
end
JK["DNA"] = function(t)
  for x = 0, floor(clamp(t/0.7)*(W-1)) do local a = x*0.3 - t*6; local y1, y2, z = 7.5 + sin(a)*6, 7.5 - sin(a)*6, cos(a)
    if x % 3 == 0 then local k = floor(x/3) % 4; seg(x, y1, x, y2, 1, ({RED,GREEN,GOLD,BLUE})[k+1], 0.45) end
    px(x, y1, z > 0 and SKY or {50,110,170}); px(x, y1+1, z > 0 and SKY or {50,110,170}); px(x, y2, z < 0 and PINK or {150,70,100}); px(x, y2+1, z < 0 and PINK or {150,70,100}) end
end
JK["Supernova"] = function(t)
  stars(t, 0)
  if t < 1.1 then                                                    -- swells up, then falls in on itself
    local r = t < 0.75 and 2.5 + t*5 + sin(t*22)*0.5 or 6.2*(1 - ((t-0.75)/0.35)^2) + 0.6
    local hot = clamp(t/0.75); local c = t < 0.75 and mix({255,225,120}, {255,90,40}, hot) or mix({255,90,40}, WHITE, clamp((t-0.75)*4))
    disc(26, 7.5, r+1.6, c, 0.3); disc(26, 7.5, r, c); disc(26, 7.5, r*0.5, mix(c, WHITE, 0.55))
    return
  end
  local s = t - 1.1
  for y = 0, H-1 do for x = 0, W-1 do                                -- glowing cloud behind two shockwaves
    local dx, dy = x-26, (y-7.5)*1.25; local d, a = sqrt(dx*dx + dy*dy), math.atan(dy/(dx+0.01))
    local edge = s*30 + sin(a*6)*1.5
    if d < edge then
      local v = 0.5 + 0.5*sin(d*0.55 - t*5 + sin(a*4 + t)*1.6)
      px(x, y, mix({120,40,220}, mix({255,60,120}, {255,190,70}, v), clamp(1.2 - d/24)), (0.25 + 0.5*v)*clamp(1.5 - s*0.55))
    end
    if abs(d - edge) < 1.3 then px(x, y, WHITE, clamp(1.3 - s)) end
    if abs(d - s*17) < 0.9 then px(x, y, SKY, clamp(1.4 - s)) end
  end end
  for i = 1, 22 do local a = i*2.4; local q = s*(16 + rnd(i)*26); px(26 + cos(a)*q, 7.5 + sin(a)*q*0.7, i % 2 == 0 and GOLD or WHITE, clamp(1.5 - s)) end
  if s > 0.35 then local k = clamp((s-0.35)/0.4); jok(18, 0, 1, function(c) return mix(WHITE, c, k), k end) end   -- and guess who's in there
  flash(1.3 - s/0.22)
end
local DIPPER = { {5,4}, {13,2}, {20,5}, {27,7}, {29,13}, {42,13}, {44,6} }
JK["Constellation"] = function(t)
  stars(t, 0)
  for i, p in ipairs(DIPPER) do if t > i*0.09 then px(p[1], p[2], WHITE); for k = 0, 3 do px(p[1]+({1,-1,0,0})[k+1], p[2]+({0,0,1,-1})[k+1], SKY, 0.35 + 0.3*sin(t*7+i)) end end end
  for i = 1, 7 do local a, b = DIPPER[i], DIPPER[i+1] or DIPPER[4]; local k = clamp((t-0.7-i*0.13)/0.13); if k > 0 then seg(a[1], a[2], b[1], b[2], k, SKY, 0.6) end end
  flash((1 - abs(t-1.85)/0.15)*0.5, SKY)
end
JK["Misprint"] = function(t)
  local g = t < 1.7; local s = "+" .. random(0, 23); if not g then s = "+??" end
  for i = 1, g and 9 or 0 do rect(random(0, W), random(0, H), random(2, 9), 1, ({RED,BLUE,GREEN,WHITE})[random(1,4)], 0.7) end
  local x = floor((W - text_w(s, 2))/2) + (g and random(-2, 2) or 0); text(s, x-1, 3, BLUE, 2, 0.8); text(s, x+1, 3, GREEN, 2, 0.5); text(s, x, 3, g and WHITE or RED, 2)
end
JK["Acrobat"] = function(t)
  rect(0, 14, W, 1, {150,120,80}); rect(1, 9, 1, 7, GREY); rect(50, 9, 1, 7, GREY)
  local p = clamp(t/1.6)*3; local n = floor(p); local x, y = 7 + p*11, 9.5 - sin((p-n)*pi)*7
  if p < 3 and (p-n) > 0.12 and (p-n) < 0.88 then                    -- tucked into a spinning ball
    local a = p*pi*2.5
    for j = -4, 4 do for i = -4, 4 do if i*i + j*j <= 14 then local side = i*cos(a) + j*sin(a); px(x+i, y+j, side > 1 and RED or side < -1 and BLUE or JC.W) end end end
  else jok(x-5, 3, 0.74) end
  if p == 3 then outlined("TA DA", 8, 4, GOLD); glitter(t, WHITE, 4) end
end
JK["Ride the Bus"] = function(t)
  rect(0, 15, W, 1, GREY); for i = 0, 6 do rect((i*9 - t*50) % (W+9) - 9, 15, 4, 1, WHITE) end
  local x = t < 0.6 and 56 - ease(t/0.6)*42 or t < 1.35 and 14 or 14 - (t-1.35)^2*75; local b = floor(t*8) % 2
  rect(x, 2+b, 24, 11, GOLD); rect(x, 10+b, 24, 1, {120,70,10}); rect(x, 4+b, 3, 4, SKY)
  for i = 0, 3 do rect(x+5+i*5, 4+b, 3, 4, (i < 2 or t > 0.95) and {225,215,200} or {90,150,190}); if i < 2 or t > 0.95 then px(x+5+i*5, 4+b, RED); px(x+7+i*5, 4+b, BLUE) end end
  for _, w in ipairs{5, 18} do disc(x+w, 13, 2, {60,60,70}); px(x+w, 13, WHITE) end
end
JK["Obelisk"] = function(t)
  local y = 16 - floor(ease(t/1.0)*15 + 0.5)
  if t > 1 then for i = 1, 7 do line(26, 4, pi*i/8 + pi, 30, {255,225,130}, 0.3*abs(sin(t*4+i))); line(26, 4, pi*i/8, 30, {190,110,255}, 0.22*abs(sin(t*4+i))) end end
  for j = 0, 14 do                                                   -- a gold tip on a tall, straight stone
    local w = j < 3 and j or 2 + floor((j-3)/6)
    rect(26-w, y+j, w+1, 1, j < 3 and {255,225,120} or {165,120,235}); rect(27, y+j, w, 1, j < 3 and {200,140,40} or {90,55,155})
    if j > 3 and j % 3 == 2 then px(25, y+j, {90,55,155}) end
  end
  rect(8, 15, 36, 1, {200,170,105}); if t < 1 then for i = 1, 8 do px(26 + (rnd(i)-0.5)*22 + random(-1,1), 13 + random(0,1), {200,170,105}) end end
end
JK["Photograph"] = function(t)
  if t < 0.7 then rect(17, 4, 18, 11, {70,75,90}); rect(20, 2, 5, 2, {70,75,90}); disc(26, 9, 4, {160,170,190}); disc(26, 9, 2.6, {25,35,60}); px(25, 8, WHITE); rect(31, 5, 3, 2, {255,240,180})
  else local s = t-0.7; rect(16, 0, 19, 16, {240,238,228}); rect(18, 1, 15, 12, {70,110,120}); local a = clamp((s-0.2)/0.8)
    jok(19, 1, 0.8, function(c, i, j) return mix({30,40,45}, c, a) end); flash(1.2 - s/0.3) end
end

-- Comic timing. The number is the moment just before the payoff: everything runs
-- slowly up to there, holds its breath, then finishes and lingers.
local BEAT = { ["Gros Michel"]=0.44, ["Cavendish"]=0.44, ["Oops! All 6s"]=0.95, ["Rocket"]=0.8, ["Mr. Bones"]=0.68, ["Ice Cream"]=0.5,
  ["Vampire"]=1.34, ["Wee Joker"]=1.34, ["Invisible Joker"]=1.54, ["Popcorn"]=0.4, ["Egg"]=1.09, ["Burglar"]=1.29, ["Golden Joker"]=0.79,
  ["8 Ball"]=1.34, ["Stuntman"]=0.54, ["Brainstorm"]=0.6, ["Diet Cola"]=0.79, ["Glass Joker"]=0.94, ["Bull"]=0.79, ["Misprint"]=1.69,
  ["Acrobat"]=1.59, ["Obelisk"]=0.99, ["Photograph"]=0.69, ["Ramen"]=0.4, ["Blueprint"]=1.4, ["Constellation"]=0.7, ["Supernova"]=1.09 }
local OVER = { ["Ride the Bus"]=2.05, ["Rocket"]=1.9, ["Space Joker"]=2.2, ["Glass Joker"]=2.15 }   -- these leave the screen, so stop there
-- real seconds since he got it -> the animation's own clock, or nil when it's over
function jk_clock(name, s)
  if not JK[name] then if s < 3 then return s end return end
  local b, hold = BEAT[name] or 0, BEAT[name] and 0.35 or 0
  local a = b/0.7
  local t = s < a and s*0.7 or s < a + hold and b or b + (s-a-hold)*0.75
  if t < (OVER[name] or 2.55) then return t end
end

-- everybody else
function JK.other(t)
  local x, w = 1, 11; local y = floor(min(1, -15 + (t/0.35)^2*16)); local open = clamp((t-0.5)/0.3)
  w = max(1, floor(11*abs(2*open-1) + 0.5)); x = 1 + floor((11-w)/2)
  if open < 0.5 then rect(x, y, w, 14, RED); if w > 4 then rect(x+1, y+1, w-2, 12, {150,30,30}); for k = 0, 3 do px(x+2+k*2, y+3+k*2, RED); px(x+2+(3-k)*2, y+3+k*2, RED) end end
  else rect(x, y, w, 14, {235,230,215}); if w == 11 then jok(x, y+1, 0.75) end end
  if t < 0.7 then return end
  local words, l = jk_name:upper(), {}
  for s in words:gmatch("%S+") do l[#l+1] = s end
  local a, b = l[1] or "", ""; local i = 2
  while l[i] and text_w(a.." "..l[i]) <= 37 do a = a.." "..l[i]; i = i+1 end
  while l[i] do b = b..(b == "" and "" or " ")..l[i]; i = i+1 end
  local function put(s, yy) if s == "" then return end                 -- long names slide along to show the end
    local over = max(0, text_w(s) - 37); local sx = 15 - floor(over*clamp((t-1.4)/0.9) + 0.5)
    for n = 1, #s do local ch = s:sub(n,n); local cw = text_w(ch); if sx >= 14 and n <= (t-0.7)*30 then text(ch, sx, yy, WHITE) end; sx = sx+cw+1 end end
  put(a, b == "" and 5 or 2); put(b, 9)
end
end

---------------------------------------------------------------- screens
local screen = {}

function screen.idle()
  text(num(S.score, 34, 2), 0, 1, WHITE, 2)
  local t = num(S.target, 15)
  text(t, W - text_w(t), 1, mix(S.color, WHITE, 0.25))
  -- plays left, then discards left, each giving a small hop now and then
  text(count(S.hands), 43, 8 - (now % 4 < 0.25 and 1 or 0), BLUE)
  text(count(S.discards), 49, 8 - ((now-0.3) % 4 < 0.25 and 1 or 0), RED)
  progress()
end

function screen.select()
  text(hand.name, 0, 0, WHITE)
  local l = tostring(hand.level):gsub("%.0$", "")
  if text_w(hand.name) + text_w("L"..l) + 2 <= W then l = "L"..l end
  local n = tonumber(hand.level) or 1
  text(l, W - text_w(l), 0, LEVEL[max(1, min(#LEVEL, floor(n)))])
  boxes(1)
  text(count(S.hands), 0, 7, mix(BLUE, WHITE, 0.4))            -- plays left beside the blue box
  text(count(S.discards), 49, 7, mix(RED, WHITE, 0.4))         -- discards left beside the red box
  progress(type(hand.chips) == "number" and type(hand.mult) == "number" and hand.chips*hand.mult)
end

function screen.scoring()
  boxes(max(0, 1 - (now-mode_t)/0.15))        -- counters slide away, boxes widen
  if pop then
    local age = now - pop.t
    local c = mix(pop.blue and {70,180,255} or {255,95,80}, WHITE, min(0.9, fire*0.4))
    local w = text_w(pop.s)
    local mid = pop.blue and 11 or 40
    local x = max(0, min(W-w, mid - floor(w/2)))
    outlined(pop.s, x, age < 0.06 and 1 or 0, age < 0.08 and WHITE or c)
  end
  progress()
end

function screen.total()
  local t = now - mode_t
  if t < 0.2 then                             -- the two numbers rush together
    local k = (t/0.2)^2
    local a, b = num(hand.chips, 21), num(hand.mult, 21)
    outlined(a, floor(11 - text_w(a)/2 + 15*k), 7, WHITE)
    outlined(b, floor(40 - text_w(b)/2 - 14*k), 7, WHITE)
  else
    local flash = max(0, 1 - (t-0.2)/0.25)
    if S.left > 0 then centered(num(S.left, 50, 2), 2, mix({255,240,190}, WHITE, flash), 2)
    else centered(num(S.score, 50, 2), 2, WHITE, 2) end
    if flash > 0 then rect(0, 0, W, 14, WHITE, flash*0.75) end
    local boom = stage(0.25, 0.8)
    if boom > 0 and t < 1.1 then                -- shockwave ring rolls out from the middle
      local rad = (t-0.2)*42
      for y = 0, 13 do for x = 0, W-1 do
        local off = math.abs(sqrt((x-25.5)^2 + ((y-6.5)*1.6)^2) - rad)
        if off < 2 then px(x, y, WHITE, boom*(1 - off/2)*0.85) end
      end end
    end
  end
  progress()
end

function screen.menu()
  local t = now - mode_t
  joker(0, floor(max(0, 1 - t/0.4)*16) + floor(sin(now*2)*0.8 + 0.5) + 1, false)
  centered("BALATRO", 5, WHITE, 1, 16, 36)
end

function screen.blind()
  local t = now - mode_t
  local slide = floor(max(0, 1 - t/0.3)*20)
  chip_icon(7 - slide, 7, 6, S.color)
  local n = S.blind:gsub(" BLIND$", "")        -- "SMALL BLIND" is too wide; the token says the rest
  local w = text_w(n)
  local x = 16 + slide
  if w > 36 then x = 16 - floor((w-36)*(0.5 - 0.5*cos(max(0, t-0.5)*2.2)) + 0.5) end  -- long name: scroll
  text(n, x, 1, WHITE)
  rect(0, 1, 15, 5, BLACK, 0); if x < 16 then rect(0, 0, 15, 7, BLACK); chip_icon(7, 7, 6, S.color) end
  text(num(S.target, 36), 16 + slide, 8, mix(S.color, WHITE, 0.3))
  progress()
end

function screen.beaten()
  local t = now - mode_t
  if t > 0.4 then fire_want = 0 end
  for i = 0, 25 do                           -- falling gold
    local x = (i*17 + 5) % W
    local y = (t*(9 + i%5*3) + i*7) % 18 - 2
    px(x, y, GOLD, 0.75); px(x, y-1, GOLD, 0.25)
  end
  local gold = mix(GOLD, WHITE, 0.25 + 0.25*sin(t*8))
  if joker_in then                            -- a flaming hand did it: he is delighted
    joker(0, floor(max(0, 1 - (t-0.3)/0.35)*15) - 1, t > 0.7 and t < 2.4)
    centered("+$" .. num(prize, 14), 2, gold, 2, 16, 36)
  else centered("+$" .. num(prize, 30), 2, gold, 2) end
  local f = max(0, 1 - t/0.3)
  if f > 0 then rect(0, 0, W, 14, GOLD, f) end
  progress()
end

function screen.shop()
  text(place, 1, 2, {255,90,80})
  local a = "ANTE " .. string.format("%d", S.ante)
  text(a, W - text_w(a), 2, GREY)
  text("$" .. num(S.money, 40), 1, 9, GOLD)
end

-- Booster packs: the wrapper rattles, tears, and the cards spring out and flip.
local PACK = {                      -- wrapper colour, second colour
  Arcana={ {150,70,215}, {255,200,90} }, Celestial={ {35,95,225}, {130,225,255} },
  Spectral={ {30,150,165}, {215,255,250} }, Standard={ {225,55,50}, {255,255,255} },
  Buffoon={ {245,130,25}, {255,235,120} },
}
local FACE = {                      -- 5x5 picture on each kind of card
  Arcana="0010001110111110111000100", Celestial="0111011111111110111000000",
  Spectral="0110010000011100000111100", Buffoon="1010111111011100111000100",
}
local PIPS = { "0101011111111110111000100", "0010001110111110111000100", "0010001110111111101100100", "0111001110111110010001110" }

local function pack_card(cx, y, kind, i, open)      -- open: 0 back showing .. 1 face showing
  local c = PACK[kind]
  local w = max(1, floor(7*math.abs(2*open-1) + 0.5))
  local x = floor(cx - w/2 + 0.5)
  if open < 0.5 then
    rect(x, y, w, 9, c[1]); if w > 3 then rect(x+1, y+1, w-2, 7, mix(c[1], BLACK, 0.45)) end
    return
  end
  local paper = (kind == "Standard" or kind == "Buffoon") and {225,220,205} or mix(c[1], BLACK, 0.55)
  rect(x, y, w, 9, paper)
  if w < 7 then return end
  local ink, art = c[2], FACE[kind]
  if kind == "Standard" then art = PIPS[(i-1)%4+1]; ink = i%4 > 0 and i%4 < 3 and {225,40,40} or {35,35,50} end
  if kind == "Buffoon" then ink = i%2 == 1 and {225,40,40} or {30,100,240} end
  for k = 0, 24 do if art:sub(k+1, k+1) == "1" then px(x+1+k%5, y+2+floor(k/5), ink) end end
end

function screen.pack()
  local t, c = now - mode_t, PACK[pack.kind] or PACK.Standard
  local TEAR = 0.75
  if t < TEAR then
    local up = floor(max(0, 1 - t/0.2)*16)                      -- slides up into view
    local jig = t > 0.3 and floor(sin(t*38)*(0.6 + t) + 0.5) or 0 -- then rattles harder and harder
    local x, y = 20 + jig, 1 + up
    rect(x, y, 12, 14, c[1])
    for j = 0, 13 do for i = 0, 11 do                            -- foil glint
      if math.abs((i + j*0.6) - t*30 + 4) < 1.6 then px(x+i, y+j, WHITE, 0.55) end
    end end
    for i = 0, 11, 2 do px(x+i, y, BLACK, 0.55); px(x+i, y+13, BLACK, 0.55) end   -- crimped edges
    rect(x+3, y+4, 6, 6, mix(c[1], BLACK, 0.4)); rect(x+4, y+5, 4, 4, c[2])
    return
  end
  local s = t - TEAR
  local name = pack.kind:upper()
  text(name, floor((W - text_w(name))/2), 0, mix(c[1], WHITE, 0.35), 1, min(1, s/0.4))
  local out = min(1, s/0.35); out = 1 - (1-out)^3                -- quick, then settles
  for i = 1, pack.n do
    local cx = 26 + (i - (pack.n+1)/2)*9*out
    local float = s > 1 and floor(0.7*sin(now*1.9 - i*0.9) + 0.5) or 0
    pack_card(cx, 6 + float, pack.kind, i, max(0, min(1, (s - 0.4 - i*0.13)/0.3)))
  end
  if s < 0.8 then                                               -- scraps and sparks
    for i = 1, 14 do
      local a = i*2.4
      px(26 + math.cos(a)*s*(24 + i%4*9), 7 + sin(a)*s*(12 + i%3*5) + s*s*8, i%2 == 0 and c[1] or c[2], 1 - s/0.8)
    end
  end
  local flash = max(0, 1 - s/0.22)
  if flash > 0 then rect(0, 0, W, H, WHITE, flash*0.8) end
end

function screen.gameover()
  local t = now - mode_t
  rect(0, 0, W, H, {200,20,20}, 0.12 + 0.08*sin(t*3))
  -- he rises up, then laughs in bursts
  joker(0, floor(max(0, 1 - t/0.5)*16), t > 0.6 and t % 3.2 < 2.2)
  local show = "GAME OVER"
  outlined(show:sub(1, floor(max(0, t-0.5)*14)), 16, 2, {255,80,70})
  if t > 1.3 then
    if (t-1.3) % 4.5 < 1.8 then
      local s = "HA HA HA"                    -- each HA hops in turn
      for i = 0, 2 do outlined(s:sub(1,2), 19 + i*11, 9 + (floor(t*8) % 3 == i and -1 or 0), GOLD) end
    else
      local n = num(best, 16)
      outlined("BEST", 16, 9, GREY); outlined(n, W - text_w(n), 9, WHITE)
    end
  end
end

---------------------------------------------------------------- frame
function bar_frame(t)
  now = t
  local dt = last and max(0, min(0.3, t - last)) or 0
  last = t
  step_fire(dt)

  for i = 1, W*H do R[i], G[i], B[i] = 0, 0, 0 end
  shake_x, shake_y = 0, 0
  draw_fire()
  local m = now - mode_t
  if mode == "total" and m > 0.2 and m < 0.5 and fire > 0.1 then
    shake_x, shake_y = random(-1, 1), random(-1, 1)
  elseif (mode == "scoring" or mode == "total") and random() < stage(0.4, 1)*0.55 then
    if random() < 0.5 then shake_x = random(-1, 1) else shake_y = random(-1, 0) end   -- the rumble
  end
  if got and (not jk_clock(got.name, now - got.t) or (mode ~= "shop" and mode ~= "pack")) then got = nil end
  if got then jk_name = got.name; (JK[got.name] or JK.other)(jk_clock(got.name, now - got.t)) else screen[mode]() end

  -- after a discard, a soft edge sweeps left to right and the old picture goes with it
  local wt = (now - wipe_t)/0.55
  if snap and wt < 1 then
    shake_x, shake_y = 0, 0
    local edge = wt*(W + 8) - 4
    for x = 0, W-1 do
      local d = x - edge
      if d > -5 then for y = 0, H-1 do
        local v = snap[y*W + x + 1] or 0
        local old = { floor(v/65536), floor(v/256) % 256, v % 256 }
        px(x, y, old, max(0, min(1, (d+5)/5)))                 -- fades over 5 pixels
        if y < 14 and math.abs(d) < 1.5 then px(x, y, RED, 0.28) end
      end end
    end
  else snap = nil end

  local out = {}
  for i = 1, W*H do
    out[i] = floor(max(0,min(255,R[i])))*65536 + floor(max(0,min(255,G[i])))*256 + floor(max(0,min(255,B[i])))
  end
  shot = out
  return out
end
