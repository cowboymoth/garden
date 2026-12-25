
-- Balatro score bar: find our folder inside Mods (whatever it was named) and start.
do
  local ok, err = pcall(function()
    for _, name in ipairs(love.filesystem.getDirectoryItems("Mods")) do
      local dir = "Mods/" .. name .. "/"
      if love.filesystem.getInfo(dir .. "bridge.lua") and love.filesystem.getInfo(dir .. "bar.lua") then
        assert(love.filesystem.load(dir .. "bridge.lua"))(dir)
        return
      end
    end
    error("folder not found in Mods")
  end)
  if not ok then print("Balatro score bar did not start: " .. tostring(err)) end
end
