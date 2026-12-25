-- bridge.lua : runs inside Balatro. Watches the game and tells worker.lua what
-- happened. It only LOOKS at the game's values and never changes them, and any
-- error in here is swallowed so it can't take the game down.
local DIR = ...            -- the folder these files are in, e.g. "Mods/BalatroBar/"
local out = love.thread.getChannel("balatro_bar")
local worker = love.thread.newThread(DIR .. "worker.lua")
worker:start(DIR)

local function send(kind, data) data = data or {}; data.kind = kind; out:push(data) end

---------------------------------------------------------------- helpers
-- Names must fit 43 pixels, so the long ones are shortened.
local SHORT = {
  ["THREE OF A KIND"]="3 OF A KIND", ["FOUR OF A KIND"]="4 OF A KIND", ["FIVE OF A KIND"]="5 OF A KIND",
  ["STRAIGHT FLUSH"]="STR FLUSH", ["FLUSH HOUSE"]="FLUSH HSE",
}
local function hand_name(s) s = tostring(s):upper(); return SHORT[s] or s end

local function blind_colour(b)
  local key = b.config and b.config.blind and b.config.blind.key
  if key == "bl_small" then return 0, 145, 255 end
  if key == "bl_big" then return 255, 150, 20 end
  local c = b.config and b.config.blind and b.config.blind.boss_colour or {0.8, 0.2, 0.2}
  local k = 235 / math.max(0.2, c[1], c[2], c[3])       -- brighten for LEDs
  return math.min(255, c[1]*k), math.min(255, c[2]*k), math.min(255, c[3]*k)
end

-- only send the state when something in it changed
local last_state = ""
local function send_state(g)
  local r, gg, b = blind_colour(g.blind)
  local hand = g.current_round.current_hand
  local s = {
    score = g.chips or 0, target = g.blind.chips or 0, left = hand.chip_total or 0,
    hands = g.current_round.hands_left or 0, discards = g.current_round.discards_left or 0,
    ante = g.round_resets.ante or 1, money = g.dollars or 0,
    blind = tostring(g.blind.name ~= "" and g.blind.name or "BLIND"):upper(), r = r, g = gg, b = b,
  }
  local sig = table.concat({ s.score, s.target, s.left, s.hands, s.discards, s.ante, s.money, s.blind, r }, "|")
  if sig ~= last_state then last_state = sig; send("state", s) end
end

---------------------------------------------------------------- watching
local mode, blind_id, hold = nil, nil, 0
local h = {}                 -- the hand as last sent
local prize
local pack_open = false   -- has this booster pack already played its opening?

local function show(m, data) if mode ~= m then mode = m; send(m, data) end end
local function delta(d) return (d >= 0 and "+" or "-") .. string.format(d % 1 == 0 and "%.0f" or "%.1f", math.abs(d)) end

local function poll()
  if not (G and G.STATE and G.STATES) then return end
  if G.STAGE ~= G.STAGES.RUN or not (G.GAME and G.GAME.blind and G.GAME.current_round) then return show("menu") end
  local g, st, S, now = G.GAME, G.STATE, G.STATES, love.timer.getTime()
  local c = g.current_round.current_hand
  -- the game wipes the blind during the payout; keep showing the full bar
  if st ~= S.ROUND_EVAL and st ~= S.NEW_ROUND then send_state(g) end

  if st == S.GAME_OVER then
    return show("gameover", { best = g.round_scores and g.round_scores.hand.amt or 0 })
  end
  if st == S.ROUND_EVAL then
    if prize then show("beaten", { prize = prize }) end
    return
  end

  -- the hand has been scored: the game now drains chip_total into the score
  local left = c.chip_total or 0
  if left > 0 and mode ~= "total" then show("total", { gain = left }); hold = now + 60 end
  if mode == "total" then
    if left > 0 then return end
    if hold > now + 1 then hold = now + 0.8 end          -- drained: linger a moment
    if now < hold and (c.handname or "") == "" then return end
  end

  -- a hand is on the table (being chosen, scored, or levelled up)
  if (c.handname or "") ~= "" then
    local level = tostring(c.hand_level or ""):match("(%d+)%s*$") or "?"
    local n = { name = hand_name(c.handname), level = level, chips = c.chips, mult = c.mult }
    local same = (mode == "select" or mode == "scoring") and n.name == h.name
    if st == S.HAND_PLAYED and same then
      if n.chips ~= h.chips or n.mult ~= h.mult then
        local chips = n.chips ~= h.chips
        local a, b = h.mult, n.mult
        if chips then a, b = h.chips, n.chips end
        local label = type(a) == "number" and type(b) == "number" and delta(b-a) or ""
        mode = "scoring"
        send("step", { chips = n.chips, mult = n.mult, label = label, side = chips and "chips" or "mult" })
        h = n
      end
    elseif not same or n.level ~= h.level or n.chips ~= h.chips or n.mult ~= h.mult then
      mode = "select"; h = n
      send("select", { name = n.name, level = level, chips = n.chips, mult = n.mult })
    end
    return
  end

  if st == S.SHOP or st == S.BLIND_SELECT then pack_open = false end
  if st == S.SHOP then return show("shop", { place = "SHOP" }) end
  if st == S.BLIND_SELECT then blind_id = nil; prize = nil; return show("next") end
  local pack = st == S.TAROT_PACK and "Arcana" or st == S.PLANET_PACK and "Celestial" or st == S.SPECTRAL_PACK and "Spectral"
    or st == S.STANDARD_PACK and "Standard" or st == S.BUFFOON_PACK and "Buffoon"
  if pack then
    show("pack", { pack = pack, n = g.pack_size or 3, again = pack_open }); pack_open = true
    return
  end

  if g.facing_blind and (g.blind.chips or 0) > 0 and not blind_id then
    blind_id = true; hold = now + 2.2; mode = nil; return show("blind")
  end
  if mode == "blind" and now < hold then return end
  if st == S.SELECTING_HAND or st == S.DRAW_TO_HAND or st == S.HAND_PLAYED then show("idle") end
end

---------------------------------------------------------------- attach
local update, quit = love.update, love.quit
love.update = function(dt) update(dt); pcall(poll) end
love.quit = function(...)
  send("quit")
  local stop = quit and quit(...)
  if not stop then worker:wait() end                      -- it clears the clock first
  return stop
end

-- The words that pop up over cards. Used so an X3 joker reads "X3", not "+8".
local say = attention_text
attention_text = function(args)
  pcall(function()
    local x = type(args.text) == "string" and args.text:match("^X[%d%.]+")
    if x and mode == "scoring" then send("label", { label = x }) end
  end)
  return say(args)
end

-- Pressing Discard. (Bosses that discard for you pass `hook`; no wipe for those.)
local toss = G.FUNCS.discard_cards_from_highlighted
G.FUNCS.discard_cards_from_highlighted = function(e, hook)
  if not hook then send("discard") end
  return toss(e, hook)
end

-- Getting a joker, however it happens: shop, pack, or a card that makes one.
local gain = Card.add_to_deck
Card.add_to_deck = function(self, from_debuff)
  pcall(function()
    if not from_debuff and not self.added_to_deck and self.ability.set == "Joker" then send("joker", { name = self.ability.name }) end
  end)
  return gain(self, from_debuff)
end

-- The payout list; its last row carries the total.
local row = add_round_eval_row
add_round_eval_row = function(cfg)
  if type(cfg) == "table" and cfg.name == "bottom" then prize = cfg.dollars end
  return row(cfg)
end
