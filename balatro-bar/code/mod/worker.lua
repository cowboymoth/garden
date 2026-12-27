-- worker.lua : runs beside the game on its own thread, so a slow or missing
-- clock can never make Balatro stutter. Draws with bar.lua, posts each picture.
local DIR = ...
require "love.timer"; require "love.system"
if jit and jit.arch == "arm64" then jit.off() end         -- the game does this on Macs too
local http = require "socket.http"
love.filesystem.load(DIR .. "bar.lua")()
local function say(s) pcall(function() print("Balatro score bar: " .. s); io.stdout:flush() end) end
-- settings.lua is edited by hand, so a typo there must not crash the game
local ok, cfg = pcall(function() return assert(love.filesystem.load(DIR .. "settings.lua"))() end)
if not ok or type(cfg) ~= "table" then
  say("settings.lua has a typo, so the bar is off. " .. tostring(cfg)); return
end
local fps = tonumber(cfg.fps) or 8
local address = tostring(cfg.address or ""):gsub("^%s*https?://", ""):gsub("[%s/]+$", "")
local base = "http://" .. address
if address == "" then say("no clock address yet. Put it in settings.lua, then restart Balatro.") end
local inbox = love.thread.getChannel("balatro_bar")
http.TIMEOUT = 1

local function post(path, body)
  local ok, code = http.request{ url = base .. path, method = "POST",
    headers = { ["Content-Type"] = "application/json", ["Content-Length"] = tostring(#body) },
    source = require("ltn12").source.string(body) }
  return ok and code == 200
end

-- A drawing bug must only cost us a frame: an error that escapes a thread would
-- crash the whole game. Each different problem is printed once.
local told = {}
function guard(f, ...)
  local ok, r = pcall(f, ...)
  if ok then return r end
  if not told[r] then told[r] = true; say("drawing problem: " .. tostring(r)) end
end

local connected, retry, last_body, last_sent = nil, 0, nil, 0
while true do
  local start = love.timer.getTime()
  local m = inbox:pop()
  while m do
    if m.kind == "quit" then
      if connected then post("/api/custom?name=balatro", "{}") end
      return
    end
    if m.kind == "next" then m.kind = "shop"; m.place = "NEXT" end
    guard(bar_event, m.kind, m); m = inbox:pop()
  end
  local px = guard(bar_frame, start)
  if px and address ~= "" and start >= retry then
    local body = '{"duration":10,"draw":[{"db":[0,0,52,16,[' .. table.concat(px, ",") .. ']]}]}'
    if body ~= last_body or start - last_sent > 2 then     -- skip repeats of a still picture
      local ok = post("/api/custom?name=balatro", body)
      if ok and not connected then post("/api/switchDiyApp?name=balatro", "") end
      if ok ~= connected then
        say(ok and "connected to " .. address or "can't reach " .. address .. ", will keep trying")
      end
      connected = ok
      last_body, last_sent = body, start
      if not ok then retry = love.timer.getTime() + 3 end   -- clock is off? try again shortly
    end
  end
  love.timer.sleep(math.max(0.005, 1/fps - (love.timer.getTime() - start)))
end
